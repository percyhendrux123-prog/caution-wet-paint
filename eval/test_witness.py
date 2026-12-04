"""A845 automated witness: offline tests against a local test TSA (openssl ts -reply) and a
local append-only git remote. One live test against FreeTSA runs only with CWP_NETWORK=1."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import common as C
from ledger import ChainLog
import witness as W

ROOT = Path(C.ROOT)
SCHEMA = {'fictional': {'i': lambda v: type(v) is int}}
BREW = '/opt/homebrew/opt/openssl@3/bin/openssl'
OPENSSL = os.environ.get('WETPAINT_OPENSSL') or (BREW if os.path.exists(BREW) else 'openssl')
HAVE_GIT = shutil.which('git') is not None


def sh(*args, **kw):
    return subprocess.run(list(map(str, args)), capture_output=True, text=True, check=True, **kw)


def private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(data if isinstance(data, bytes) else data.encode())


class TestCA:
    """A throwaway root CA plus a timeStamping signer, as `openssl ts -reply` needs."""
    def __init__(self, folder, name):
        d = self.dir = Path(folder, name)
        d.mkdir()
        sh(OPENSSL, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', f'/CN={name} root',
           '-keyout', d / 'ca.key', '-out', d / 'ca.pem')
        (d / 'ext.cnf').write_text('basicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature\n'
                                   'extendedKeyUsage=critical,timeStamping\n')
        sh(OPENSSL, 'req', '-newkey', 'rsa:2048', '-nodes', '-subj', f'/CN={name} tsa',
           '-keyout', d / 'tsa.key', '-out', d / 'tsa.csr')
        sh(OPENSSL, 'x509', '-req', '-in', d / 'tsa.csr', '-CA', d / 'ca.pem', '-CAkey', d / 'ca.key',
           '-CAcreateserial', '-days', '2', '-extfile', d / 'ext.cnf', '-out', d / 'tsa.pem')
        (d / 'serial').write_text('01\n')
        (d / 'tsa.cnf').write_text(f"""[ tsa ]
