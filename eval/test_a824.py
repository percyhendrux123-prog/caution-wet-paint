import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paint import ChainLog


class Hardening(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.lab = Path(self.temp.name)
        self.path = self.lab / 'evidence.jsonl'
        self.log = ChainLog(str(self.path))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'evidence.py'), *args],
                              env=dict(os.environ, RP_LAB=str(self.lab)), capture_output=True, text=True)

    def test_typed_cli_states_without_mark_key(self):
        self.log.append({'event': 'fixture'})
        def state(expected, code):
            p = self.cli('verify')
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout)['state'], expected)
        state('verified_local', 0)
        head = self.path.with_suffix('.jsonl.head')
        head.unlink()
        state('no_anchor', 2)
        head.write_text('[]')
        head.chmod(0o600)
        state('invalid', 4)
        head.unlink()
        self.path.unlink()
        state('incomplete', 3)

    def test_private_exclusive_key_and_log(self):
        from paint import create_key, read_key
        keypath = self.lab / 'paint.key'
        key = create_key(keypath)
        with self.assertRaises(FileExistsError):
            create_key(keypath)
        self.assertEqual(read_key(keypath), key)
        self.log.append({'event': 'fixture'})
        for path in self.lab.iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        keypath.chmod(0o644)
        with self.assertRaises(OSError):
            read_key(keypath)

    def test_witness_and_checkpoint_have_different_scopes(self):
        from paint import create_key
        key = create_key(self.lab / 'checkpoint.key')
        self.log.append({'event': 'first'})
        self.log.append({'event': 'boundary'})
        cp, tip = self.log.checkpoint(key)
        self.assertEqual(len(tip), 32)
        self.log.append({'event': 'second'})
        self.assertEqual(self.log.inspect(witness=tip)['state'], 'verified_witnessed_prefix')
        fast = self.log.inspect(resume=(cp, key))
        self.assertEqual((fast['state'], fast['rows_scanned']), ('verified_tail', 1))
        self.path.write_bytes(self.path.read_bytes().replace(b'first', b'other', 1))
        self.assertEqual(self.log.inspect(witness=tip)['state'], 'invalid')
        self.assertEqual(self.log.inspect(resume=(cp, key))['state'], 'verified_tail')
        self.assertEqual(self.log.inspect(resume=(dict(cp, offset=0), key))['state'], 'invalid')

    def test_semantic_corrects_one_wrong_symbol_with_one_erasure(self):
        from paint import semantic_decode, semantic_facts
        key = bytes(range(32))
        facts = semantic_facts(key, 'fixture-session')
        self.assertEqual(len(facts), 8)
        self.assertEqual(facts, semantic_facts(key, 'fixture-session'))
        wrong = semantic_facts(bytes(reversed(key)), 'fixture-session')
        text = ' '.join(reversed([wrong[0], *facts[1:7]]))
        self.assertTrue(semantic_decode(text, [facts])['matched'])
        self.assertFalse(semantic_decode(' '.join(facts[:3]), [facts])['matched'])
        self.assertFalse(semantic_decode(text, [wrong])['matched'])

    def test_pack_separates_requester_origin_and_server_write(self):
        self.log.append({'event': 'maze_hit', 'sid': 'abc', 'status': 200, 'complete': False})
        self.log.append({'event': 'CANARY_KEY_USED', 'sid': 'other', 'served_to': 'abc', 'status': 401, 'complete': True})
        self.log.append({'event': 'CANARY_KEY_USED', 'sid': 'abc', 'served_to': None, 'status': 401, 'complete': True})
        p = self.cli('pack', 'abc')
        self.assertEqual(p.returncode, 0, p.stderr)
        text = Path(json.loads(p.stdout)['path']).read_text()
        for expected in ('verified_local', 'requester=other', 'origin=abc', 'origin=unknown', 'write=interrupted'):
            self.assertIn(expected, text)
        self.assertNotIn('IC3', text)
        self.assertNotIn('through a hidden', text)
        self.path.with_suffix('.jsonl.head').unlink()
        p = self.cli('pack', 'abc')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('UNVERIFIED', Path(json.loads(p.stdout)['path']).read_text())

    def test_ignore_untrusted_and_malformed_forwarding(self):
        from beartrap import client_ip, proxy_networks
        from email.message import Message
        h = Message()
        h['X-Forwarded-For'] = '203.0.113.5, 198.51.100.4, 127.0.0.2'
        nets = proxy_networks('127.0.0.0/8')
        self.assertEqual(client_ip('127.0.0.1', h, ()), '127.0.0.1')
        self.assertEqual(client_ip('127.0.0.1', h, nets), '198.51.100.4')
        h['X-Forwarded-For'] = 'garbage'
        self.assertEqual(client_ip('127.0.0.1', h, nets), '127.0.0.1')

    def test_canary_cache_is_capacity_bounded_and_expires(self):
        from beartrap import CanaryCache
        cache = CanaryCache(2, 5)
        for i in range(3):
            cache.put(str(i), str(i), now=i)
        self.assertEqual(cache.size(now=3), 2)
        self.assertIsNone(cache.get('0', now=3))
        self.assertEqual(cache.get('2', now=3), '2')
        self.assertEqual(cache.size(now=8), 0)
