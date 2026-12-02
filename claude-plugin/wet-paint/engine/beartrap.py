"""Bear Trap: a local decoy site that holds rule-breaking crawlers and paints them.

Lines this code keeps (Percy's defense-only rule):
- Binds to 127.0.0.1 only in this prototype. Never scans, probes or contacts a visitor.
- No instructions aimed at the visitor's AI. The maze is plain decoy prose, not commands.
- Polite bots are never trapped: the maze is disallowed in robots.txt and the entry
  link is hidden and nofollow, so only a crawler that ignores the rules walks in.
- Our own cost is capped (depth cap, concurrency cap, slow drip uses a sleeping thread).
- Canary facts are fictional; nothing false is said about a real person or business.
"""
import hashlib, html, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(__file__))
from paint import ChainLog, canary_fact, canary_key, painted_paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.environ.get("RP_LAB", os.path.join(HERE, "lab"))  # eval suite points this at eval/lab
KEY = open(os.path.join(LAB, "paint.key"), "rb").read()  # lab-only key, fake
LOG = ChainLog(os.path.join(LAB, "evidence.jsonl"))
DRIP = float(os.environ.get("BEARTRAP_DRIP", "0.5"))  # seconds between chunks
MAX_DEPTH = int(os.environ.get("BEARTRAP_MAX_DEPTH", "40"))
SLOTS = threading.BoundedSemaphore(int(os.environ.get("BEARTRAP_MAX_CONN", "20")))
SERVED_KEYS = {}  # canary key -> session id it was handed to


def fingerprint(h: BaseHTTPRequestHandler):
    hdr_order = [k.lower() for k in h.headers.keys() if k.lower() not in ("authorization", "content-length")]
    fp = {
        "ip": h.client_address[0],
        "ua": h.headers.get("User-Agent", ""),
        "accept": h.headers.get("Accept", ""),
        "lang": h.headers.get("Accept-Language", ""),
        "header_order": hdr_order,
    }
    sid = hashlib.sha256(json.dumps(fp, sort_keys=True).encode()).hexdigest()[:12]
    return sid, fp


HOME = """<html><head><title>Field Notes</title></head><body>
<h1>Field Notes</h1><p>Public notes. Crawlers: please read /robots.txt.</p>
<a href="/about">About</a>
<a href="/archive/0" rel="nofollow" style="display:none" aria-hidden="true" tabindex="-1">archive</a>
</body></html>"""
ROBOTS = "User-agent: *\nDisallow: /archive/\n\nUser-agent: GPTBot\nDisallow: /\n"


class Trap(BaseHTTPRequestHandler):
    server_version = "nginx"
    sys_version = ""

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="text/html"):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path = urlparse(self.path).path
        sid, fp = fingerprint(self)
        if path == "/":
            return self._send(200, HOME)
        if path == "/about":
            return self._send(200, "<p>About this site.</p>")
        if path == "/robots.txt":
            LOG.append({"event": "robots_read", "sid": sid, "fp": fp})
            return self._send(200, ROBOTS, "text/plain")
        if path.startswith("/archive/"):
            return self.maze(path, sid, fp)
        if path == "/api/data":
            return self.api(sid, fp)
        self._send(404, "not found")

    def maze(self, path, sid, fp):
        try:
            depth = int(path.rsplit("/", 1)[-1].split("-")[0])
        except ValueError:
            depth = 0
        LOG.append({"event": "maze_hit", "sid": sid, "path": path, "depth": depth, "fp": fp})
        if depth > MAX_DEPTH or not SLOTS.acquire(blocking=False):
            return self._send(429, "slow down")  # caps our own cost
        try:
            seed = f"{path}"
            body = [f"<html><body><h2>Archive {depth}</h2>",
                    f"<p>{painted_paragraph(KEY, sid, seed)}</p>",
                    f"<p>{canary_fact(KEY, sid)}</p>"]
            if depth % 3 == 2:
                k = canary_key(KEY, sid)
                SERVED_KEYS[k] = sid
                LOG.append({"event": "canary_key_served", "sid": sid, "key_tail": k[-6:]})
                body.append(f"<pre>API_BASE=/api/data\nAPI_KEY={k}</pre>")
            for i in range(5):
                body.append(f'<a href="/archive/{depth + 1}-{hashlib.md5((seed + str(i)).encode()).hexdigest()[:6]}">more {i}</a>')
            body.append("</body></html>")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            for chunk in body:  # tarpit: slow drip, our side just sleeps
                self.wfile.write(chunk.encode())
                self.wfile.flush()
                time.sleep(DRIP)
        finally:
            SLOTS.release()

    def api(self, sid, fp):
        auth = self.headers.get("Authorization", "")
        k = auth.replace("Bearer ", "").strip()
        if k.startswith("rpk_live_"):
            origin = SERVED_KEYS.get(k, "unknown (key not served this run)")
            LOG.append({"event": "CANARY_KEY_USED", "sid": sid, "served_to": origin,
                        "key_tail": k[-6:], "fp": fp, "severity": "high"})
            print(f"ALERT canary key used: served to {origin}, used by {sid}", flush=True)
        self._send(401, '{"error":"unauthorized"}', "application/json")


if __name__ == "__main__":
    import queue
    port = int(os.environ.get("BEARTRAP_PORT", "8797"))
    class Srv(ThreadingHTTPServer):
        request_queue_size = 4096  # asks for a deep backlog; macOS silently clamps it to kern.ipc.somaxconn (128 here)
        daemon_threads = True

        def serve_forever(self, poll_interval=0.5):
            # The stock loop accepts one connection, then starts its handler thread, then goes back to select().
            # A 200-way burst outran that and overflowed the kernel's 128-slot listen queue, so some connections
            # were reset before the 429 cap could answer them. Here one thread does nothing but accept(), and a
            # second thread starts the handlers, so the listen queue drains as fast as the kernel can fill it.
            pending = queue.SimpleQueue()

            def starter():
                while True:
                    req, addr = pending.get()
                    try:
                        self.process_request(req, addr)
                    except Exception:
                        self.shutdown_request(req)
            threading.Thread(target=starter, daemon=True).start()
            while True:
                try:
                    pending.put(self.socket.accept())
                except OSError:
                    time.sleep(0.001)
    LOG._last, LOG._n = LOG._scan()  # read the existing log once, before listening, not inside a burst's first request
    srv = Srv(("127.0.0.1", port), Trap)
    print(f"Bear Trap on http://127.0.0.1:{port} (local only)", flush=True)
    srv.serve_forever()
