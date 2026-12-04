"""E8: fixed defensive tamper fixtures; test an independent retained tip, not a remote service."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import common as C
from e6_integrity import rechain
from ledger import ChainLog, exclusive_write, wire


def run():
    with tempfile.TemporaryDirectory() as working, tempfile.TemporaryDirectory() as retained:
        lab = Path(working)
        path = lab / 'evidence.jsonl'
        log = ChainLog(path, schema={'fictional': {'i': lambda v: type(v) is int}, 'unwitnessed': {}})
        def cli(*args):
            import os
            p = subprocess.run([sys.executable, str(Path(C.ROOT, 'evidence.py')), *map(str, args)],
                               env=dict(os.environ, RP_LAB=working), capture_output=True, text=True, check=False)
            return p.returncode, json.loads(p.stdout)
        original = [log.append({'event': 'fictional', 'i': i}) for i in range(16)]
        cp, witness_path = lab / 'local.json', Path(retained, 'tip.bin')
        init, _ = cli('init-checkpoint-key')
        export, description = cli('checkpoint', '--local', cp, '--tip-out', witness_path)
        tip = witness_path.read_bytes()
        tail = log.append({'event': 'unwitnessed'})
        local, witnessed = cli('verify', '--witness', witness_path)
        fast_rc, fast = cli('verify', '--resume', cp)
        expected = [*original, tail]
        def fixture(rows):
            path.write_bytes(b''.join(wire(r) + b'\n' for r in rows))
            Path(log.head_path).write_bytes(wire({'n': len(rows), 'hash': rows[-1]['hash']}))
        caught, accepted = 0, 0
        for i in range(len(original)):
            rows = [dict(r) for r in expected]
            rows[i]['i'] = -1
            fixture(rechain(rows, i))
            accepted += log.inspect()['state'] == 'verified_local'
            caught += log.inspect(witness=tip)['state'] == 'invalid'
        rows = [dict(r) for r in expected]
        rows[-1]['event'] = 'rewritten unwitnessed tail'
        fixture(rechain(rows, len(original)))
        tail_outside = log.inspect(witness=tip)['state'] == 'verified_witnessed_prefix'
        passed = (caught == accepted == 16 and not any((init, export, local, fast_rc))
                  and len(tip) == description['tip_bytes'] == 32 and witnessed['witnessed_rows'] == 16
                  and fast['state'] == 'verified_tail' and fast['rows_scanned'] == 1 and tail_outside)
        return C.result('E8', 'Independent tip', '16/16 witnessed-prefix Tier C edits rejected',
                        f'{caught}/16 caught with witness, {16-accepted}/16 without; tail-only fixture remains unwitnessed',
                        passed, 'Two separate temporary directories emulate independent retention; no remote service contacted.',
                        witnessed_caught=caught, trials=16, local_caught=16-accepted, witness_bytes=len(tip),
                        resume_tail_rows=fast['rows_scanned'], tail_deliberately_unprotected=tail_outside)
