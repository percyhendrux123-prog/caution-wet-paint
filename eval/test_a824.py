from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paint import ChainLog


class Hardening(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.lab = Path(self.temp.name)
        self.path = self.lab / 'evidence.jsonl'
        any_value = lambda v: True  # noqa: E731  fixture rows; generic limits and chain fields still apply
        self.log = ChainLog(str(self.path), schema={
            **{name: {} for name in ('fixture', 'first', 'boundary', 'second')},
            'maze_hit': dict.fromkeys(('sid', 'status', 'complete'), any_value),
            'CANARY_KEY_USED': dict.fromkeys(('sid', 'served_to', 'status', 'complete'), any_value)})

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'evidence.py'), *args],
                              env=dict(os.environ, RP_LAB=str(self.lab)), capture_output=True, text=True)

    def test_typed_cli_states_without_mark_key(self):
        self.log.append({'event': 'fixture'})
        def state(expected, code):
            p = self.cli('verify')
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout)['state'], expected)
        state('verified_local', 0)
        head = self.path.with_suffix('.jsonl.head')
        head.unlink()
        state('no_anchor', 2)
        head.write_text('[]')
        head.chmod(0o600)
        state('invalid', 4)
        head.unlink()
        self.path.unlink()
        state('incomplete', 3)

    def test_private_exclusive_key_and_log(self):
        from paint import create_key, read_key
        keypath = self.lab / 'paint.key'
        key = create_key(keypath)
        with self.assertRaises(FileExistsError):
            create_key(keypath)
        self.assertEqual(read_key(keypath), key)
        self.log.append({'event': 'fixture'})
        for path in self.lab.iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        keypath.chmod(0o644)
        with self.assertRaises(OSError):
            read_key(keypath)

    def test_witness_and_checkpoint_have_different_scopes(self):
        from paint import create_key
        key = create_key(self.lab / 'checkpoint.key')
        self.log.append({'event': 'first'})
        self.log.append({'event': 'boundary'})
        cp, tip = self.log.checkpoint(key)
        self.assertEqual(len(tip), 32)
        self.log.append({'event': 'second'})
        self.assertEqual(self.log.inspect(witness=tip)['state'], 'verified_witnessed_prefix')
        fast = self.log.inspect(resume=(cp, key))
        self.assertEqual((fast['state'], fast['rows_scanned']), ('verified_tail', 1))
        self.path.write_bytes(self.path.read_bytes().replace(b'first', b'other', 1))
        self.assertEqual(self.log.inspect(witness=tip)['state'], 'invalid')
        self.assertEqual(self.log.inspect(resume=(cp, key))['state'], 'verified_tail')
        self.assertEqual(self.log.inspect(resume=(dict(cp, offset=0), key))['state'], 'invalid')

    def test_semantic_corrects_one_wrong_symbol_with_one_erasure(self):
        from paint import semantic_decode, semantic_facts
        key = bytes(range(32))
        facts = semantic_facts(key, 'fixture-session')
        self.assertEqual(len(facts), 8)
        self.assertEqual(facts, semantic_facts(key, 'fixture-session'))
        wrong = semantic_facts(bytes(reversed(key)), 'fixture-session')
        text = ' '.join(reversed([wrong[0], *facts[1:7]]))
        self.assertTrue(semantic_decode(text, [facts])['matched'])
        self.assertFalse(semantic_decode(' '.join(facts[:3]), [facts])['matched'])
        self.assertFalse(semantic_decode(text, [wrong])['matched'])

    def test_pack_separates_requester_origin_and_server_write(self):
        self.log.append({'event': 'maze_hit', 'sid': 'abc', 'status': 200, 'complete': False})
        self.log.append({'event': 'CANARY_KEY_USED', 'sid': 'other', 'served_to': 'abc', 'status': 401, 'complete': True})
        self.log.append({'event': 'CANARY_KEY_USED', 'sid': 'abc', 'served_to': None, 'status': 401, 'complete': True})
        p = self.cli('pack', 'abc')
        self.assertEqual(p.returncode, 0, p.stderr)
        text = Path(json.loads(p.stdout)['path']).read_text()
        for expected in ('verified_local', 'requester=other', 'origin=abc', 'origin=unknown', 'write=interrupted'):
            self.assertIn(expected, text)
        self.assertNotIn('IC3', text)
        self.assertNotIn('through a hidden', text)
        self.path.with_suffix('.jsonl.head').unlink()
        p = self.cli('pack', 'abc')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('UNVERIFIED', Path(json.loads(p.stdout)['path']).read_text())

    def test_ignore_untrusted_and_malformed_forwarding(self):
        from beartrap import client_ip, proxy_networks
        from email.message import Message
        h = Message()
        h['X-Forwarded-For'] = '203.0.113.5, 198.51.100.4, 127.0.0.2'
        nets = proxy_networks('127.0.0.0/8')
        self.assertEqual(client_ip('127.0.0.1', h, ()), '127.0.0.1')
        self.assertEqual(client_ip('127.0.0.1', h, nets), '198.51.100.4')
        h['X-Forwarded-For'] = 'garbage'
        self.assertEqual(client_ip('127.0.0.1', h, nets), '127.0.0.1')

    def test_canary_cache_is_capacity_bounded_and_expires(self):
        from beartrap import CanaryCache
        cache = CanaryCache(2, 5)
        for i in range(3):
            cache.put(str(i), str(i), now=i)
        self.assertEqual(cache.size(now=3), 2)
        self.assertIsNone(cache.get('0', now=3))
        self.assertEqual(cache.get('2', now=3), '2')
        self.assertEqual(cache.size(now=8), 0)

    def test_socket_deadlines_continue_while_counter_append_waits(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        reading, read_peer = socket.socketpair()
        writing, write_peer = socket.socketpair()
        entered, release = threading.Event(), threading.Event()
        instant = [10.0]

        with reading, read_peer, writing, write_peer, patch('beartrap.time', wraps=time) as clock:
            clock.monotonic.side_effect = lambda: instant[0]
            with Server(0, self.lab, interval=1) as srv:
                def stalled_append(_event):
                    entered.set()
                    release.wait(5)
                    return {}

                try:
                    with patch.object(srv.log, 'append', stalled_append):
                        srv.reject('maze')
                        instant[0] = 11.0
                        self.assertTrue(entered.wait(2), 'bucket did not reach the writer')
                        with srv.guard:
                            srv.active[reading] = 11.2
                            srv.active[writing] = 12.0
                        self.assertTrue(srv.write_phase(writing))
                        instant[0] = 20.0
                        for peer in (read_peer, write_peer):
                            peer.settimeout(1)
                            try:
                                self.assertEqual(peer.recv(1), b'')
                            except TimeoutError:
                                self.fail('socket deadline was not enforced while ledger append waited')
                        self.assertFalse(release.is_set())
                finally:
                    release.set()

    def test_rejections_are_assigned_by_admission_time_while_writer_waits(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        entered, release, flushed = (threading.Event() for _ in range(3))
        instant = [10.0]
        with patch('beartrap.time', wraps=time) as clock:
            clock.monotonic.side_effect = lambda: instant[0]
            with Server(0, self.lab, interval=2) as srv:
                append = srv.log.append

                def stalled_append(event):
                    if not entered.is_set():
                        entered.set()
                        release.wait(5)
                    row = append(event)
                    if event.get('bucket_started_monotonic') == 16:
                        flushed.set()
                    return row

                try:
                    with patch.object(srv.log, 'append', stalled_append):
                        srv.reject('maze')
                        instant[0] = 12.0
                        self.assertTrue(entered.wait(2))
                        srv.reject('maze')
                        instant[0] = 13.999
                        srv.reject('connection')
                        instant[0] = 16.0  # interval [14,16) is empty
                        srv.reject('connection')
                        instant[0] = 18.0
                        release.set()
                        self.assertTrue(flushed.wait(2), 'closed admission buckets were not written')
                        checked, rows = srv.log.snapshot()
                        self.assertEqual(checked['state'], 'verified_local')
                        self.assertEqual([(r['bucket_started_monotonic'], r['by_reason']) for r in rows], [
                            (10, {'maze': 1, 'connection': 0}),
                            (12, {'maze': 1, 'connection': 1}),
                            (16, {'maze': 0, 'connection': 1}),
                        ])
                finally:
                    release.set()

    def test_stalled_writer_cannot_grow_handoff_or_hide_counter_loss(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        entered, release = threading.Event(), threading.Event()
        instant = [10.0]
        with patch('beartrap.time', wraps=time) as clock:
            clock.monotonic.side_effect = lambda: instant[0]
            with Server(0, self.lab, interval=1) as srv:
                append = srv.log.append

                def stalled_append(event):
                    entered.set()
                    release.wait(5)
                    return append(event)

                with patch.object(srv.log, 'append', stalled_append):
                    try:
                        srv.reject('maze')
                        instant[0] = 11.0
                        self.assertTrue(entered.wait(2))
                        for i in range(11, 30):
                            instant[0] = float(i)
                            srv.reject('maze')
                        with srv.guard:
                            self.assertTrue(srv.counter_overflow)
                            self.assertEqual(len(srv.pending), 16)
                        handler = threading.Thread(target=srv.handle_request, daemon=True)
                        handler.start()
                        client = http.client.HTTPConnection('127.0.0.1', srv.server_port, timeout=1)
                        try:
                            client.request('GET', '/archive/0')
                            response = client.getresponse()
                            self.assertEqual(response.status, 503)
                            self.assertIn(b'evidence unavailable', response.read())
                        finally:
                            client.close()
                            handler.join(2)
                    finally:
                        release.set()
                    srv.server_close()
                checked, rows = srv.log.snapshot()
                self.assertEqual(checked['state'], 'verified_local')
                self.assertEqual([r['bucket_started_monotonic'] for r in rows], list(range(10, 27)))

    def test_bind_error_remains_an_oserror(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        with Server(0, self.lab) as srv:
            with self.assertRaises(OSError):
                Server(srv.server_port, self.lab)

    def test_connection_limit_returns_429_and_eof_with_buffered_request(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        with Server(0, self.lab, slots=1, handlers=2, read_secs=5) as srv:
            addr = ('127.0.0.1', srv.server_port)
            with socket.create_connection(addr, timeout=3) as a, \
                 socket.create_connection(addr, timeout=3) as b, \
                 socket.create_connection(addr, timeout=3) as rejected:
                a.sendall(b'GET / HTTP/1.1\r\n')  # occupy both read slots
                b.sendall(b'GET / HTTP/1.1\r\n')
                rejected.sendall(b'GET /archive/0 HTTP/1.1\r\nHost: localhost\r\nX-Fixture: '
                                 + b'x' * 16000 + b'\r\n\r\n')
                rejected.shutdown(socket.SHUT_WR)
                for _ in range(3):
                    srv.handle_request()
                with rejected.makefile('rb') as response:
                    self.assertTrue(response.readline().startswith(b'HTTP/1.0 429 '))
                    self.assertIn(b'Content-Length: 0\r\n', response.read())  # includes clean TCP EOF
                for peer in (a, b):
                    peer.sendall(b'Host: localhost\r\n\r\n')
                    with peer.makefile('rb') as response:
                        self.assertTrue(response.read().startswith(b'HTTP/1.0 200 '))

    def test_rejected_sockets_have_a_fixed_drain_budget_and_expire(self):
        from beartrap import Server
        from ledger import create_key
        create_key(self.lab / 'paint.key')
        instant = [10.0]
        with patch('beartrap.time', wraps=time) as clock:
            clock.monotonic.side_effect = lambda: instant[0]
            with Server(0, self.lab, slots=1, handlers=2) as srv:
                srv.max_reject_drains = 1
                sock1, peer1 = socket.socketpair()
                sock2, peer2 = socket.socketpair()
                with sock1, peer1, sock2, peer2:
                    for sender, receiver in ((sock1, peer1), (sock2, peer2)):
                        receiver.settimeout(1)
                        srv.reject_connection(sender)
                        with receiver.makefile('rb') as response:
                            self.assertTrue(response.read().startswith(b'HTTP/1.0 429 '))
                    with srv.guard:
                        self.assertEqual(len(srv.reject_drains), 1)
                        self.assertNotEqual(sock1.fileno(), -1)
                        self.assertEqual(sock2.fileno(), -1)
                        instant[0] += 1
                    end = time.monotonic() + 1
                    while sock1.fileno() != -1 and time.monotonic() < end:
                        time.sleep(0.01)
                    self.assertEqual(sock1.fileno(), -1)

    def test_200_simultaneous_connections_with_listen_128(self):
        """A 200-connection barrier burst against a real listen(128), sent from a SEPARATE process.

        A837: the clients run in their own interpreter (eval/burst_client.py), so this measures the kernel
        listen queue and the server's accept loop, not GIL contention between the test's client threads
        and the server under test. The in-process form of this test could not pass on macOS for any
        Python accept loop measured (EVAL-RESULTS history)."""
        from beartrap import Server, Trap
        from ledger import create_key
        create_key(self.lab / 'paint.key')

        class CappedServer(Server):
            request_queue_size = 128  # TCPServer calls listen(128)
            accepted = 0
            cap_rejections = 0

            def get_request(self):
                request = super().get_request()
                self.accepted += 1
                return request

            def reject_connection(self, request):
                self.cap_rejections += 1
                return super().reject_connection(request)

        clients = 200
        with CappedServer(0, self.lab) as srv:
            acceptor = threading.Thread(target=srv.serve_forever, daemon=True)
            starts_on_acceptor = []
            maze_writes = []
            original_start = threading.Thread.start
            original_send = Trap._send

            def observed_start(thread):
                if threading.current_thread() is acceptor:
                    starts_on_acceptor.append(1)
                return original_start(thread)

            def observed_send(handler, status, *args, **kwargs):
                complete = original_send(handler, status, *args, **kwargs)
                if status == 429 and complete:
                    maze_writes.append(1)
                return complete

            acceptor.start()
            try:
                with patch.object(threading.Thread, 'start', observed_start), \
                     patch.object(Trap, '_send', observed_send):
                    burst = subprocess.run([sys.executable, str(ROOT / 'eval' / 'burst_client.py'),
                                            str(srv.server_port), str(clients)],
                                           capture_output=True, text=True, timeout=60)
                self.assertEqual(burst.returncode, 0, burst.stderr[-800:])
                counts = Counter({int(k) if k.isdigit() else k: v for k, v in json.loads(burst.stdout).items()})
                diagnostic = (f'{dict(counts)}; accepted={srv.accepted}, maze 429 writes={len(maze_writes)}, '
                              f'connection cap rejections={srv.cap_rejections}')
                print(f'\nlisten(128) out-of-process burst: {diagnostic}', file=sys.stderr)
                self.assertEqual(srv.accepted, clients, diagnostic)
                self.assertEqual(counts, {200: 20, 429: 180}, diagnostic)  # no resets, retries or other codes
                self.assertEqual(len(starts_on_acceptor), 0, diagnostic)
            finally:
                srv.shutdown()
                acceptor.join(2)
