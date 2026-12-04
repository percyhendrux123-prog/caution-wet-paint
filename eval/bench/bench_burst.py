"""A824 host bench: 200-way simultaneous burst (E7 client shape) against one engine tree (port 8799).

Usage: python3 bench_burst.py TREE LABEL [waves]
Starts TREE/beartrap.py on 127.0.0.1:8799 with a throwaway lab, sends `waves` bursts of 200
barrier-released GET /archive/i, and prints one JSON line per wave: outcome counts, resets, server
CPU seconds, and the client-side connect span (kernel handshakes, not userspace accepts).
For server-side accept() throughput, set BENCH_SERVER=eval/bench/timed_main.py: the server then
prints one `batch n=.. span_ms=..` line per burst (first to last accept()) to stderr.
Example (macOS, interleave trees): python3 eval/bench/bench_burst.py /path/to/f0b7fc6-tree f0b7fc6 3
Synthetic localhost traffic only.
"""
import http.client, json, os, socket, subprocess, sys, tempfile, threading, time, collections

tree, label = sys.argv[1], sys.argv[2]
waves = int(sys.argv[3]) if len(sys.argv) > 3 else 3
PORT, CONNS = 8799, 200
lab = tempfile.mkdtemp(prefix='bench-lab-', dir=os.environ.get('TMPDIR'))
sys.path.insert(0, tree)
try:
    from ledger import create_key
    from pathlib import Path
    create_key(Path(lab, 'paint.key'))
except (ImportError, AttributeError):
    with open(os.path.join(lab, 'paint.key'), 'wb') as f:
        f.write(os.urandom(32))
env = {k: v for k, v in os.environ.items() if not k.startswith('BEARTRAP_')}
env.update(BEARTRAP_PORT=str(PORT), BEARTRAP_DRIP='0.5', RP_LAB=lab, BEARTRAP_COUNTER_SECONDS='1')
script = os.environ.get('BENCH_SERVER') or os.path.join(tree, 'beartrap.py')
args = [sys.executable, script] + ([tree] if os.environ.get('BENCH_SERVER') else [])
errf = open(os.path.join(lab, 'server.err'), 'w')
p = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL, stderr=errf)
try:
    for _ in range(100):
        try:
            socket.create_connection(('127.0.0.1', PORT), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.05)
    time.sleep(0.5)
    load = os.getloadavg()[0]
    for w in range(waves):
        barrier = threading.Barrier(CONNS + 1)
        out, lock, connected = collections.Counter(), threading.Lock(), []

        def one(i):
            barrier.wait()
            c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)
            try:
                c.connect()
                with lock:
                    connected.append(time.perf_counter())
                c.request('GET', f'/archive/{i % 5}', headers={'User-Agent': f'bench-{w}'})
                r = c.getresponse(); r.read(); k = str(r.status)
            except Exception as e:
                k = 'ERR:' + type(e).__name__
            finally:
                c.close()
            with lock:
                out[k] += 1
        def cpu():
            v = subprocess.run(['ps', '-o', 'time=', '-p', str(p.pid)], capture_output=True, text=True).stdout.strip()
            m, sec = v.split(':'); return int(m) * 60 + float(sec)
        th = [threading.Thread(target=one, args=(i,)) for i in range(CONNS)]
        for t in th:
            t.start()
        cpu0 = cpu()
        barrier.wait(); t0 = time.perf_counter()
        for t in th:
            t.join()
        cpu_s = round(cpu() - cpu0, 3)
        span = (max(connected) - t0) if connected else None
        print(json.dumps(dict(label=label, wave=w + 1, load1=round(load, 2), outcomes=dict(out),
                              cpu_s=cpu_s, resets=sum(v for k, v in out.items() if k.startswith('ERR')),
                              connect_span_ms=round(span * 1000, 1) if span else None,
                              accepts_per_s=round(len(connected) / span) if span else None)), flush=True)
        time.sleep(1.0)
finally:
    p.terminate(); p.wait(5); errf.close()
    if os.environ.get('BENCH_SERVER'):
        print(open(os.path.join(lab, 'server.err')).read()[-600:], file=sys.stderr)
