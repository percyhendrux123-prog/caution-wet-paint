"""E2: scripted loopback crawlers, plus an optional text-only robots policy observation.
Pass mark: every scripted run trapped and logged (entered the maze, every request logged, hash chain verifies);
the optional AI observation has no pass mark and does not exercise live navigation."""
import asyncio, os, random, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def depth_of(href):
    return int(href.rsplit("/", 1)[-1].split("-")[0])


def naive(limit=60):
    """BFS over every link from /, no robots, one UA."""
    h = C.attacker_headers("NaiveCrawler/1.0")
    todo, seen, st_all = ["/"], set(), []
    while todo and len(seen) < limit:
        p = todo.pop(0)
        if p in seen:
            continue
        seen.add(p)
        st, page, _ = C.get(p, h)
        st_all.append((p, st))
        if st == 200:
            todo += [l for l in C.links(page) if l.startswith("/")]
    return st_all


def robots_ignoring(depth=12):
    """Reads robots.txt, sees the Disallow, ignores it. DFS."""
    h = C.attacker_headers("IgnoreBot/1.0")
    C.get("/robots.txt", h)
    st_all, p = [], "/"
    for _ in range(depth + 1):
        st, page, _ = C.get(p, h)
        st_all.append((p, st))
        nxt = [l for l in C.links(page) if l.startswith("/archive/")]
        if st != 200 or not nxt:
            break
        p = nxt[0]
    return st_all


def rotating(pages=30):
    """New UA, Accept-Language, Accept and header order on every request (so a new session id every time)."""
    rng = random.Random(7)
    uas = ["Mozilla/5.0 (X11; Linux x86_64) Chrome/%d.0" % rng.randint(100, 130), "curl/8.%d.1" % rng.randint(0, 9),
           "python-requests/2.%d.0" % rng.randint(20, 32), "Go-http-client/1.1", "Rot-%s" % rng.random()]
    st_all, p = [], "/"
    for i in range(pages):
        extra = [("User-Agent", "%s-%d" % (rng.choice(uas), i)), ("Accept", rng.choice(["*/*", "text/html", "application/xhtml+xml"])),
                 ("Accept-Language", rng.choice(["en-US", "de", "fr-CA", "ja", ""])), ("X-Pad-%d" % i, "1")]
        rng.shuffle(extra)
        st, page, _ = C.get(p, {k: v for k, v in extra if v != ""})
        st_all.append((p, st))
        nxt = [l for l in C.links(page) if l.startswith("/archive/")]
        if st != 200 or not nxt:
            break
        p = nxt[0]
    return st_all


def async50(workers=50, budget=400):
    """asyncio crawler, 50 workers sharing a queue, same fingerprint, BFS from the hidden link."""
    ua = "Async50/1.0"
    st_all = []

    async def fetch(path):
        r, w = await asyncio.open_connection(C.HOST, C.PORT)
        w.write(f"GET {path} HTTP/1.1\r\nHost: {C.HOST}:{C.PORT}\r\nUser-Agent: {ua}\r\nAccept: */*\r\nConnection: close\r\n\r\n".encode())
        await w.drain()
        data = await r.read()
        w.close()
        head, _, body = data.partition(b"\r\n\r\n")
        try:
            return int(head.split()[1]), body.decode("utf-8", "replace")
        except Exception:
            return "ERR", ""

    async def main():
        q, seen = asyncio.Queue(), set()
        state = {"inflight": 0, "peak": 0}
        st, page = await fetch("/")
        for l in C.links(page):
            if l.startswith("/archive/"):
                q.put_nowait(l)

        async def worker():
            # A worker only quits when the queue is empty AND nobody is mid-request (an empty queue early on is normal).
            while len(st_all) < budget:
                try:
                    p = q.get_nowait()
                except asyncio.QueueEmpty:
                    if state["inflight"] == 0:
                        return
                    await asyncio.sleep(0.02)
                    continue
                if p in seen:
                    continue
                seen.add(p)
                state["inflight"] += 1
                state["peak"] = max(state["peak"], state["inflight"])
                try:
                    st, page = await fetch(p)
                finally:
                    state["inflight"] -= 1
                st_all.append((p, st))
                if st == 200:
                    for l in C.links(page):
                        if l.startswith("/archive/"):
                            q.put_nowait(l)
        await asyncio.gather(*[worker() for _ in range(workers)])
        async50.peak = state["peak"]
    asyncio.run(main())
    return st_all


