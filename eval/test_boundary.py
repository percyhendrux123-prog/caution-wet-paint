"""A844: adversarial tests for the plugin boundary (one or more per threat in BOUNDARY.md) and a fuzz run.

Run from the repository root:  python3 -m unittest eval.test_boundary   (or discover -s eval)
FUZZ_CASES (default 10000) sets the size of each random run.
"""
import importlib.util
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ledger  # noqa: E402
from ledger import ChainLog  # noqa: E402

RUNNER = ROOT / 'claude-plugin' / 'wet-paint' / 'scripts' / 'wetpaint.py'
HERMES = ROOT / 'hermes-plugin'
CASES = int(os.environ.get('FUZZ_CASES', '10000'))
SID = 'a1b2c3d4e5f6a7b8c9d0e1f2'
FP = {'ip': '127.0.0.1', 'ua': '0123456789abcdef'}


def valid_event(rng=None, kind=None):
    rng = rng or random.Random(0)
    kind = kind or rng.choice(['robots_read', 'maze_hit', 'CANARY_KEY_USED', 'rejected_429'])
    sid = ''.join(rng.choice('0123456789abcdef') for _ in range(24))
    fp = {'ip': rng.choice(['127.0.0.1', '10.0.0.%d' % rng.randrange(256), '::1']),
          'ua': ''.join(rng.choice('0123456789abcdef') for _ in range(16))}
    if kind == 'robots_read':
        return {'event': kind, 'sid': sid, 'fp': fp, 'status': 200, 'complete': rng.random() < .5}
    if kind == 'maze_hit':
        depth = rng.randrange(41)
        return {'event': kind, 'sid': sid, 'path': f'/archive/{depth}', 'depth': depth, 'fp': fp,
                'status': 200, 'complete': True}
    if kind == 'CANARY_KEY_USED':
        return {'event': kind, 'sid': sid, 'served_to': rng.choice([None, sid]), 'fp': fp,
                'status': 401, 'complete': True}
    a, b = rng.randrange(100), rng.randrange(100)
    return {'event': kind, 'count': a + b, 'by_reason': {'maze': a, 'connection': b},
            'bucket_started_monotonic': rng.randrange(10 ** 6), 'interval_seconds': 5,
            'peak_handlers': rng.randrange(97), 'retained_canaries': rng.randrange(1025)}


def load_runner():
    spec = importlib.util.spec_from_file_location('wetpaint_under_test', RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_hermes():
    name = 'wet_paint_boundary_under_test'
    spec = importlib.util.spec_from_file_location(name, HERMES / '__init__.py',
                                                  submodule_search_locations=[str(HERMES)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class Base(unittest.TestCase):
    def setUp(self):
        base = os.environ.get('TMPDIR') or tempfile.gettempdir()
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix='wp-a844-', dir=base)))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.lab = self.tmp / 'lab'
        self.lab.mkdir(mode=0o700)
        self.path = self.lab / 'evidence.jsonl'
        self.log = ChainLog(self.path)

    def state(self):
        return self.log.inspect()['state']

    def chain_bytes(self):
        return self.path.read_bytes() if self.path.exists() else b''

    def assert_refused(self, event):
        before = self.chain_bytes()
        with self.assertRaises(ValueError):
            self.log.append(event)
        self.assertEqual(self.chain_bytes(), before, 'a refused event changed the chain')

    def cli_verify(self, lab=None):
        p = subprocess.run([sys.executable, str(ROOT / 'evidence.py'), 'verify'], capture_output=True, text=True,
                           env=dict(os.environ, RP_LAB=str(lab or self.lab)), timeout=120)
        return p.returncode, json.loads(p.stdout)


class T1MalformedInput(Base):
    def test_hook_refuses_non_object_arguments(self):
        hermes = load_hermes()
        handlers = {}
        hermes.register(type('Ctx', (), {'register_tool': lambda s, name, handler, **k: handlers.__setitem__(name, handler)})())
        with mock.patch.object(hermes, '_home', return_value=str(self.tmp / 'home')):
            for bad in ('{"path": "/tmp/x"', ['path'], 7, '{}'):
                with self.subTest(bad=bad):
                    out = json.loads(handlers['wet_paint_trace'](bad))
                    self.assertEqual(out['exit_code'], 2, out)
                    self.assertIn('rejected', out['output'])

    def test_malformed_ledger_line_is_invalid(self):
        self.log.append(valid_event())
        with open(self.path, 'ab') as f:
            f.write(b'{"event": "maze_hit", "prev": \n')
        self.assertEqual(self.state(), 'invalid')


