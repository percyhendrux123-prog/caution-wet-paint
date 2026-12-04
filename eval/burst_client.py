"""Out-of-process burst client for the listen(128) regression (A837).

Opens N HTTP connections released together on a barrier and prints a JSON count of outcomes
(HTTP status or exception name). It runs in its own interpreter so the client threads do not share
the server's GIL: the test then measures the kernel listen queue and the server's accept loop,
not contention between the test harness and the server under test.

Usage: python3 eval/burst_client.py PORT [N] [PATH_PREFIX]
"""
from collections import Counter
from contextlib import closing
import http.client
import json
import sys
import threading


def main(argv):
    port = int(argv[1])
    clients = int(argv[2]) if len(argv) > 2 else 200
    prefix = argv[3] if len(argv) > 3 else '/archive/'
    ready = threading.Barrier(clients, timeout=20)
    counts, lock = Counter(), threading.Lock()

    def get(i):
        try:
            ready.wait()
        except threading.BrokenBarrierError:
            outcome = 'BrokenBarrierError'
        else:
            with closing(http.client.HTTPConnection('127.0.0.1', port, timeout=10)) as conn:
                try:
                    conn.request('GET', f'{prefix}{i % 5}')
                    response = conn.getresponse()
                    response.read()
                    outcome = response.status
                except (OSError, http.client.HTTPException) as exc:
                    outcome = type(exc).__name__
        with lock:
            counts[str(outcome)] += 1

    threads = [threading.Thread(target=get, args=(i,)) for i in range(clients)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(json.dumps(dict(counts), sort_keys=True))


if __name__ == '__main__':
    main(sys.argv)
