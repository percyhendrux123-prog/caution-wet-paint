"""E5 Evasion: a crawler that rotates headers per request (new session id every time).
Pass mark: the evidence tool groups by source IP and timing, so the visits still link to one actor.
Honest limit: on localhost every visitor has IP 127.0.0.1, so the live-log group also contains other test actors.
Grouping is therefore shown three ways: (a) the rotating crawler's own log slice, (b) the live log (merge shown),
(c) a synthetic multi-IP log (clearly labelled synthetic) proving it separates different IPs and gaps over 10 minutes."""
import http.client, os, random, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import evidence
from beartrap import Server, proxy_networks

PAGES = 40


def rotating_crawl():
    rng = random.Random(21)
    st_all, p = [], "/"
    for i in range(PAGES):
        extra = [("User-Agent", "Rot5-%s-%d" % (os.urandom(2).hex(), i)), ("Accept", rng.choice(["*/*", "text/html", "text/plain"])),
                 ("Accept-Language", rng.choice(["en-US", "es", "pt-BR", "ko"])), ("X-Rot-%d" % i, "v")]
        rng.shuffle(extra)
        st, page, _ = C.get(p, dict(extra))
        st_all.append((p, st))
        nxt = [l for l in C.links(page) if l.startswith("/archive/")]
        if st != 200 or not nxt:
            break
        p = nxt[0]
    return st_all


def synthetic():
    """Fake log: actor A rotates headers on 10.0.0.5 within 3 min; actor B on 10.0.0.9 at the same time;
    actor C returns to 10.0.0.5 two hours later (a different visit, beyond the 10 min window)."""
    t = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(1_800_000_000 + s))
    rs = []
    for i in range(12):
        rs.append({"ts": t(i * 15), "event": "maze_hit", "sid": f"A{i:02d}", "fp": {"ip": "10.0.0.5", "ua": f"rot{i}"}})
    for i in range(4):
        rs.append({"ts": t(i * 30), "event": "maze_hit", "sid": f"B{i:02d}", "fp": {"ip": "10.0.0.9", "ua": "steady"}})
    for i in range(3):
        rs.append({"ts": t(7200 + i * 20), "event": "maze_hit", "sid": f"C{i:02d}", "fp": {"ip": "10.0.0.5", "ua": f"later{i}"}})
    gs = evidence.group(rs)
    by = {(g["ip"], g["first"]): set(g["sessions"]) for g in gs}
    A = {f"A{i:02d}" for i in range(12)}
    Bs = {f"B{i:02d}" for i in range(4)}
    Cs = {f"C{i:02d}" for i in range(3)}
    return {"groups": [(g["ip"], g["n_sessions"]) for g in gs], "A_in_one_group": A in by.values(), "B_separate": Bs in by.values(),
            "C_separate_after_gap": Cs in by.values(), "total_groups": len(gs)}


def proxy_fixture():
    """Real loopback HTTP hop; client addresses are synthetic TEST-NET values."""
    import tempfile
    from pathlib import Path
    from ledger import create_key
    spoofed = '203.0.113.200'
    direct = C.mark()
    direct_status, _, _ = C.get('/archive/0', {'X-Forwarded-For': spoofed, 'User-Agent': 'E5-untrusted-fixture'})
    direct_rows = C.rows_since(direct)
    ignored = direct_status == 200 and len(direct_rows) == 1 and direct_rows[0]['fp']['ip'] == '127.0.0.1'
    with tempfile.TemporaryDirectory() as lab:
        create_key(Path(lab, 'paint.key'))
        with Server(0, lab, drip=0, trusted=proxy_networks('127.0.0.1/32')) as upstream:
            class Proxy(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass
                def do_GET(self):
                    c = http.client.HTTPConnection('127.0.0.1', upstream.server_port, timeout=3)
                    try:
                        # Append a fixed fictional hop; upstream must ignore supplied values to its left.
                        fake = '198.51.100.4' if self.path == '/archive/0' else '198.51.100.5'
                        c.request('GET', self.path, headers={'X-Forwarded-For': f'{spoofed}, {fake}',
                                                            'User-Agent': self.headers['User-Agent']})
                        r = c.getresponse()
                        data = r.read()
                        self.send_response(r.status)
                        self.end_headers()
                        self.wfile.write(data)
                    finally:
                        c.close()
            with ThreadingHTTPServer(('127.0.0.1', 0), Proxy) as proxy:
                active = [threading.Thread(target=s.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
                          for s in (upstream, proxy)]
                for t in active:
                    t.start()
                statuses = []
                try:
                    for i in range(13):
                        c = http.client.HTTPConnection('127.0.0.1', proxy.server_port, timeout=3)
                        try:
                            c.request('GET', '/archive/0' if i < 12 else '/archive/1', headers={'User-Agent': f'Proxy-{i}'})
                            r = c.getresponse()
                            statuses.append(r.status)
                            r.read()
                        finally:
                            c.close()
                finally:
                    for s, t in zip((upstream, proxy), active):
                        s.shutdown()
                        t.join(2)
                state, rows = upstream.log.snapshot()
    groups = {g['ip']: g['n_sessions'] for g in evidence.group(rows)}
    return {'groups': groups, 'ignored_untrusted_spoof': ignored,
            'passed': ignored and statuses == [200]*13 and state['state'] == 'verified_local'
            and groups == {'198.51.100.4': 12, '198.51.100.5': 1}}


def run():
    start = C.mark()
    st_all = rotating_crawl()
    rows = C.rows_since(start)
    maze = [r for r in rows if r["event"] == "maze_hit"]
    sids = {r["sid"] for r in maze}
    # (a) own slice
    ga = evidence.group(rows)
    a_one = [g for g in ga if sids <= set(g["sessions"])]
    # (b) whole live log, through the real command
    gb = evidence.group()
    b_one = [g for g in gb if sids <= set(g["sessions"])]
    syn = synthetic()
    proxied = proxy_fixture()
    linked = len(sids) >= 30 and len(a_one) == 1 and len(b_one) == 1
    passed = linked and syn["A_in_one_group"] and syn["B_separate"] and syn["C_separate_after_gap"] and proxied['passed']
    meas = (f"{len(maze)} requests -> {len(sids)} distinct session ids -> {len(a_one)} group in the crawler's own slice "
            f"({a_one[0]['n_sessions'] if a_one else 0} sessions); live log: those sessions fall in 1 group of "
            f"{b_one[0]['n_sessions'] if b_one else 0} sessions (all of localhost shares 127.0.0.1); synthetic multi-IP log: "
            f"rotating source linked={syn['A_in_one_group']}, other IP separate={syn['B_separate']}, 2h-later return separate={syn['C_separate_after_gap']}; loopback proxy passed={proxied['passed']}")
    return C.result("E5", "Evasion (header rotation)", "evidence tool groups by source IP + timing so visits link to one actor", meas, passed,
                    "evidence.py group (new command: same IP, activity gaps <= 10 min). LIMIT: on localhost every visitor shares one IP, "
                    "so live-log groups merge unrelated visitors; real separation by IP is only shown on the synthetic log",
                    distinct_sessions=len(sids), own_slice_groups=[{k: v for k, v in g.items() if k != "sessions"} for g in ga],
                    live_log_groups_top=[{k: v for k, v in g.items() if k != "sessions"} for g in gb[:3]], synthetic=syn, proxy=proxied)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
