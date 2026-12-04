"""Checks for the Claude Code plugin (kept outside the plugin folder so they don't ship).

Run from the repository root:  python3 -m unittest discover -s claude-plugin/tests
"""
import filecmp
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(ROOT, "claude-plugin", "wet-paint")
GUIDE = os.path.join(ROOT, "claude-plugin", "wet-paint-directory")
HERMES = os.path.join(ROOT, "hermes-plugin")
RUNNER = os.path.join(PLUGIN, "scripts", "wetpaint.py")
ENGINE_FILES = ("paint.py", "evidence.py", "beartrap.py", "run_demo.py", "ledger.py", "semantic.py", "claims.py")


def tree(path):
    out = []
    for d, dirs, files in os.walk(path):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        out += [os.path.relpath(os.path.join(d, f), path) for f in files]
    return sorted(out)


def run(*args):
    return subprocess.run([sys.executable, RUNNER, *args], capture_output=True, text=True, timeout=240)


class Layout(unittest.TestCase):
    def test_engine_copies_match_repository_root(self):
        for base in (os.path.join(PLUGIN, "engine"), os.path.join(HERMES, "engine")):
            for name in ENGINE_FILES:
                with self.subTest(base=base, name=name):
                    self.assertTrue(filecmp.cmp(os.path.join(ROOT, name), os.path.join(base, name), shallow=False),
                                    f"{name} drifted from the repository root; recopy it")

    def test_runner_is_the_same_in_both_plugins(self):
        self.assertTrue(filecmp.cmp(RUNNER, os.path.join(HERMES, "scripts", "wetpaint.py"), shallow=False))

    def test_manifest_and_marketplace(self):
        m = json.loads(Path(PLUGIN, ".claude-plugin", "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(m["name"], "axiom-wet-paint")
        self.assertEqual(m["displayName"], "Deploy Axiom Caution: Wet Paint")
        self.assertEqual(m["version"], "0.1.0")
        self.assertEqual(m["license"], "MIT")
        icon = os.path.join(PLUGIN, m["icon"])
        with open(icon, "rb") as f:
            head = f.read(24)
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", head[16:24]), (1024, 1024))
        mk = json.loads(Path(ROOT, ".claude-plugin", "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(mk["plugins"][0]["name"], m["name"])
        self.assertEqual(os.path.normpath(os.path.join(ROOT, mk["plugins"][0]["source"])), PLUGIN)
        for f in ("README.md", "LICENSE", "PRIVACY.md"):
            self.assertTrue(os.path.isfile(os.path.join(PLUGIN, f)), f)

    def test_commands_call_the_bundled_runner(self):
        for name in ("demo", "trace", "verify"):
            text = Path(PLUGIN, "commands", name + ".md").read_text(encoding="utf-8")
            with self.subTest(name=name):
                self.assertIn('"${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" ' + name, text)
                self.assertIn('--home "${CLAUDE_PLUGIN_DATA}"', text)
                self.assertRegex(text, r"(?m)^description: .+")

    def test_runner_makes_no_outside_network_calls(self):
        src = Path(RUNNER).read_text(encoding="utf-8")
        for word in ("urllib", "socket", "http.client", "requests"):
            self.assertNotIn(word, src)


class FrontmatterQuoting(unittest.TestCase):
    def test_descriptions_with_colons_are_quoted(self):
        for base in (PLUGIN, GUIDE):
            for path in tree(base):
                if not path.endswith(".md") or not (path.startswith("commands") or path.startswith("skills")):
                    continue
                text = Path(base, path).read_text(encoding="utf-8")
                head = text.split("---", 2)[1]
                for line in head.splitlines():
                    key, _, value = line.partition(": ")
                    with self.subTest(base=os.path.basename(base), path=path, key=key):
                        if key in ("description", "argument-hint") and ": " in value:
                            self.assertRegex(value, r'^".*"$', "quote frontmatter values that contain a colon")


class GuideEdition(unittest.TestCase):
    """The directory edition ships only what an unverified organization may list."""
    ALLOWED = (".md", ".json", ".png", "LICENSE")

    def test_only_markdown_json_images_and_license(self):
        files = tree(GUIDE)
        self.assertIn(os.path.join(".claude-plugin", "plugin.json"), files)
        self.assertIn(os.path.join("skills", "caution-wet-paint", "SKILL.md"), files)
        for f in ("README.md", "LICENSE", "PRIVACY.md", os.path.join(".claude-plugin", "icon.png")):
            self.assertIn(f, files)
        for f in files:
            with self.subTest(f=f):
                self.assertTrue(f.endswith(self.ALLOWED), f)
                with open(os.path.join(GUIDE, f), "rb") as fh:
                    self.assertFalse(fh.read(2) == b"#!", f)

    def test_no_pre_approved_tools_hooks_or_servers(self):
        for f in tree(GUIDE):
            if f.endswith(".md"):
                text = Path(GUIDE, f).read_text(encoding="utf-8")
                with self.subTest(f=f):
                    self.assertNotRegex(text, r"(?m)^allowed-?[tT]ools")
                    self.assertNotIn("CLAUDE_PLUGIN_ROOT", text)
                    self.assertNotIn("curl ", text)
                    self.assertNotIn("| sh", text)
        m = json.loads(Path(GUIDE, ".claude-plugin", "plugin.json").read_text(encoding="utf-8"))
        for k in ("hooks", "mcpServers", "lspServers", "commands", "agents"):
            self.assertNotIn(k, m)
        self.assertEqual(m["name"], "axiom-wet-paint-guide")
        mk = json.loads(Path(ROOT, ".claude-plugin", "marketplace.json").read_text(encoding="utf-8"))
        guide = [p for p in mk["plugins"] if p["name"] == m["name"]]
        self.assertEqual(len(guide), 1)
        self.assertEqual(os.path.normpath(os.path.join(ROOT, guide[0]["source"])), GUIDE)

    def test_icon_matches_full_edition(self):
        import filecmp
        self.assertTrue(filecmp.cmp(os.path.join(PLUGIN, ".claude-plugin", "icon.png"),
                                    os.path.join(GUIDE, ".claude-plugin", "icon.png"), shallow=False))


class EndToEnd(unittest.TestCase):
    def setUp(self):
        base = os.environ.get("TMPDIR") or tempfile.gettempdir()
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="wp-test-", dir=base))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.home, ignore_errors=True)

    def test_no_lab_is_a_clear_error(self):
        p = run("verify", "--home", self.home)
        self.assertEqual(p.returncode, 3)
        self.assertEqual(json.loads(p.stdout)['state'], 'incomplete')
        p = run("trace", os.path.join(self.home, "missing.txt"), "--home", self.home)
        self.assertEqual(p.returncode, 2)

    def test_demo_trace_verify_and_plugin_folder_untouched(self):
        before = tree(PLUGIN)
        p = run("demo", "--home", self.home)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("chain: verified_local", p.stdout)
        self.assertIn("polite bot or person entered maze: False", p.stdout)
        self.assertIn("edited fixture rejected: True", p.stdout)
        lab = p.stdout.split('lab folder: ', 1)[1].strip()
        v = run("verify", "--home", self.home)
        self.assertEqual(v.returncode, 0)
        self.assertEqual(json.loads(v.stdout)['state'], 'verified_local')
        t = run("trace", os.path.join(lab, "suspect.txt"), "--home", self.home)
        self.assertEqual(t.returncode, 0)
        self.assertIn('MATCH', [r['verdict'] for r in json.loads(t.stdout)['results']])
        u = run("trace", os.path.join(lab, "unrelated.txt"), "--lab", lab, "--home", self.home)
        self.assertNotIn('MATCH', [r['verdict'] for r in json.loads(u.stdout)['results']])
        # an edited log row is caught
        with open(os.path.join(lab, "evidence.jsonl"), 'r+') as log:
            rows = log.read().splitlines()
            rows[2] = re.sub(r'"path": "[^"]*"', '"path": "/edited"', rows[2], count=1)
            log.seek(0)
            log.write("\n".join(rows) + "\n")
            log.truncate()
        invalid = run("verify", "--lab", lab, "--home", self.home)
        self.assertEqual(invalid.returncode, 4)
        self.assertEqual(json.loads(invalid.stdout)['state'], 'invalid')
        self.assertEqual(tree(PLUGIN), before, "the runner wrote into the plugin folder")


if __name__ == "__main__":
    unittest.main()
