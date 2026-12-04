"""Darwin baseline control for test_200_simultaneous_connections_with_listen_128 (AXIOM r4, archived unchanged below).

A bare tight accept() loop with listen(128) and 200 in-process clients released together on an Event.
Run: python3 eval/a824_darwin_accept_control.py tight. Prints accepted count and client outcomes.
On macOS (kern.ipc.somaxconn=128) it records kernel resets with no server work at all; compare
the listen(128) test's accepted count against this, not against 200.
"""
# Control: does a bare tight Python accept loop with listen(128) survive 200 simultaneous connects on Darwin?
import socket, threading, collections, sys, time
mode = sys.argv[1]  # 'tight' or 'blocking-close'
srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(('127.0.0.1', 0)); srv.listen(128); port = srv.getsockname()[1]
accepted = []
def loop():
    while True:
        try: c, _ = srv.accept()
        except OSError: return
        accepted.append(c)
threading.Thread(target=loop, daemon=True).start()
res = collections.Counter(); go = threading.Event(); lock = threading.Lock()
def client():
    go.wait()
    s = socket.socket(); s.settimeout(5)
    try:
        s.connect(('127.0.0.1', port)); s.sendall(b'GET / HTTP/1.0\r\n\r\n')
        time.sleep(1.5); s.sendall(b'x')  # probe for RST
        r = 'ok'
    except Exception as e: r = type(e).__name__
    with lock: res[r] += 1
    s.close()
ts = [threading.Thread(target=client) for _ in range(200)]
[t.start() for t in ts]; time.sleep(0.3); go.set(); [t.join() for t in ts]
print(mode, 'accepted', len(accepted), dict(res))
