"""Verify accept/admission isolation without relying on kernel burst timing."""
from contextlib import ExitStack
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beartrap import Server
from ledger import create_key


class AcceptHandoff(unittest.TestCase):
    def test_accept_keeps_draining_while_dispatch_is_blocked(self):
        dispatching, release, second_accepted = (threading.Event() for _ in range(3))

        class HeldDispatch(Server):
            dispatch_workers = 1
            accepted = 0

            def get_request(self):
                pair = super().get_request()
                self.accepted += 1
                if self.accepted == 2:
                    second_accepted.set()
                return pair

            def process_request(self, *args):
                dispatching.set()
                release.wait(4)
                return super().process_request(*args)

        with tempfile.TemporaryDirectory() as lab:
            create_key(Path(lab) / 'paint.key')
            with HeldDispatch(0, lab, slots=1, handlers=2, read_secs=5) as srv:
                acceptor = threading.Thread(target=srv.serve_forever, daemon=True)
                acceptor.start()
                try:
                    address = ('127.0.0.1', srv.server_port)
                    with socket.create_connection(address, timeout=2), \
                         socket.create_connection(address, timeout=2):
                        self.assertTrue(dispatching.wait(1), 'no connection reached admission')
                        self.assertTrue(second_accepted.wait(1), 'accept loop waited for admission')
                finally:
                    release.set()
                    srv.shutdown()
                    acceptor.join(2)
                self.assertFalse(acceptor.is_alive())

    def test_full_handoff_backpressures_accept_and_expires_pending_read(self):
        dispatching, release, third_accepted = (threading.Event() for _ in range(3))
        instant = [10.0]

        class HeldDispatch(Server):
            dispatch_workers = 1
            max_pending_accepts = 1
            accepted = 0

            def get_request(self):
                pair = super().get_request()
                self.accepted += 1
                if self.accepted == 3:
                    third_accepted.set()
                return pair

            def process_request(self, *args):
                dispatching.set()
                release.wait(4)
                return super().process_request(*args)

        with tempfile.TemporaryDirectory() as lab, patch('beartrap.time', wraps=time) as clock:
            clock.monotonic.side_effect = lambda: instant[0]
            create_key(Path(lab) / 'paint.key')
            with HeldDispatch(0, lab, slots=1, handlers=2, read_secs=1) as srv:
                acceptor = threading.Thread(target=srv.serve_forever, daemon=True)
                acceptor.start()
                try:
                    address = ('127.0.0.1', srv.server_port)
                    with ExitStack() as peers:
                        peers.enter_context(socket.create_connection(address, timeout=2))
                        self.assertTrue(dispatching.wait(1))
                        pending = peers.enter_context(socket.create_connection(address, timeout=2))
                        with srv.incoming_ready:
                            self.assertTrue(srv.incoming_ready.wait_for(lambda: len(srv.incoming) == 1, 1))
                        peers.enter_context(socket.create_connection(address, timeout=2))
                        self.assertFalse(third_accepted.wait(0.05), 'accepted beyond the handoff bound')
                        instant[0] = 11.0
                        self.assertEqual(pending.recv(1), b'', 'expired queued socket did not close')
                        self.assertTrue(third_accepted.wait(1), 'accept did not resume when space opened')
                finally:
                    release.set()
                    srv.shutdown()
                    acceptor.join(2)
                self.assertFalse(acceptor.is_alive())
