import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / 'wet-paint'


class TestGrokWetPaint(unittest.TestCase):
    def test_synthetic_demo_verify_and_unsafe_trace_from_detached_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            root, data = home / 'detached plugin', home / 'plugin data'
            shutil.copytree(PLUGIN, root)
            data.mkdir(mode=0o700)
            manifest = json.loads((root / '.grok-plugin/plugin.json').read_text())
            self.assertEqual(json.loads((root / manifest['hooks']).read_text()), {'hooks': {}})
            self.assertTrue((root / manifest['commands'] / 'trace.md').is_file())
            skill = (root / manifest['skills'] / 'caution-wet-paint/SKILL.md').read_text()
            self.assertIn('trace --home "${GROK_PLUGIN_DATA}" -- <file>', skill)
            self.assertNotIn('$ARGUMENTS', skill)
            env = dict(PATH=os.defpath, HOME=str(home), GROK_PLUGIN_ROOT=str(root), GROK_PLUGIN_DATA=str(data))

            def run(action, *rest):
                return subprocess.run([sys.executable, '-B', root / 'scripts/wetpaint.py', action, '--home', data, *rest],
                                      env=env, cwd=home, capture_output=True, text=True, timeout=30)

            demo = run('demo')
            self.assertEqual(demo.returncode, 0, demo.stdout + demo.stderr)
            self.assertIn('chain: verified_local', demo.stdout)
            verify = run('verify')
            self.assertEqual(verify.returncode, 0, verify.stderr)
            self.assertEqual(json.loads(verify.stdout)['state'], 'verified_local')
            fixture = home / 'synthetic.txt'
            fixture.write_text('unrelated synthetic evidence')
            alias = home / 'not-an-approved-file'
            alias.symlink_to(fixture)
            refusal = run('trace', '--', alias)
            self.assertEqual(refusal.returncode, 2)
            self.assertNotIn('unrelated synthetic evidence', refusal.stdout + refusal.stderr)
