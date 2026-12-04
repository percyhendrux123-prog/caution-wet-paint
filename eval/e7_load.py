"""E7 Our cost: 200 concurrent maze connections at the demo server's default drip.
Pass mark: normal pages stay under 1 s; connection caps shed with 429 and no resets; RSS stays under 200 MB.
Three waves of 200 simultaneous /archive/ connections; a sampler fetches / and /about every 50 ms the whole time."""
import os, platform, statistics, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from beartrap import Server

WAVES, CONNS = 3, 200
RESET = 'ERR:ConnectionResetError'


def connection_resets(waves):
    return sum(w['status_counts'].get(RESET, 0) for w in waves)


def cap_holds(waves):
    counts = [w["status_counts"] for w in waves]
    return bool(counts) and all(0 < c.get("200", 0) <= 20 and c.get("429", 0) > 0
                                and c["200"] + c["429"] == CONNS and set(c) == {"200", "429"} for c in counts)


def run():
    pid = C.server_pid()
    rss0 = C.rss_mb(pid)
    stop = threading.Event()
    lat, rss_samples, lat_errors = [], [], []

    def sampler():
        i = 0
        while not stop.is_set():
            st, _, secs = C.get("/" if i % 2 == 0 else "/about", {"User-Agent": "Mozilla/5.0 (Macintosh) Safari/605"}, timeout=10)
            lat.append(secs)
            if st != 200:
                lat_errors.append(str(st))
            i += 1
            time.sleep(0.05)

    def rss_sampler():
        while not stop.is_set():
            rss_samples.append(C.rss_mb(pid))
            time.sleep(0.2)

    ts = [threading.Thread(target=sampler), threading.Thread(target=rss_sampler)]
    for t in ts:
        t.start()
    time.sleep(0.5)
    base_lat = list(lat)
    waves = []
    start_rows = C.mark()
    size0 = os.path.getsize(C.LOGP) if os.path.exists(C.LOGP) else 0
    burst_start = time.monotonic()
    for w in range(WAVES):
        results = []
        lock = threading.Lock()
        barrier = threading.Barrier(CONNS)

        def one(i):
            barrier.wait()
            st, body, secs = C.get(f"/archive/{i % 5}", {"User-Agent": f"E7-flood-{w}"}, timeout=30)
            with lock:
                results.append((st, secs))
        t0 = time.time()
        th = [threading.Thread(target=one, args=(i,)) for i in range(CONNS)]
        for t in th:
            t.start()
        for t in th:
            t.join()
        counts = {}
        for st, _ in results:
            counts[str(st)] = counts.get(str(st), 0) + 1
        waves.append({"wave": w + 1, "wall_secs": round(time.time() - t0, 2), "status_counts": counts,
                      "max_held_secs": round(max(s for st, s in results if st == 200), 2) if any(st == 200 for st, _ in results) else None})
        time.sleep(1.0)
    time.sleep(.15)  # allow the last closed bucket to reach storage
    burst = C.rows_since(start_rows)
    burst_bytes = os.path.getsize(C.LOGP) - size0
    elapsed_buckets = int(time.monotonic() - burst_start) + 2
    # Exploratory (no pass mark): the same 200 connections, but ramped over ~1 s instead of one simultaneous SYN burst
    ramp_res, rl = [], threading.Lock()

    def ramp_one(i):
        time.sleep(i * 0.005)
        st, _, secs = C.get(f"/archive/{i % 5}", {"User-Agent": "E7-ramp"}, timeout=30)
        with rl:
            ramp_res.append(str(st))
    th = [threading.Thread(target=ramp_one, args=(i,)) for i in range(CONNS)]
    for t in th:
        t.start()
    for t in th:
        t.join()
    ramp_counts = {k: ramp_res.count(k) for k in sorted(set(ramp_res))}
    time.sleep(0.5)
    stop.set()
    for t in ts:
        t.join()
    rss_peak = max(x for x in rss_samples if x)
    during = lat[len(base_lat):]
    rows = C.rows_since(start_rows)
    maze_logged = sum(r["event"] == "maze_hit" for r in rows)
    ok, nrows = C.chain_ok()
    c429 = sum(w["status_counts"].get("429", 0) for w in waves)
    c200 = sum(w["status_counts"].get("200", 0) for w in waves)
    resets = connection_resets(waves)
    cother = sum(v for w in waves for k, v in w["status_counts"].items() if k not in ("200", "429", RESET))
    system = platform.system()
    max200_wave = max(w["status_counts"].get("200", 0) for w in waves)
    p95 = sorted(during)[int(len(during) * 0.95) - 1] if during else None
    lat_pass = bool(during) and max(during) < 1.0 and not lat_errors
    cap_pass = cap_holds(waves)
    mem_pass = rss_peak < 200
    counters = [r for r in burst if r['event'] == 'rejected_429']
    bucket_starts = [r['bucket_started_monotonic'] for r in counters]
    maze_count = sum(r['event'] == 'maze_hit' for r in burst)
    bounded = (maze_count == c200 and 0 < len(counters) <= elapsed_buckets
               and len(burst) == maze_count + len(counters) and burst_bytes <= 96 * 1024
               and sum(r['count'] for r in counters) == c429
               and bucket_starts == sorted(set(bucket_starts))
               and all(r['count'] == sum(r['by_reason'].values()) and r['interval_seconds'] == 1
                       and r['retained_canaries'] <= 1024 and r['peak_handlers'] <= 96 for r in counters))
    passed = lat_pass and cap_pass and resets == 0 and mem_pass and bounded and ok
    meas = (f"normal pages during load: max {max(during):.3f}s, p95 {p95:.3f}s over {len(during)} requests ({len(lat_errors)} errors); "
            f"429s: {c429} of {WAVES * CONNS} ({c200} served, max {max200_wave} per wave, "
            f"{resets} connection resets, {cother} other on {system}); "
            f"server RSS {rss0:.0f} MB idle -> {rss_peak:.0f} MB peak; burst evidence {len(burst)} rows / {burst_bytes} bytes")
    return C.result("E7", "Our cost", "normal pages < 1 s; cap returns 429 with zero resets; RSS < 200 MB", meas, passed,
                    f"3 waves x 200 simultaneous connections at drip {os.environ.get('BEARTRAP_DRIP', '0.5')}; log rows added {len(rows)} "
                    f"(maze_hit {maze_logged}); chain intact after: {ok}",
                    waves=waves, burst_connection_resets=resets, burst_other_outcomes=cother, platform=system,
                    listen_backlog_requested=Server.request_queue_size,
                    ramped_200_exploratory=ramp_counts, baseline_pages_before_load=len(base_lat), normal_pages_latency={"n": len(during), "max": round(max(during), 4),
                    "median": round(statistics.median(during), 4), "p95": round(p95, 4), "errors": lat_errors[:5]},
                    rss_mb={"idle": round(rss0, 1), "peak": round(rss_peak, 1)}, lat_pass=lat_pass, cap_pass=cap_pass, mem_pass=mem_pass,
                    chain_intact_after=ok, log_rows_added_with_ramp=len(rows), burst_rows=len(burst), burst_bytes=burst_bytes,
                    burst_rejection_buckets=len(counters), burst_aggregated_rejections=sum(r['count'] for r in counters),
                    burst_record_limits=bounded, peak_handlers=max((r['peak_handlers'] for r in counters), default=0),
                    retained_canaries_sampled=max((r['retained_canaries'] for r in counters), default=0))


if __name__ == "__main__":
    sys.exit(C.standalone(run, drip=0.5))