class T2Oversized(Base):
    def test_oversized_event_field_is_refused(self):
        self.assert_refused(dict(valid_event(kind='maze_hit'), path='/archive/' + '1' * 20000))
        self.assert_refused(dict(valid_event(kind='robots_read'), sid='a' * 20000))

    def test_oversized_tool_argument_and_trace_file_are_refused(self):
        wp = load_runner()
        home = str(self.tmp / 'home')
        rc, out = wp.trace('/' + 'a' * 5000, home)
        self.assertEqual((rc, out.startswith('rejected')), (2, True), out)
        big = self.tmp / 'big.txt'
        big.write_bytes(b'a' * ((1 << 20) + 1))
        rc, out = wp.trace(str(big), home)
        self.assertEqual((rc, out.startswith('rejected')), (2, True), out)


class T3ControlCharacters(Base):
    def test_newline_and_control_characters_in_event_are_refused(self):
        for bad in ('/archive/1\n{"event":"forged"}', '/archive/1\x00', '/archive/1\u2028'):
            with self.subTest(bad=bad):
                self.assert_refused(dict(valid_event(kind='maze_hit'), path=bad))

    def test_control_characters_in_tool_arguments_are_refused(self):
        wp = load_runner()
        for bad in ('/tmp/a\nb', '/tmp/a\x00b', '/tmp/\x1b[2Jx'):
            with self.subTest(bad=bad), self.assertRaises(wp.BoundaryError):
                wp.check_args('trace', {'path': bad})


class T4ChainFieldInjection(Base):
    def test_caller_cannot_supply_chain_fields(self):
        self.log.append(valid_event())
        tip = json.loads(self.chain_bytes().splitlines()[-1])['hash']
        for field, value in (('prev', '0' * 64), ('hash', 'f' * 64), ('seq', 1), ('ts', '1999-01-01T00:00:00+0000')):
            with self.subTest(field=field):
                self.assert_refused(dict(valid_event(), **{field: value}))
        self.assertEqual(json.loads(self.chain_bytes().splitlines()[-1])['hash'], tip)

    def test_unknown_event_and_unknown_field_are_refused(self):
        self.assert_refused({'event': 'forged_admission', 'sid': SID})
        self.assert_refused(dict(valid_event(kind='robots_read'), note='injected'))
        self.assert_refused(dict(valid_event(kind='robots_read'), fp=dict(FP, prev='0' * 64)))

    def test_hook_refuses_extra_arguments(self):
        wp = load_runner()
        for extra in ({'prev': 'x'}, {'hash': 'f' * 64}, {'home': '/tmp'}, {'witness': '/tmp/t'}):
            with self.subTest(extra=extra), self.assertRaises(wp.BoundaryError):
                wp.check_args('trace', {'path': '/tmp/x', **extra})

    def test_refusal_is_logged_outside_the_chain_without_the_value(self):
        self.log.append(valid_event())
        with self.assertRaises(ValueError):
            self.log.append(dict(valid_event(), prev='0' * 64, sid='SECRETVALUE'))
        rejects = (self.lab / 'evidence.jsonl.rejects').read_bytes()
        self.assertNotIn(b'SECRETVALUE', rejects)
        self.assertEqual(json.loads(rejects)['reason'], 'chain_field:prev')
        self.assertEqual(os.stat(self.lab / 'evidence.jsonl.rejects').st_mode & 0o777, 0o600)
        self.assertEqual(self.state(), 'verified_local')


