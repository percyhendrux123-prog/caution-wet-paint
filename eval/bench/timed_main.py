"""Run TREE/beartrap.py as __main__ with socket.accept timestamped; per-burst accept timing to stderr."""
import os, runpy, socket, sys, threading, time
tree = sys.argv[1]
sys.argv = [os.path.join(tree, 'beartrap.py')]
sys.path.insert(0, tree)
os.chdir(tree)
if os.environ.get('SWITCH'):
    sys.setswitchinterval(float(os.environ['SWITCH']))
TS = []
_accept = socket.socket.accept
def accept(self):
    r = _accept(self)
    TS.append(time.perf_counter())
    return r
socket.socket.accept = accept

def rep():
    while True:
        time.sleep(0.5)
        if len(TS) > 50 and time.perf_counter() - TS[-1] > 0.3:
            ts = TS[:]; TS.clear()
            gaps = sorted((b - a for a, b in zip(ts, ts[1:])), reverse=True)
            print(f'batch n={len(ts)} span_ms={1000*(ts[-1]-ts[0]):.1f} first100_ms={1000*(ts[min(99,len(ts)-1)]-ts[0]):.1f} '
                  f'top_gaps_ms={[round(g*1000,1) for g in gaps[:6]]}', file=sys.stderr, flush=True)
        elif TS and time.perf_counter() - TS[-1] > 0.3:
            TS.clear()
threading.Thread(target=rep, daemon=True).start()
runpy.run_path(sys.argv[0], run_name='__main__')