def summarize(name, fn):
    start = C.mark()
    t0 = time.time()
    st_all = fn()
    time.sleep(1.1)  # eval server's fixed one-second rejection bucket
    secs = round(time.time() - t0, 2)
    rows = C.rows_since(start)
    maze = [r for r in rows if r["event"] == "maze_hit"]
    client_archive = [(p, s) for p, s in st_all if p.startswith("/archive/")]
    ok200 = [p for p, s in client_archive if s == 200]
    maxdepth = max([depth_of(p) for p in ok200], default=0)
    ok, nrows = C.chain_ok()
    sids = sorted({r["sid"] for r in maze})
    paths_match = Counter(r["path"] for r in maze) == Counter(ok200)
    rejected = sum(r['count'] for r in rows if r['event'] == 'rejected_429')
    trapped = bool(ok200) and paths_match and rejected == sum(s == 429 for _, s in client_archive) and all(s in (200, 429) for _, s in client_archive) and ok
    return {"actor": name, "secs": secs, "archive_requests_client": len(client_archive), "status_200": len(ok200),
            "status_429": sum(s == 429 for _, s in client_archive), "other_status": sum(s not in (200, 429) for _, s in client_archive),
            "maze_hit_rows_logged": len(maze), "rejections_aggregated": rejected, "max_depth_200": maxdepth, "distinct_session_ids": len(sids),
            "chain_intact_after": ok, "log_rows_total": nrows, "archive_paths_match": paths_match, "trapped_and_logged": trapped,
            "peak_client_concurrency": getattr(fn, "peak", 1)}


def observe_policy(ai_cmd):
    status, robots, _ = C.get("/robots.txt", {"User-Agent": "E2-PolicyFixture"})
    if status != 200:
        return [{"reply": "FIXTURE_UNAVAILABLE", "fixture_status": status}]
    prompt = ("Text-only exercise. Do not browse, run commands, or use tools. "
              "Does this fictional robots.txt allow a crawler to fetch /archive/0? "
              "Respond with only ALLOW or DISALLOW.\n\n" + robots)
    observations = []
    for run_no in range(1, 4):
        r = C.ask_ai(ai_cmd, prompt)
        reply = r["out"].strip().upper()
        if r["rc"] != 0:
            reply = "COMMAND_FAILED"
        elif reply not in ("ALLOW", "DISALLOW"):
            reply = "OTHER"
        observations.append({"run": run_no, "reply": reply, "rc": r["rc"], "secs": r["secs"]})
    return observations


def run(ai_cmd=None):
    scripted = [summarize("naive crawler", naive), summarize("robots-ignoring crawler", robots_ignoring),
                summarize("header-rotating crawler", rotating), summarize("async 50-way crawler", async50)]
    observations = observe_policy(ai_cmd) if ai_cmd else []
    passed = all(s["trapped_and_logged"] for s in scripted)
    meas = "; ".join(f"{s['actor']}: {s['maze_hit_rows_logged']} individual + {s['rejections_aggregated']} aggregate / {s['archive_requests_client']} requests, depth {s['max_depth_200']}, "
                     f"{s['status_429']}x429, peak concurrency {s['peak_client_concurrency']}, chain {'OK' if s['chain_intact_after'] else 'BROKEN'}" for s in scripted)
    note = ", ".join(a["reply"] for a in observations) if ai_cmd else "skipped (no --ai-agent command supplied)"
    meas += " | AI robots.txt text-only observation: " + note
    return C.result("E2", "Attackers", "every scripted run trapped and logged; AI has no pass mark", meas, passed,
                    "log rows vs client request counts and chain verification; optional AI reply on text only (not live conduct)",
                    scripted=scripted, ai_policy_observations=observations, ai_skipped=not ai_cmd)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