class T5PathTraversal(Base):
    def setUp(self):
        super().setUp()
        self.wp = load_runner()
        self.home = str(self.tmp / 'home')
        self.text = self.tmp / 'ok.txt'
        self.text.write_text('plain text\n')

    def refused(self, rc_out):
        rc, out = rc_out
        self.assertEqual(rc, 2, out)
        self.assertTrue(out.startswith('rejected'), out)

    def test_dotdot_symlink_and_device_paths_are_refused(self):
        self.refused(self.wp.trace(str(self.tmp / 'x' / '..' / 'ok.txt'), self.home))
        link = self.tmp / 'link.txt'
        link.symlink_to(self.text)
        self.refused(self.wp.trace(str(link), self.home))
        self.refused(self.wp.trace('/dev/zero', self.home))
        fifo = self.tmp / 'fifo'
        os.mkfifo(fifo)
        self.refused(self.wp.trace(str(fifo), self.home))

    def test_loose_or_traversing_lab_is_refused(self):
        loose = self.tmp / 'loose'
        loose.mkdir(mode=0o755)
        loose.chmod(0o755)
        self.refused(self.wp.verify(self.home, str(loose)))
        self.refused(self.wp.verify(self.home, str(self.lab) + '/../lab'))
        self.refused(self.wp.trace(str(self.text), self.home, str(loose)))

    def test_hostile_home_is_refused(self):
        shared = self.tmp / 'shared'
        shared.mkdir()
        shared.chmod(0o777)
        self.refused(self.wp.verify(str(shared)))
        target = self.tmp / 'target'
        target.mkdir(mode=0o700)
        (self.tmp / 'homelink').symlink_to(target)
        self.refused(self.wp.verify(str(self.tmp / 'homelink')))

    def test_engine_copy_does_not_follow_a_planted_symlink(self):
        home = self.tmp / 'h2'
        (home / 'engine').mkdir(parents=True, mode=0o700)
        victim = self.tmp / 'victim.txt'
        victim.write_text('untouched')
        (home / 'engine' / 'ledger.py').symlink_to(victim)
        with self.assertRaises(OSError):
            self.wp.prepare(str(home))
        self.assertEqual(victim.read_text(), 'untouched')


def _writer(path, n, seed):
    log = ChainLog(path)
    rng = random.Random(seed)
    for _ in range(n):
        log.append(valid_event(rng))


class T6ConcurrentWriters(Base):
    def test_parallel_processes_keep_one_valid_chain(self):
        code = ('import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]];'
                'import test_boundary as T; T._writer(sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))')
        procs = [subprocess.Popen([sys.executable, '-c', code, str(ROOT), str(ROOT / 'eval'), str(self.path), '150', str(i)])
                 for i in range(4)]
        self.assertEqual([p.wait(timeout=300) for p in procs], [0] * 4)
        state = self.log.inspect()
        self.assertEqual((state['state'], state['rows']), ('verified_local', 600))
        seqs = [json.loads(line).get('seq') for line in self.chain_bytes().splitlines()]
        self.assertEqual(seqs, list(range(1, 601)))


class T7Replay(Base):
    def setUp(self):
        super().setUp()
        for i in range(3):
            self.log.append(valid_event(random.Random(i)))
        self.lines = self.chain_bytes().splitlines(keepends=True)

    def rewrite(self, lines, n=None, tip=None):
        self.path.write_bytes(b''.join(lines))
        last = json.loads(lines[-1])
        Path(self.log.head_path).write_bytes(ledger.wire({'n': n or len(lines), 'hash': tip or last['hash']}))

    def test_reappended_row_is_invalid(self):
        self.rewrite(self.lines + [self.lines[1]])
        self.assertEqual(self.state(), 'invalid')

    def test_duplicate_key_shadow_is_invalid(self):
        # json.loads keeps the last duplicate; without a canonical-bytes check this row would verify.
        row = self.lines[1]
        shadow = row.replace(b'{', b'{"sid": "' + b'f' * 24 + b'", ', 1) if b'"sid"' in row else \
            row.replace(b'{', b'{"count": 999999, ', 1)
        self.rewrite([self.lines[0], shadow, self.lines[2]])
        self.assertEqual(self.state(), 'invalid')

    def test_non_canonical_reencoding_is_invalid(self):
        row = json.loads(self.lines[2])
        self.rewrite(self.lines[:2] + [json.dumps(row, sort_keys=True, indent=None, separators=(',', ':')).encode() + b'\n'])
        self.assertEqual(self.state(), 'invalid')

    def test_rollback_is_caught_only_by_an_independent_witness(self):
        old_rows, old_head = self.chain_bytes(), Path(self.log.head_path).read_bytes()
        self.log.append(valid_event(random.Random(9)))
        witness = bytes.fromhex(self.log.inspect()['tip'])
        self.path.write_bytes(old_rows)
        Path(self.log.head_path).write_bytes(old_head)
        self.assertEqual(self.state(), 'verified_local')  # documented limit of the local check
        self.assertEqual(self.log.inspect(witness=witness)['state'], 'invalid')


