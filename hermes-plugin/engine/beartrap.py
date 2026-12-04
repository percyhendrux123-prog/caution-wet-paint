"""Loopback fictional decoy. Requests and server writes are not evidence of identity or receipt."""
from collections import OrderedDict, deque
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import math
import os
from pathlib import Path
import queue
import re
import select
import socket
import sys
import threading
import time
from urllib.parse import urlsplit

from ledger import ChainLog, SchemaError, private_dir, read_key
from paint import canary_fact, canary_key, claim_heading, claim_sentences, painted_paragraph, semantic_facts

HOME = '''<html><head><title>Field Notes</title></head><body>
<h1>Field Notes</h1><p>Public notes. Crawlers: please read /robots.txt.</p>
<a href="/about">About</a>
<a href="/archive/0" rel="nofollow" style="display:none" aria-hidden="true" tabindex="-1">archive</a>
</body></html>'''
ROBOTS = 'User-agent: *\nDisallow: /archive/\n\nUser-agent: GPTBot\nDisallow: /\n'
ARCHIVE = re.compile(r'/archive/([0-9]{1,5})(?:-[0-9a-f]{6})?\Z')
REJECT = b'HTTP/1.0 429 Too Many Requests\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'


def proxy_networks(value):
    return tuple(ipaddress.ip_network(x.strip()) for x in value.split(',') if x.strip())


def client_ip(peer, headers, trusted):
    def known(ip):
        return any(ip in cidr for cidr in trusted)
    address = ipaddress.ip_address(peer)
    if not known(address):
        return str(address)
    values = headers.get_all('X-Forwarded-For', [])
    if len(values) != 1 or len(values[0]) > 512 or '%' in values[0]:
        return str(address)
    parts = values[0].split(',')
    if len(parts) > 16:
        return str(address)
    try:
        chain = [ipaddress.ip_address(x.strip()) for x in parts]
    except ValueError:
        return str(address)
    return next((str(ip) for ip in reversed(chain) if not known(ip)), str(address))


def ua_label(key, ua):
    return hmac.digest(key, b'ua\0' + ua[:512].encode(), 'sha256').hex()[:16]


def fingerprint(h):
    ip = client_ip(h.client_address[0], h.headers, h.server.trusted)
    ua = ua_label(h.server.key, h.headers.get('User-Agent', ''))
    fields = [ip, ua, h.headers.get('Accept', '')[:256], h.headers.get('Accept-Language', '')[:128],
              [k.lower() for k in h.headers.keys()[:32] if k.lower() not in
               ('authorization', 'content-length', 'x-forwarded-for', 'forwarded', 'connection')]]
    sid = hmac.digest(h.server.key, b'session\0' + json.dumps(fields).encode(), 'sha256').hex()[:24]
    return sid, {'ip': ip, 'ua': ua}


class CanaryCache:
    def __init__(self, capacity, ttl):
        self.capacity, self.ttl = capacity, ttl
        self.items, self.lock = OrderedDict(), threading.Lock()

    def _expire(self, now):
        while self.items and next(iter(self.items.values()))[0] <= now:
            self.items.popitem(last=False)

    def put(self, token, sid, now=None):
        with self.lock:
            now = time.monotonic() if now is None else now
            self._expire(now)
            self.items.pop(token, None)
            self.items[token] = (now + self.ttl, sid)
            if len(self.items) > self.capacity:
                self.items.popitem(last=False)

    def get(self, token, now=None):
        with self.lock:
            self._expire(time.monotonic() if now is None else now)
            return self.items.get(token, (None, None))[1]

    def size(self, now=None):
        with self.lock:
            self._expire(time.monotonic() if now is None else now)
            return len(self.items)


