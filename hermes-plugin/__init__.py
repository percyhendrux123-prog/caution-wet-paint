"""Caution: Wet Paint for Hermes: three tools that run the bundled engine locally.

The engine in engine/ is a byte copy of the repository root. Work files go to this plugin's
data folder, never into the plugin directory.
"""
import json
import logging
import os

from .scripts import wetpaint

log = logging.getLogger(__name__)
TOOLSET = "wet_paint"
LAB_PROP = {"type": "string", "description": "Optional lab folder holding paint.key and evidence.jsonl. Default: the demo's lab."}

DEMO = {
    "name": "wet_paint_demo",
    "description": ("Run the Caution: Wet Paint demo locally: scripted visitors on an owned loopback port (a crawler that "
                    "obeys robots.txt, a person, a scraper that ignores it), a lightly edited copy of the scraper's "
                    "pages, a trace and a log-chain check. Takes about 10 to 20 seconds. Nothing is sent anywhere."),
    "parameters": {"type": "object", "properties": {}},
}
TRACE = {
    "name": "wet_paint_trace",
    "description": ("Compare text against candidates with completed server writes in the local log. "
                    "A match is corroboration, not identity or proof of copying. Edits can erase the marks."),
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string", "description": "Path to the suspect text file."}, "lab": LAB_PROP},
        "required": ["path"]},
}
VERIFY = {
    "name": "wet_paint_verify",
    "description": ("Check the local hash chain against its local head. Only verified_local succeeds; "
                    "an attacker who changes both can evade the local check."),
    "parameters": {"type": "object", "properties": {"lab": LAB_PROP}},
}


def _home():
    try:
        from plugins.plugin_storage import plugin_data_dir
        return str(plugin_data_dir("wet-paint"))
    except Exception:
        try:
            from hermes_constants import get_hermes_home
            base = str(get_hermes_home())
        except Exception:
            base = os.path.join(os.path.expanduser("~"), ".hermes")
        return os.path.join(base, "plugin-data", "wet-paint")


def _result(rc, out):
    return json.dumps({"ok": rc == 0, "exit_code": rc, "output": out})


def _demo(args, **kwargs):
    try:
        return _result(*wetpaint.demo(_home()))
    except Exception as exc:
        return _result(1, f"wet_paint_demo failed: {type(exc).__name__}: {exc}")


def _trace(args, **kwargs):
    try:
        path = (args or {}).get("path")
        if not path:
            return _result(2, "path is required")
        return _result(*wetpaint.trace(path, _home(), (args or {}).get("lab")))
    except Exception as exc:
        return _result(1, f"wet_paint_trace failed: {type(exc).__name__}: {exc}")


def _verify(args, **kwargs):
    try:
        rc, out = wetpaint.verify(_home(), (args or {}).get("lab"))
        try:
            state = json.loads(out)['state']
            if state not in {'verified_local', 'no_anchor', 'incomplete', 'invalid', 'io_failure'}:
                raise ValueError('unknown verification state')
        except (ValueError, KeyError, TypeError):
            state = 'io_failure'
        if rc == 0 and state != 'verified_local':
            rc = 5
        return json.dumps({'ok': rc == 0, 'state': state, 'exit_code': rc, 'output': out})
    except Exception as exc:
        return json.dumps({'ok': False, 'state': 'io_failure', 'exit_code': 5, 'output': type(exc).__name__})


def register(ctx):
    for schema, handler in ((DEMO, _demo), (TRACE, _trace), (VERIFY, _verify)):
        ctx.register_tool(name=schema["name"], toolset=TOOLSET, schema=schema, handler=handler,
                          description=schema["description"])
