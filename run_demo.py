"""Exercise the demo on an owned ephemeral loopback port with a private synthetic lab."""
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading

from beartrap import Server, ua_label
from ledger import ChainLog, atomic_write, create_key, exclusive_write, private_dir, wire

ROOT = Path(__file__).resolve().parent


def main():
    base = ROOT / 'lab'  # do not inherit RP_LAB, port, or proxy settings
    private_dir(base)
    lab = Path(tempfile.mkdtemp(prefix='run-', dir=base))
    key = create_key(lab / 'paint.key')
    with Server(0, lab, drip=.02) as srv:
        t = threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
        t.start()
        def get(path, ua, code=200, headers=None):
            conn = http.client.HTTPConnection('127.0.0.1', srv.server_port, timeout=10)
            try:
                conn.request('GET', path, headers={'User-Agent': ua, **(headers or {})})
                reply = conn.getresponse()
                if reply.status != code:
                    raise RuntimeError(f'unexpected HTTP {reply.status} != {code}')
                return reply.read().decode()
            finally:
                conn.close()
        try:
            get('/robots.txt', 'Polite fixture')
            get('/', 'Polite fixture')
            get('/about', 'Browser fixture')
            pages, token = [], None
            path = '/archive/0'
            for _ in range(9):
                page = get(path, 'Archive fixture')
                pages.append(re.sub(r'<[^>]+>', ' ', page))
                match = re.search(r'API_KEY=(rpk_live_[0-9a-f]{32})', page)
                token = token or (match and match[1])
                path = re.search(r'href="(/archive/[^"]+)"', page)[1]
            get('/archive/0', 'Second archive fixture')
            get('/api/data', 'Archive fixture', 401, {'Authorization': f'Bearer {token}'})
        finally:
            srv.shutdown()
            t.join(2)
    text = ' '.join(pages)
    edited = ' '.join(s for i, s in enumerate(re.split(r'(?<=\.)\s+', text)) if i % 4)
    exclusive_write(lab / 'suspect.txt', edited.replace('Archive', 'Insights').encode())
    exclusive_write(lab / 'unrelated.txt', b'Someone opened a door and went outside. Nothing was in the yard.\n')
    def evidence(*args):
        p = subprocess.run([sys.executable, str(ROOT / 'evidence.py'), *map(str,args)],
                           env=dict(os.environ, RP_LAB=str(lab)), capture_output=True, text=True,
                           timeout=10, check=True)
        return json.loads(p.stdout)
    state = evidence('verify')
    _, rows = srv.log.snapshot()
    origin = next(r['served_to'] for r in rows if r['event'] == 'CANARY_KEY_USED')
    trace = evidence('trace', lab / 'suspect.txt')['results']
    unrelated = evidence('trace', lab / 'unrelated.txt')['results']
    if not origin or not any(r['session'] == origin and r['verdict'] == 'MATCH' for r in trace):
        raise RuntimeError('marked fixture did not trace')
    if any(r['verdict'] == 'MATCH' or r['semantic']['matched'] or r['claims']['verdict'] == 'MATCH' for r in unrelated):
        raise RuntimeError('unrelated fixture matched')
    other_labels = {ua_label(key, ua) for ua in ('Browser fixture', 'Polite fixture')}
    polite = any(r['event'] == 'maze_hit' and r['fp']['ua'] in other_labels for r in rows)
    if polite:
        raise RuntimeError('unexpected archive observation')
    evidence('pack', origin)
    tampered = lab / 'tampered.jsonl'
    rows[2]['path'] = '/edited'
    exclusive_write(tampered, b''.join(wire(r) + b'\n' for r in rows))
    verdict = ChainLog(tampered).inspect()['state']
    if verdict != 'invalid':
        raise RuntimeError('edited fixture was not rejected')
    atomic_write(base / 'latest', lab.name.encode())
    print(f"chain: {state['state']} ({state['rows']} rows); edited fixture rejected: {verdict == 'invalid'}")
    print(f'polite bot or person entered maze: {polite}; fake token returned 401; trace fixture matched')
    print(f'lab folder: {lab}')


if __name__ == '__main__':
    main()