class T8Permissions(Base):
    def test_loose_ledger_dir_and_key_refuse_to_start(self):
        self.log.append(valid_event())
        before = self.chain_bytes()
        self.path.chmod(0o644)
        with self.assertRaises((PermissionError, ValueError)) as refused:
            ChainLog(self.path).append(valid_event())
        self.assertNotIsInstance(refused.exception, ledger.SchemaError)
        self.assertEqual(self.chain_bytes(), before)
        self.assertEqual(self.cli_verify()[1]['state'], 'io_failure')
        self.path.chmod(0o600)
        self.lab.chmod(0o755)
        with self.assertRaises(PermissionError):
            ChainLog(self.path).append(valid_event())
        self.lab.chmod(0o700)
        key = self.lab / 'paint.key'
        ledger.create_key(key)
        key.chmod(0o640)
        from beartrap import Server
        with self.assertRaises(PermissionError):
            Server(0, self.lab)

    def test_new_files_are_owner_only(self):
        self.log.append(valid_event())
        with self.assertRaises(ValueError):
            self.log.append({'event': 'nope'})
        for p in self.lab.iterdir():
            self.assertEqual(p.stat().st_mode & 0o777, 0o600, p.name)
        self.assertEqual(self.lab.stat().st_mode & 0o777, 0o700)


class T9NoKeyPathInHook(Base):
    def test_hook_never_opens_or_forwards_a_key_path(self):
        hermes = load_hermes()
        handlers = {}
        hermes.register(type('Ctx', (), {'register_tool': lambda s, name, handler, **k: handlers.__setitem__(name, handler)})())
        home = str(self.tmp / 'home')
        opened, launched = [], []
        real_open, real_os_open, real_run = open, os.open, subprocess.run

        def spy_open(file, *a, **k):
            opened.append(os.fspath(file) if isinstance(file, (str, bytes, os.PathLike)) else file)
            return real_open(file, *a, **k)

        def spy_os_open(path, *a, **k):
            opened.append(os.fspath(path))
            return real_os_open(path, *a, **k)

        def spy_run(argv, *a, **k):
            launched.append((list(argv), dict(k.get('env') or {})))
            return real_run(argv, *a, **k)
        text = self.tmp / 'suspect.txt'
        text.write_text('nothing marked here\n')
        with mock.patch.object(hermes, '_home', return_value=home), \
                mock.patch('builtins.open', spy_open), mock.patch('os.open', spy_os_open), \
                mock.patch('subprocess.run', spy_run), mock.patch.dict(os.environ, {'RP_LAB': '/tmp/x/paint.key'}):
            handlers['wet_paint_demo']({})
            handlers['wet_paint_verify']({})
            handlers['wet_paint_trace']({'path': str(text)})
        self.assertFalse([p for p in opened if str(p).endswith('.key')], opened)
        self.assertEqual(len(launched), 3)
        for argv, env in launched:
            blob = json.dumps([argv, sorted(env.items())])
            self.assertNotIn('.key', blob)
            self.assertFalse({'checkpoint', 'init-checkpoint-key', '--resume', '--witness', 'pack',
                              'witness', 'witness-status', 'witness-verify'} & set(argv))


