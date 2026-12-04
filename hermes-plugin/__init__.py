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
LAB_PROP = {"type": "string", "maxLength": wetpaint.MAX_PATH,
            "description": "Optional private (0700) lab folder holding evidence.jsonl. Default: the demo's lab."}

DEMO = {
    "name": "wet_paint_demo",
    "description": ("Run the Caution: Wet Paint demo with synthetic loopback traffic, a marked fixture, "
                    "a trace and a local log check. Nothing is sent beyond loopback."),
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
}
TRACE = {
    "name": "wet_paint_trace",
    "description": ("Compare word and semantic fact marks against logged candidates with completed server writes. "
                    "Include candidate counts and ambiguity. A match is corroboration, not receipt, identity or proof of copying."),
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string", "maxLength": wetpaint.MAX_PATH,
                 "description": "Path to the suspect UTF-8 text file (regular file, up to 1 MiB)."}, "lab": LAB_PROP},
        "required": ["path"], "additionalProperties": False},
}
VERIFY = {
    "name": "wet_paint_verify",
    "description": ("Check the local hash chain against its local head. Only verified_local succeeds; "
                    "an attacker who changes both can evade the local check."),
    "parameters": {"type": "object", "properties": {"lab": LAB_PROP}, "additionalProperties": False},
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


def _checked(tool, args):
    """Boundary: exact argument allow-list, types, sizes; refuse and log outside the chain."""
    try:
        return wetpaint.check_args(tool, args), None
    except wetpaint.BoundaryError as exc:
        log.warning("wet_paint_%s refused: %s", tool, exc)
        wetpaint.log_rejection(_home(), tool, str(exc), args)
        return None, f"rejected: {exc}"


def _demo(args, **kwargs):
    try:
        clean, refused = _checked("demo", args)
        if refused:
            return _result(2, refused)
        return _result(*wetpaint.demo(_home(), clean))
    except Exception as exc:
        return _result(1, f"wet_paint_demo failed: {type(exc).__name__}: {exc}")


def _trace(args, **kwargs):
    try:
        clean, refused = _checked("trace", args)
        if refused:
            return _result(2, refused)
        return _result(*wetpaint.trace(clean["path"], _home(), clean.get("lab")))
    except Exception as exc:
        return _result(1, f"wet_paint_trace failed: {type(exc).__name__}: {exc}")


def _verify(args, **kwargs):
    try:
        clean, refused = _checked("verify", args)
        if refused:
            return json.dumps({'ok': False, 'state': 'rejected', 'exit_code': 2, 'output': refused})
        rc, out = wetpaint.verify(_home(), clean.get("lab"))
        if out.startswith("rejected: "):
            return json.dumps({'ok': False, 'state': 'rejected', 'exit_code': rc, 'output': out})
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