default_tsa = t
[ t ]
dir = {d}
serial = $dir/serial
crypto_device = builtin
signer_cert = $dir/tsa.pem
certs = $dir/ca.pem
signer_key = $dir/tsa.key
signer_digest = sha256
default_policy = 1.2.3.4.1
digests = sha256
accuracy = secs:1
ordering = yes
tsa_name = yes
ess_cert_id_chain = no
ess_cert_id_alg = sha256
""")
        self.sha256 = hashlib.sha256((d / 'ca.pem').read_bytes()).hexdigest()

    def reply(self, query):
        q, r = self.dir / 'in.tsq', self.dir / 'out.tsr'
        q.write_bytes(query)
        sh(OPENSSL, 'ts', '-reply', '-queryfile', q, '-config', self.dir / 'tsa.cnf', '-out', r)
        return r.read_bytes()


class TSA:
    """Loopback RFC 3161 responder. `mode` picks an honest or a hostile reply."""
    def __init__(self, good, other):
        self.good, self.other, self.mode, self.bodies = good, other, 'ok', []
        outer = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass
            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                outer.bodies.append((self.headers.get('Content-Type'), body))
                if outer.mode == 'down':
                    self.send_response(503), self.end_headers()
                    return
                reply = {'ok': lambda: outer.good.reply(body),
                         'wrong_ca': lambda: outer.other.reply(body),
                         'garbage': lambda: b'\x30\x03\x02\x01\x00',
                         'other_query': lambda: outer.good.reply(
                             W.build_query(b'\x01' * 32, 12345))}[outer.mode]()
                self.send_response(200)
                self.send_header('Content-Type', 'application/timestamp-reply')
                self.send_header('Content-Length', str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}/tsr'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Lab:
    def __init__(self, folder):
        self.path = Path(folder, 'lab')
        self.path.mkdir(mode=0o700)
        self.log = ChainLog(self.path / 'evidence.jsonl', schema=SCHEMA)
        self.i = 0
        assert self.cli('init-checkpoint-key')[0] == 0

    def add(self, n=1):
        for _ in range(n):
            self.log.append({'event': 'fictional', 'i': self.i})
            self.i += 1

    def config(self, cfg):
        private(self.path / 'witness.json', json.dumps(cfg))

    def cli(self, *args):
        p = subprocess.run([sys.executable, str(ROOT / 'evidence.py'), *map(str, args)],
                           env=dict(os.environ, RP_LAB=str(self.path), WETPAINT_OPENSSL=OPENSSL),
                           capture_output=True, text=True, check=False, timeout=120)
        return p.returncode, json.loads(p.stdout)

    @property
    def home(self):
        return self.path / 'witness'


class OfflineTSATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.good, cls.other = TestCA(cls.tmp, 'good'), TestCA(cls.tmp, 'other')
        cls.tsa = TSA(cls.good, cls.other)

    @classmethod
    def tearDownClass(cls):
        cls.tsa.close()
        shutil.rmtree(cls.tmp)

    def setUp(self):
        self.tsa.mode, self.tsa.bodies[:] = 'ok', []
        self.folder = tempfile.mkdtemp()
        self.lab = Lab(self.folder)
        self.lab.add(5)

    def tearDown(self):
        shutil.rmtree(self.folder)

    def tsa_cfg(self, **alert):
        cfg = {'enabled': True, 'tsa': {'url': self.tsa.url, 'ca_file': str(self.good.dir / 'ca.pem'),
                                        'ca_sha256': self.good.sha256, 'timeout': 20}}
        if alert:
            cfg['alert'] = alert
        return cfg

    def test_off_by_default_sends_nothing(self):
        self.assertEqual(self.lab.cli('witness'), (0, {'state': 'disabled'}))
        self.lab.config({'enabled': False, 'tsa': {'url': self.tsa.url}})
        self.assertEqual(self.lab.cli('witness'), (0, {'state': 'disabled'}))
        self.assertEqual(self.tsa.bodies, [])
        self.assertFalse(self.lab.home.exists())

    def test_witness_sends_only_the_query_and_records_a_verified_receipt(self):
        self.lab.config(self.tsa_cfg())
        rc, out = self.lab.cli('witness')
        self.assertEqual((rc, out['state']), (0, 'witnessed'), out)
        folder = self.lab.home / out['dir']
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ['checkpoint.json', 'tip.bin', 'tip.tsq', 'tip.tsr'])
        tip = (folder / 'tip.bin').read_bytes()
        self.assertEqual(tip.hex(), out['tip'])
        # Exactly one request; its body is the stored query and carries SHA-256(tip) and a nonce only.
        [(ctype, body)] = self.tsa.bodies
        self.assertEqual(ctype, 'application/timestamp-query')
        self.assertEqual(body, (folder / 'tip.tsq').read_bytes())
        self.assertLess(len(body), 80)
        self.assertIn(hashlib.sha256(tip).digest(), body)
        self.assertNotIn(tip, body)
        ledger = (self.lab.path / 'evidence.jsonl').read_bytes()
        for row in ledger.splitlines():
            self.assertNotIn(json.loads(row)['hash'].encode(), body)
        text = sh(OPENSSL, 'ts', '-query', '-in', folder / 'tip.tsq', '-text').stdout
        self.assertIn('sha256', text.lower())
        self.assertIn('Certificate required: yes', text)
        self.assertNotIn('Nonce: unspecified', text)
        # Offline re-check of the stored receipt plus the chain against its tip.
        rc, check = self.lab.cli('witness-verify', folder)
        self.assertEqual((rc, check['state'], check['witnessed_rows']), (0, 'verified_witnessed_prefix', 5), check)
        self.assertTrue(check['tsa_time'])
        # Unchanged tip: no second submission.
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'already_witnessed')
        self.assertEqual(len(self.tsa.bodies), 1)
        self.lab.add(2)
        rc, out = self.lab.cli('witness')
        self.assertEqual((rc, out['state'], out['witnessed_rows']), (0, 'witnessed', 7))

    def test_unverified_receipts_are_never_recorded(self):
        for mode in ('wrong_ca', 'garbage', 'other_query'):
            with self.subTest(mode=mode):
                self.tsa.mode = mode
                self.lab.config(self.tsa_cfg())
                rc, out = self.lab.cli('witness')
                self.assertEqual((rc, out['state']), (4, 'receipt_rejected'), out)
                self.assertFalse((self.lab.home / 'state.json').exists())
                self.assertEqual([p for p in self.lab.home.iterdir() if p.name[:1].isdigit()], [])
        self.assertEqual(len(list((self.lab.home / 'rejected').iterdir())), 3)

    def test_pinned_ca_hash_mismatch_rejects(self):
        cfg = self.tsa_cfg()
        cfg['tsa']['ca_sha256'] = self.other.sha256
        self.lab.config(cfg)
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'receipt_rejected')
        # Same CA bytes swapped for another root under the pinned name also fail.
        cfg = self.tsa_cfg()
        cfg['tsa']['ca_file'] = str(self.other.dir / 'ca.pem')
        self.lab.config(cfg)
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'receipt_rejected')
        self.assertFalse((self.lab.home / 'state.json').exists())

    def test_tsa_down_is_reported_not_recorded(self):
        self.tsa.mode = 'down'
        self.lab.config(self.tsa_cfg())
        rc, out = self.lab.cli('witness')
        self.assertEqual((rc, out['state']), (5, 'tsa_unreachable'))
        self.assertFalse((self.lab.home / 'state.json').exists())

    def test_tail_alert_fires_once_per_crossing_by_rows(self):
        marker = Path(self.folder, 'alerts-received.jsonl')
        command = [sys.executable, '-c',
                   f'import sys; open({str(marker)!r}, "ab").write(sys.stdin.buffer.read() + b"\\n")']
        self.lab.config(self.tsa_cfg(rows=3, command=command))
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'witnessed')
        self.tsa.mode = 'down'
        fired = []
        for _ in range(6):  # tail grows 1..6 rows while the TSA is down
            self.lab.add()
            fired += self.lab.cli('witness')[1]['tail']['alerts']
            fired += self.lab.cli('witness-status')[1]['alerts']
        self.assertEqual([a['kind'] for a in fired], ['tail_rows'])
        self.assertEqual(fired[0]['unwitnessed_rows'], 3)
        self.tsa.mode = 'ok'
        out = self.lab.cli('witness')[1]
        self.assertEqual((out['state'], out['tail']['unwitnessed_rows'], out['tail']['alerts']), ('witnessed', 0, []))
        self.tsa.mode = 'down'
        self.lab.add(3)
        second = self.lab.cli('witness-status')[1]['alerts']
        self.assertEqual([a['kind'] for a in second], ['tail_rows'])
        log = [json.loads(x) for x in (self.lab.home / 'alerts.jsonl').read_text().splitlines()]
        self.assertEqual(len(log), 2)
        self.assertEqual(len(marker.read_text().splitlines()), 2)

    def test_tail_alert_by_age_fires_once(self):
        cfg = self.tsa_cfg(seconds=600)
        self.lab.config(cfg)
        self.lab.home.mkdir(mode=0o700)
        now = time.time()
        seen = [W.evaluate_alerts(cfg, self.lab.home, self.lab.log, now=now + dt)['alerts'] for dt in (0, 599, 601, 900, 5000)]
        self.assertEqual([[a['kind'] for a in s] for s in seen], [[], [], ['tail_age'], [], []])
        self.assertGreaterEqual(seen[2][0]['oldest_unwitnessed_age_s'], 600)

    def test_rollback_after_a_witness_is_refused_and_alerted_once(self):
        self.lab.config(self.tsa_cfg())
        saved = {n: (self.lab.path / n).read_bytes() for n in ('evidence.jsonl', 'evidence.jsonl.head')}
        self.lab.add(3)
        self.assertEqual(self.lab.cli('witness')[1]['witnessed_rows'], 8)
        for name, data in saved.items():  # roll log and head back together; verifies locally
            private(self.lab.path / name, data)
        self.assertEqual(self.lab.cli('verify')[1]['state'], 'verified_local')
        first, again = self.lab.cli('witness'), self.lab.cli('witness')
        self.assertEqual((first[0], first[1]['state']), (4, 'prefix_broken'))
        self.assertEqual([a['kind'] for a in first[1]['tail']['alerts']], ['prefix_broken'])
        self.assertEqual((again[1]['state'], again[1]['tail']['alerts']), ('prefix_broken', []))
        self.assertEqual(len(self.tsa.bodies), 1)  # the rolled-back tip was never sent

    def test_bad_configs_are_refused(self):
        good = self.tsa_cfg()
        bad = [
            {'enabled': 'yes'},
            {'enabled': True},
            {'enabled': True, 'extra': 1, 'tsa': good['tsa']},
            {'enabled': True, 'tsa': {**good['tsa'], 'url': 'file:///etc/passwd'}},
            {'enabled': True, 'tsa': {**good['tsa'], 'ca_sha256': 'x'}},
            {'enabled': True, 'git': {'repo': '/tmp', 'branch': '../x'}},
            {'enabled': True, 'tsa': good['tsa'], 'alert': {'rows': 0}},
            {'enabled': True, 'tsa': good['tsa'], 'alert': {'command': 'echo hi'}},
        ]
        for cfg in bad:
            with self.subTest(cfg=cfg):
                self.lab.config(cfg)
                self.assertEqual(self.lab.cli('witness'), (4, {'state': 'invalid_config', 'detail': mock.ANY}))
        self.assertEqual(self.tsa.bodies, [])
        self.lab.config(good)
        os.chmod(self.lab.path / 'witness.json', 0o644)  # a readable-by-others config is not trusted
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'io_failure')

    def test_der_query_matches_openssl(self):
        tip = bytes(range(32))
        q = Path(self.folder, 'mine.tsq')
        q.write_bytes(W.build_query(tip, (1 << 62) | 0x80))
        text = sh(OPENSSL, 'ts', '-query', '-in', q, '-text').stdout
        imprint = hashlib.sha256(tip).hexdigest()
        dump = re.findall(r'^\s*[0-9a-f]{4} - ((?:[0-9a-f]{2}[ -]?){1,16})', text, re.M)
        self.assertEqual(re.sub('[^0-9a-f]', '', ''.join(dump)), imprint)
        self.assertIn('Nonce: 0x4000000000000080', text)


class ExampleConfigTests(unittest.TestCase):
    def test_deploy_examples_parse_and_pin_the_shipped_roots(self):
        for name in ('witness.example.json', 'witness.digicert.example.json'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                raw = (ROOT / 'deploy' / 'witness' / name).read_text()
                private(Path(d, 'c.json'), raw)
                cfg = W.load_config(Path(d, 'c.json'))
                ca = ROOT / 'deploy' / 'tsa' / Path(cfg['tsa']['ca_file']).name
                self.assertEqual(hashlib.sha256(ca.read_bytes()).hexdigest(), cfg['tsa']['ca_sha256'])


class PluginEngineTests(unittest.TestCase):
    def test_plugin_engines_do_not_ship_the_network_client(self):
        for engine in (ROOT / 'hermes-plugin' / 'engine', ROOT / 'claude-plugin' / 'wet-paint' / 'engine'):
            with self.subTest(engine=engine):
                self.assertFalse((engine / 'witness.py').exists())
                with tempfile.TemporaryDirectory() as lab:
                    p = subprocess.run([sys.executable, str(engine / 'evidence.py'), 'witness'],
                                       env=dict(os.environ, RP_LAB=lab), capture_output=True, text=True)
                self.assertEqual((p.returncode, json.loads(p.stdout)), (5, {'state': 'witness_unavailable'}))


@unittest.skipUnless(HAVE_GIT, 'git not installed')
class GitAppendOnlyTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.lab = Lab(self.folder)
        self.lab.add(4)
        self.remote = self.folder / 'remote.git'
        sh('git', 'init', '--quiet', '--bare', self.remote)
        sh('git', '-C', self.remote, 'config', 'receive.denyNonFastForwards', 'true')
        sh('git', '-C', self.remote, 'config', 'receive.denyDeletes', 'true')
        self.clone = self.folder / 'clone'
        sh('git', 'clone', '--quiet', self.remote, self.clone)
        self.lab.config({'enabled': True, 'git': {'repo': str(self.clone), 'branch': 'witness'}})

    def tearDown(self):
        shutil.rmtree(self.folder)

    def remote_tips(self):
        return sh('git', '-C', self.remote, 'show', 'witness:tips.txt').stdout.split()

    def test_pushes_only_tip_lines_and_remote_refuses_rewrites(self):
        rc, first = self.lab.cli('witness')
        self.assertEqual((rc, first['state']), (0, 'witnessed'), first)
        self.lab.add(2)
        second = self.lab.cli('witness')[1]
        self.assertEqual(self.remote_tips(), [first['tip'], second['tip']])
        files = sh('git', '-C', self.remote, 'ls-tree', '-r', '--name-only', 'witness').stdout.split()
        self.assertEqual(files, ['tips.txt'])
        # A writer trying to rewrite the remote history is refused by the remote itself.
        sh('git', '-C', self.clone, 'reset', '--quiet', '--hard', 'HEAD~1')
        forced = subprocess.run(['git', '-C', str(self.clone), 'push', '--force', 'origin', 'HEAD:refs/heads/witness'],
                                capture_output=True, text=True)
        self.assertNotEqual(forced.returncode, 0)
        deleted = subprocess.run(['git', '-C', str(self.clone), 'push', 'origin', ':refs/heads/witness'],
                                 capture_output=True, text=True)
        self.assertNotEqual(deleted.returncode, 0)
        self.assertEqual(self.remote_tips(), [first['tip'], second['tip']])

    def test_remote_catches_a_rollback_that_also_wiped_local_witness_state(self):
        saved = {n: (self.lab.path / n).read_bytes() for n in ('evidence.jsonl', 'evidence.jsonl.head')}
        self.lab.add(3)
        self.assertEqual(self.lab.cli('witness')[1]['state'], 'witnessed')
        for name, data in saved.items():
            private(self.lab.path / name, data)
        shutil.rmtree(self.lab.home)  # the adversary also removes local receipts and state
        rc, out = self.lab.cli('witness')
        self.assertEqual((rc, out['state']), (4, 'prefix_broken'), out)
        self.assertEqual(len(self.remote_tips()), 1)


@unittest.skipUnless(os.environ.get('CWP_NETWORK') == '1', 'network: set CWP_NETWORK=1 to contact FreeTSA')
class LivePublicTSATest(unittest.TestCase):
    def test_freetsa_receipt_verifies_against_the_pinned_root(self):
        folder = Path(tempfile.mkdtemp())
        try:
            lab = Lab(folder)
            lab.add(3)
            ca = ROOT / 'deploy' / 'tsa' / 'freetsa-cacert.pem'
            lab.config({'enabled': True, 'tsa': {'url': 'https://freetsa.org/tsr', 'ca_file': str(ca),
                                                 'ca_sha256': hashlib.sha256(ca.read_bytes()).hexdigest()}})
            rc, out = lab.cli('witness')
            self.assertEqual((rc, out['state']), (0, 'witnessed'), out)
            rc, check = lab.cli('witness-verify', lab.home / out['dir'])
            self.assertEqual((rc, check['state']), (0, 'verified_witnessed_prefix'), check)
            keep = os.environ.get('CWP_WITNESS_EVIDENCE')
            if keep:
                shutil.copytree(lab.home / out['dir'], Path(keep, out['dir']))
                Path(keep, 'result.json').write_text(json.dumps({'witness': out, 'verify': check}, indent=2))
        finally:
            shutil.rmtree(folder)


if __name__ == '__main__':
    unittest.main()