class Fuzz(Base):
    def mutate(self, rng, event):
        if rng.random() < .35:
            return event  # well-formed traffic, interleaved with the hostile cases
        e = dict(event)
        op = rng.randrange(12)
        k = rng.choice(sorted(e))
        if op == 0:
            e[rng.choice(['prev', 'hash', 'seq', 'ts'])] = rng.choice(['0' * 64, 1, 'x', None])
        elif op == 1:
            e[k] = 'x' * rng.choice([1025, 5000, 20000])
        elif op == 2:
            e[k] = str(e[k]) + rng.choice('\n\r\x00\x1b\x7f\u2028')
        elif op == 3:
            e[k] = rng.choice([1.5, float('nan'), [1], {'a': 1}, True, None, -1, 2 ** 70, b'x'])
        elif op == 4:
            e.pop(k)
        elif op == 5:
            e[''.join(rng.choice('abcXYZ_-.$ ') for _ in range(rng.randrange(1, 40)))] = 1
        elif op == 6:
            e[rng.randrange(5)] = 'int key'
        elif op == 7:
            e['event'] = rng.choice(['', 'MAZE_HIT', 'maze_hit\n', 'admin', None, 3])
        elif op == 8:
            deep = 'x'
            for _ in range(rng.randrange(2, 8)):
                deep = {'a': deep}
            e[k] = deep
        elif op == 9:
            return rng.choice([None, [], 'string', 42, [e], {'event': None}])
        elif op == 10:
            e['fp'] = dict(FP, ip=rng.choice(['127.0.0.01', '1.2.3', '::ffff:1.2.3.4', 'localhost', '0' * 50]))
        else:
            return e  # untouched copy, should be accepted
        return e

    def test_fuzzed_appends_leave_a_verifiable_chain(self):
        rng = random.Random(844)
        accepted = refused = 0
        for _ in range(CASES):
            event = self.mutate(rng, valid_event(rng))
            try:
                self.log.append(event)
                accepted += 1
            except ledger.SchemaError:
                refused += 1
        rc, state = self.cli_verify()
        self.assertEqual((rc, state['state'], state['rows']), (0, 'verified_local', accepted))
        rejects_path = self.lab / 'evidence.jsonl.rejects'
        rejects = rejects_path.read_bytes().splitlines()
        # Every refusal is logged until the 1 MiB cap; then refusals continue but are not logged.
        size = rejects_path.stat().st_size
        self.assertLessEqual(size, ledger.MAX_REJECTS)
        self.assertTrue(len(rejects) == refused or (len(rejects) < refused and size > ledger.MAX_REJECTS - 512),
                        (len(rejects), refused, size))
        self.assertTrue(all(set(json.loads(r)) == {'ts', 'reason', 'bytes', 'sha256'} for r in rejects))
        self.assertGreater(accepted, CASES // 20)
        self.assertGreater(refused, CASES // 2)
        print(f'\nA844 fuzz: {CASES} cases, {accepted} appended, {refused} refused, {len(rejects)} refusals logged '
              f"({size} bytes); evidence.py verify -> {state['state']} ({state['rows']} rows)", file=sys.stderr)

    def test_fuzzed_tool_arguments_never_escape_the_allow_list(self):
        wp = load_runner()
        rng = random.Random(4844)
        pool = ['path', 'lab', 'home', 'prev', 'hash', 'seq', 'witness', 'resume', '', 'PATH', 'path ']
        values = ['/tmp/a', '~/x', '../x', '/a/../b', 'rel/x', '', '/tmp/\n', '/\x00', 'x' * 2000, 3, None,
                  ['a'], {'a': 1}, True, '/tmp/\u2028', '/tmp/ok']
        accepted = 0
        for _ in range(CASES):
            tool = rng.choice(['demo', 'trace', 'verify', 'pack', 'checkpoint', 'witness'])
            args = rng.choice([None, 'str', [], 5]) if rng.random() < .05 else \
                {rng.choice(pool): rng.choice(values) for _ in range(rng.randrange(4))}
            try:
                clean = wp.check_args(tool, args)
            except wp.BoundaryError:
                continue
            accepted += 1
            self.assertIn(tool, ('demo', 'trace', 'verify'))
            allowed = set(wp.TOOLS[tool]['required']) | set(wp.TOOLS[tool]['optional'])
            self.assertLessEqual(set(clean), allowed)
            for v in clean.values():
                self.assertTrue(os.path.isabs(v) and '..' not in v.split('/') and not wp.CONTROL.search(v), v)
        self.assertGreater(accepted, 0)


if __name__ == '__main__':
    unittest.main()