class Trap(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, chunks, content_type='text/html', drip=0, token=None):
        try:
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Cache-Control', 'no-transform')
            self.send_header('X-Accel-Buffering', 'no')
            self.send_header('Connection', 'close')
            self.end_headers()
            for i, chunk in enumerate(chunks):
                if i and drip:
                    time.sleep(drip)
                self.wfile.write(chunk.encode())
                if token is not None and i == 1:
                    self.server.canaries.put(*token)  # completed token chunk, not verified client receipt
            return True
        except OSError:
            return False

    def do_GET(self):
        srv = self.server
        if not srv.write_phase(self.connection):
            return
        try:
            path = urlsplit(self.path).path
        except ValueError:
            return self._send(400, ['bad request'])
        if path == '/':
            return self._send(200, [HOME])
        if path == '/about':
            return self._send(200, ['<p>About this site.</p>'])
        if path == '/robots.txt':
            sid, fp = fingerprint(self)
            complete = self._send(200, [ROBOTS], 'text/plain')
            return srv.record(event='robots_read', sid=sid, fp=fp, status=200, complete=complete)
        if match := ARCHIVE.fullmatch(path):
            return self.maze(path, int(match[1]))
        if path == '/api/data':
            return self.api()
        self._send(404, ['not found'])

    def maze(self, path, depth):
        srv = self.server
        if depth > srv.max_depth or not srv.slots.acquire(blocking=False):
            srv.reject('maze')
            return self._send(429, ['slow down'])
        try:
            if srv.storage_full or srv.counter_overflow:
                return self._send(503, ['evidence unavailable'])
            sid, fp = fingerprint(self)
            key = srv.key
            body = [f'<html><body><h2>Archive {depth}</h2><p>{painted_paragraph(key, sid, path)}</p>',
                    f'<h3>{claim_heading(depth)}</h3><ul>'  # A851 claim channel: true claims, as a notes list
                    + ''.join(f'<li>{c}</li>' for c in claim_sentences(key, sid, depth)) + '</ul>']
            token = None
            if depth % 3 == 2:
                k = canary_key(key, sid)
                token = (k, sid)
                body.append(f'<pre>API_BASE=/api/data\nAPI_KEY={k}</pre>')
            body.append(f'<p>{canary_fact(key, sid)}</p>' + ''.join(f'<p>{f}</p>' for f in semantic_facts(key, sid)))
            for i in range(5):
                suffix = hashlib.sha256((path + str(i)).encode()).hexdigest()[:6]
                body.append(f'<a href="/archive/{depth+1}-{suffix}">more {i}</a>')
            body.append('</body></html>')
            complete = self._send(200, body, drip=srv.drip, token=token)
            srv.record(event='maze_hit', sid=sid, path=path, depth=depth, fp=fp, status=200, complete=complete)
        finally:
            srv.slots.release()

    def api(self):
        auth = self.headers.get('Authorization', '')
        complete = self._send(401, ['{"error":"unauthorized"}'], 'application/json')
        match = re.fullmatch(r'Bearer (rpk_live_[0-9a-f]{32})', auth)
        if match:
            sid, fp = fingerprint(self)
            self.server.record(event='CANARY_KEY_USED', sid=sid, served_to=self.server.canaries.get(match[1]),
                               fp=fp, status=401, complete=complete)


