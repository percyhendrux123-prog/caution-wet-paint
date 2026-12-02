"""Checks for the Hermes plugin with a fake host context (no Hermes install needed).

Run from the repository root:  python3 -m unittest discover -s hermes-plugin/tests
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    name = "wet_paint_plugin_under_test"
    spec = importlib.util.spec_from_file_location(name, os.path.join(PLUGIN, "__init__.py"),
                                                  submodule_search_locations=[PLUGIN])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeCtx:
    def __init__(self):
        self.tools = {}

    def register_tool(self, name, toolset, schema, handler, **kw):
        self.tools[name] = (toolset, schema, handler)


class HermesPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load()
        cls.ctx = FakeCtx()
        cls.mod.register(cls.ctx)

    def setUp(self):
        base = os.environ.get("TMPDIR") or tempfile.gettempdir()
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="wp-hermes-", dir=base))
        self.patch = mock.patch.object(self.mod, "_home", return_value=self.home)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def call(self, name, args=None):
        return json.loads(self.ctx.tools[name][2](args or {}))

    def test_registers_three_tools_matching_the_manifest(self):
        self.assertEqual(sorted(self.ctx.tools), ["wet_paint_demo", "wet_paint_trace", "wet_paint_verify"])
        manifest = open(os.path.join(PLUGIN, "plugin.yaml")).read()
        for name, (toolset, schema, _) in self.ctx.tools.items():
            self.assertEqual(toolset, "wet_paint")
            self.assertEqual(schema["name"], name)
            self.assertIn("  - " + name, manifest)

    def test_missing_inputs_fail_cleanly(self):
        self.assertFalse(self.call("wet_paint_verify")["ok"])
        self.assertEqual(self.call("wet_paint_trace")["exit_code"], 2)

    def test_demo_then_trace_and_verify(self):
        r = self.call("wet_paint_demo")
        self.assertTrue(r["ok"], r["output"])
        self.assertIn("chain: (True,", r["output"])
        self.assertTrue(self.call("wet_paint_verify")["output"].startswith("(True,"))
        suspect = os.path.join(self.home, "engine", "lab", "suspect.txt")
        t = self.call("wet_paint_trace", {"path": suspect})
        self.assertIn("'verdict': 'MATCH'", t["output"].splitlines()[0])


if __name__ == "__main__":
    unittest.main()