class Server(ThreadingHTTPServer):
    # Explicit bounded socket backlog above the eval burst; the kernel may clamp it.
    request_queue_size = 512
    max_pending_accepts = 256
    dispatch_workers = 4
    accept_linger = 0.02  # seconds a burst batch may keep draining before admission wakes
    max_pending_buckets = 16
    max_reject_drains = 256
    reject_drain_secs = 0.2

    def __init__(self, port, lab, *, drip=0.5, trusted=(), handlers=96,
                 slots=20, max_depth=40, read_secs=2, write_secs=8, interval=5,
                 canaries=1024, ttl=600, max_bytes=16 * 1024 * 1024):
        if not (1 <= slots < handlers <= 256 and 1 <= interval <= 3600
                and 0 <= drip <= 1 and 0 < read_secs <= 30 and 0 < write_secs <= 60
                and 1 <= canaries <= 10000 and 1 <= ttl <= 86400 and 1 <= max_bytes <= 64 * 1024 * 1024):
            raise ValueError('invalid resource limits')
        self.key = read_key(Path(lab) / 'paint.key')
        self.log = ChainLog(Path(lab) / 'evidence.jsonl', max_bytes=max_bytes)
        private_dir(lab)
        self.log.startup()
        self.drip, self.trusted, self.max_depth = drip, trusted, max_depth
        self.slots = threading.BoundedSemaphore(slots)
        self.canaries = CanaryCache(canaries, ttl)
        self.handlers, self.read_secs, self.write_secs = handlers, read_secs, write_secs
        self.interval, self.peak_handlers = interval, 0
        self.active, self.guard = {}, threading.Lock()
        self.requests, self.reject_drains = deque(), deque()
        self.requests_ready = threading.Condition(self.guard)
        # Accept handoff: deque append/popleft are atomic, and SimpleQueue is a C-level wakeup, so the
        # accept loop takes no Python lock or Condition per connection. incoming_ready is never taken
        # on the hot path; it remains for observers that wait on len(incoming).
        self.incoming = deque()
        self.incoming_tokens = queue.SimpleQueue()
        self.incoming_ready = threading.Condition()
        self.accept_lock = threading.Lock()  # start/stop handshake only
        self.accept_stop, self.accept_stopped = threading.Event(), threading.Event()
        self.accept_started = False
        self.window, self.counters = math.floor(time.monotonic() / interval), {'maze': 0, 'connection': 0}
        self.storage_full = False
        self.counter_overflow = False
        self.pending = deque()
        self.buckets_ready = threading.Condition(self.guard)
        self.done = threading.Event()
        super().__init__(('127.0.0.1', port), Trap)
        self.counter_writer = threading.Thread(target=self.flush_buckets, daemon=True)
        self.watchdog = threading.Thread(target=self.maintenance, daemon=True)
        try:
            self.counter_writer.start()
            self.watchdog.start()
            for _ in range(handlers):
                threading.Thread(target=self.worker, daemon=True).start()
            for _ in range(self.dispatch_workers):
                threading.Thread(target=self.dispatch, daemon=True).start()
        except BaseException:
            self.server_close()
            raise

    def serve_forever(self, poll_interval=0.05):
        """Accept-only loop with a lock-free bounded handoff. No admission, writes or closes here.

        A burst is drained in one batch: a blocking accept() for the first connection, then
        nonblocking accepts until the kernel queue is empty, and only then are the dispatchers woken.
        Handing off each connection as it arrived woke admission threads mid-burst; they competed for
        the GIL and slowed the drain enough to overflow a 128-entry listen queue on macOS.
        """
        with self.accept_lock:
            if self.accept_stop.is_set():
                return
            self.accept_started = True
        incoming, tokens, stop = self.incoming, self.incoming_tokens, self.accept_stop
        limit, accept, listener = self.max_pending_accepts, self.get_request, self.socket
        try:
            while not stop.is_set():
                room = limit - len(incoming)  # single producer: only falls while we wait
                if room <= 0:
                    stop.wait(0.001)  # dispatch pool saturated; the kernel backlog holds the rest
                    continue
                batch = []
                listener.setblocking(True)  # wait in the syscall with the GIL released
                while len(batch) < room:
                    try:
                        batch.append(accept())
                    except BlockingIOError:
                        # Kernel queue empty. Inside a burst, wait briefly (GIL released) for the next
                        # arrival before waking admission; a lone connection is handed off at once.
                        wait = self.accept_linger - (time.perf_counter() - started)
                        if len(batch) > 1 and wait > 0 and select.select([listener], [], [], wait)[0]:
                            continue
                        break
                    except ConnectionAbortedError:
                        continue  # the peer left before accept completed
                    except OSError:
                        if not batch and not stop.is_set():
                            stop.wait(0.01)  # avoid a hot loop on resource exhaustion
                        break
                    if len(batch) == 1:
                        first = time.monotonic()  # the read deadline starts at the earliest accept
                        started = time.perf_counter()
                        listener.setblocking(False)
                if stop.is_set():
                    for request, _ in batch:
                        self.shutdown_request(request)  # includes the shutdown wake-up connection
                    break
                if not batch:
                    continue
                deadline = first + self.read_secs
                for request, addr in batch:
                    incoming.append((request, addr, deadline))
                for _ in batch:
                    tokens.put(None)
        finally:
            self.accept_stopped.set()

    def shutdown(self):
        with self.accept_lock:
            self.accept_stop.set()
            started = self.accept_started
        for _ in range(self.dispatch_workers):
            self.incoming_tokens.put(None)
        if not started:
            return
        # A blocking accept() has no portable interrupt, so wake it with one loopback connection.
        while not self.accept_stopped.wait(0.05):
            try:
                socket.create_connection(self.server_address[:2], timeout=0.2).close()
            except OSError:
                pass

    def dispatch(self):
        # A small fixed pool owns admission and cap refusals, including socket writes.
        while True:
            self.incoming_tokens.get()
            if self.accept_stop.is_set():
                return
            try:
                request, addr, deadline = self.incoming.popleft()
            except IndexError:
                continue  # the watchdog already expired it
            try:
                request.setblocking(True)  # accept() inheritance varies across platforms
                self.process_request(request, addr, deadline)
            except Exception:
                self.handle_error(request, addr)
                self.shutdown_request(request)

    def process_request(self, request, addr, deadline=None):
        with self.requests_ready:
            now = time.monotonic()
            deadline = now + self.read_secs if deadline is None else deadline
            if self.done.is_set() or deadline <= now:
                disposition = 'expired'
            elif len(self.active) < self.handlers:
                # Queued sockets count against the same cap and the same read deadline.
                self.active[request] = deadline
                self.peak_handlers = max(self.peak_handlers, len(self.active))
                self.requests.append((request, addr))
                self.requests_ready.notify()
                disposition = 'near' if len(self.active) * 4 >= self.handlers * 3 else 'admitted'
            else:
                self._reject_locked('connection')
                disposition = 'reject'
        if disposition == 'reject':
            self.reject_connection(request)
        elif disposition == 'near':
            # Let admitted workers run without delaying the next kernel accept.
            time.sleep(0.001)
        elif disposition == 'expired':
            self.shutdown_request(request)

    def reject_connection(self, request):
        # One nonblocking write attempt has no socket wait, even at the cap.
        # Half-close first; a bounded grace period lets us discard unread input
        # without holding a dispatcher or a request handler.
        try:
            request.setblocking(False)
            request.sendall(REJECT)
            request.shutdown(socket.SHUT_WR)
        except OSError:
            pass
        else:
            with self.guard:
                if not self.done.is_set() and len(self.reject_drains) < self.max_reject_drains:
                    self.reject_drains.append((time.monotonic() + self.reject_drain_secs, request))
                    return
        request.close()

    def worker(self):
        while True:
            with self.requests_ready:
                self.requests_ready.wait_for(lambda: self.requests or self.done.is_set())
                if self.done.is_set():
                    return
                request, addr = self.requests.popleft()
            self.process_request_thread(request, addr)

    def process_request_thread(self, request, addr):
        try:
            super().process_request_thread(request, addr)
        finally:
            with self.guard:
                self.active.pop(request, None)

    def write_phase(self, request):
        with self.guard:
            if self.active.get(request, 0) <= time.monotonic():
                return False
            self.active[request] = time.monotonic() + self.write_secs
            return True

    def reject(self, reason):
        with self.guard:
            self._reject_locked(reason)

    def _reject_locked(self, reason):
        self._roll_bucket(time.monotonic())
        if not (self.done.is_set() or self.storage_full or self.counter_overflow):
            self.counters[reason] += 1

    def _roll_bucket(self, now):
        """Under guard: close the previous admission window without any storage I/O."""
        window = math.floor(now / self.interval)
        if self.window == window or self.done.is_set():
            return
        counts = self.counters
        if any(counts.values()) and not (self.storage_full or self.counter_overflow):
            if len(self.pending) == self.max_pending_buckets:
                # Do not merge windows or overwrite data to hide a storage outage.
                self.counter_overflow = True
            else:
                self.pending.append(dict(event='rejected_429', count=sum(counts.values()), by_reason=counts,
                                         bucket_started_monotonic=self.window * self.interval,
                                         interval_seconds=self.interval, peak_handlers=self.peak_handlers,
                                         retained_canaries=self.canaries.size(now)))
                self.buckets_ready.notify()
        self.window, self.counters = window, dict.fromkeys(counts, 0)

    def record(self, **event):
        if self.storage_full:
            return
        try:
            if self.log.append(event) is not None:
                return
        except SchemaError as exc:
            # Refused at the ledger boundary and logged outside the chain; storage keeps running.
            print(f'evidence event refused: {exc}', file=sys.stderr, flush=True)
            return
        except (OSError, ValueError) as exc:
            print(f'evidence stopped: {type(exc).__name__}', file=sys.stderr, flush=True)
        self.storage_full = True

    def maintenance(self):
        while not self.done.wait(0.05):
            now = time.monotonic()
            expired = []
            while True:  # lock-free: dispatchers may pop concurrently
                try:
                    if self.incoming[0][2] > now:
                        break
                    item = self.incoming.popleft()
                except IndexError:
                    break
                if item[2] > now:  # a dispatcher took the expired head first
                    self.incoming.appendleft(item)
                    break
                expired.append(item[0])
            for req in expired:
                self.shutdown_request(req)
            with self.guard:
                now = time.monotonic()
                for req, deadline in self.active.items():
                    if deadline <= now:
                        try:
                            req.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                for _ in range(len(self.reject_drains)):
                    deadline, req = self.reject_drains.popleft()
                    try:
                        if deadline > now and req.recv(16384):
                            self.reject_drains.append((deadline, req))
                            continue
                    except BlockingIOError:
                        self.reject_drains.append((deadline, req))
                        continue
                    except OSError:
                        pass
                    req.close()
                self._roll_bucket(now)
            self.canaries.size()

    def flush_buckets(self):
        while True:
            with self.buckets_ready:
                self.buckets_ready.wait_for(lambda: self.pending or self.done.is_set())
                if not self.pending:
                    return
                bucket = self.pending.popleft()
            self.record(**bucket)  # May block; never hold the socket/deadline lock here.

    def server_close(self):
        # TCPServer also calls this on bind failure, before any workers started.
        self.shutdown()  # stop ownership transfers before closing the handoff
        super().server_close()
        if not hasattr(self, 'watchdog'):
            return
        with self.buckets_ready:
            self._roll_bucket(time.monotonic())
            self.done.set()
            while self.requests:
                req, _ = self.requests.popleft()
                self.active.pop(req, None)
                self.shutdown_request(req)
            while self.reject_drains:
                _, req = self.reject_drains.popleft()
                req.close()
            self.requests_ready.notify_all()
            self.buckets_ready.notify_all()
        while True:
            try:
                req = self.incoming.popleft()[0]
            except IndexError:
                break
            self.shutdown_request(req)
        if self.watchdog.is_alive():
            self.watchdog.join()
        if self.counter_writer.is_alive():
            self.counter_writer.join(timeout=1)


def main():
    lab = Path(os.environ.get('RP_LAB', Path(__file__).resolve().parent / 'lab'))
    try:
        with Server(int(os.environ.get('BEARTRAP_PORT', '8797')), lab,
                    drip=float(os.environ.get('BEARTRAP_DRIP', '0.5')),
                    max_depth=int(os.environ.get('BEARTRAP_MAX_DEPTH', '40')),
                    slots=int(os.environ.get('BEARTRAP_MAX_CONN', '20')),
                    trusted=proxy_networks(os.environ.get('BEARTRAP_TRUSTED_PROXIES', '')),
                    interval=int(os.environ.get('BEARTRAP_COUNTER_SECONDS', '5'))) as srv:
            print(f'Bear Trap on http://127.0.0.1:{srv.server_port} (local only)', flush=True)
            srv.serve_forever()
    except (OSError, ValueError) as exc:
        sys.exit(f'cannot start local demo: {exc}')


if __name__ == '__main__':
    main()
