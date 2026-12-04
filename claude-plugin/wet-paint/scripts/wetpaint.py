"""Caution: Wet Paint, plugin runner (stdlib only).

Runs the bundled engine (paint.py, evidence.py, beartrap.py, run_demo.py; byte copies of the
repository root) inside a work folder, so nothing is written into the installed plugin.

usage:
  python3 wetpaint.py demo   [--home DIR]
  python3 wetpaint.py verify [--home DIR] [--lab DIR]
  python3 wetpaint.py trace  FILE [--home DIR] [--lab DIR]

--home  work folder (default: $WET_PAINT_HOME, else ~/.axiom-wet-paint)
--lab   a lab folder holding paint.key and evidence.jsonl (default: the demo's lab in --home)

Everything runs on this machine. The demo serves fake pages on an owned loopback port to scripted
local visitors for a few seconds, then stops. Nothing is sent anywhere.

Boundary: every caller value (tool arguments, argv) is checked against a fixed allow-list and
refused, never repaired. Refusals go to <home>/boundary-rejects.jsonl, outside the hash chain.
The runner never opens, names or forwards a key file; only the engine resolves keys inside a lab.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(HERE), "engine")
ENGINE_FILES = ("paint.py", "evidence.py", "beartrap.py", "run_demo.py", "ledger.py", "semantic.py", "claims.py")
TIMEOUT = 180
MAX_PATH = 1024
MAX_TRACE = 1 << 20  # same limit as evidence.py
MAX_REJECTS = 1 << 20
CONTROL = re.compile(r"[\x00-\x1f\x7f\u2028\u2029]")
# Exact argument sets per tool. Anything else (unknown keys, chain-looking keys) is refused.
TOOLS = {"demo": {"required": (), "optional": ()},
         "trace": {"required": ("path",), "optional": ("lab",)},
         "verify": {"required": (), "optional": ("lab",)}}
SCRUB_ENV = ("RP_", "BEARTRAP_", "WET_PAINT_")


class BoundaryError(ValueError):
    """A caller value was refused at the plugin boundary."""


def default_home():
    return os.environ.get("WET_PAINT_HOME") or os.path.join(os.path.expanduser("~"), ".axiom-wet-paint")


def _owner_dir(path, *, create, strict):
    """Refuse a symlinked, foreign or writable-by-others folder; strict also refuses any group/other bits."""
    if create and not os.path.lexists(path):
        os.makedirs(path, mode=0o700, exist_ok=True)
    info = os.lstat(path)
    loose = info.st_mode & (0o077 if strict else 0o022)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or loose:
        raise BoundaryError(f"{'private (0700)' if strict else 'owner-only writable'} folder required")


def log_rejection(home, tool, reason, value):
    """Append reason, length and digest (never the raw value) to a private file outside the chain."""
    raw = json.dumps(value, sort_keys=True, default=repr).encode("utf-8", "backslashreplace")
    line = json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tool": tool, "reason": reason,
                       "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, sort_keys=True) + "\n"
    try:
        _owner_dir(home, create=True, strict=False)
        fd = os.open(os.path.join(home, "boundary-rejects.jsonl"),
                     os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        try:
            info = os.fstat(fd)
            if stat.S_ISREG(info.st_mode) and not info.st_mode & 0o077 and info.st_size + len(line) <= MAX_REJECTS:
                os.write(fd, line.encode())
        finally:
            os.close(fd)
    except (OSError, BoundaryError):
        pass  # the refusal stands even if it cannot be logged


def _path_value(name, value):
    if type(value) is not str:
        raise BoundaryError(f"{name} must be a string")
    if not 0 < len(value) <= MAX_PATH:
        raise BoundaryError(f"{name} must be 1-{MAX_PATH} characters")
    if CONTROL.search(value):
        raise BoundaryError(f"{name} contains a control character")
    if ".." in value.replace("\\", "/").split("/"):
        raise BoundaryError(f"{name} contains a '..' component")
    return os.path.abspath(os.path.expanduser(value))


def check_args(tool, args):
    """Validate one tool call's arguments. Returns a new dict of absolute paths; raises BoundaryError."""
    if tool not in TOOLS:
        raise BoundaryError("unknown tool")
    if args is None:
        args = {}
    if type(args) is not dict:
        raise BoundaryError("arguments must be a JSON object")
    spec = TOOLS[tool]
    keys = set(args)
    if not all(type(k) is str for k in keys) or keys - set(spec["required"]) - set(spec["optional"]):
        raise BoundaryError("unknown argument")
    missing = [k for k in spec["required"] if k not in keys]
    if missing:
        raise BoundaryError(f"{missing[0]} is required")
    return {k: _path_value(k, v) for k, v in args.items()}


def check_lab(lab):
    if lab is not None:
        _owner_dir(lab, create=False, strict=True)
    return lab


def read_trace_input(path):
    """Read a regular, non-symlinked UTF-8 file of bounded size once; later swaps cannot reach the engine."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise BoundaryError(f"path refused: {type(exc).__name__}") from None
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise BoundaryError("path must be a regular file")
        data = f.read(MAX_TRACE + 1)
    if len(data) > MAX_TRACE:
        raise BoundaryError(f"file exceeds {MAX_TRACE} bytes")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise BoundaryError("file is not UTF-8 text") from None
    return data


def _write_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def prepare(home):
    """Copy the engine into <home>/engine (refreshed every run) and return that folder."""
    home = os.path.abspath(home)
    _owner_dir(home, create=True, strict=False)
    work = os.path.join(home, "engine")
    _owner_dir(work, create=True, strict=False)
    for name in ENGINE_FILES:
        with open(os.path.join(ENGINE, name), "rb") as src:
            _write_new(os.path.join(work, name), src.read())
    return work


def _run(argv, cwd, env=None):
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {TIMEOUT}s"
    out = (p.stdout or "") + (("\n" + p.stderr) if p.returncode and p.stderr else "")
    return p.returncode, out.strip()


def _env(lab):
    env = {k: v for k, v in os.environ.items() if not k.startswith(SCRUB_ENV)}
    if lab:
        env["RP_LAB"] = lab
    return env


def _refused(home, tool, exc, value):
    log_rejection(home, tool, str(exc), value)
    return 2, f"rejected: {exc}"


def demo(home=None, args=None):
    home = home or default_home()
    try:
        check_args("demo", args)
        work = prepare(home)
    except BoundaryError as exc:
        return _refused(home, "demo", exc, args)
    return _run([sys.executable, "run_demo.py"], work, _env(None))


def verify(home=None, lab=None):
    home = home or default_home()
    raw = {} if lab is None else {"lab": lab}
    try:
        lab = check_lab(check_args("verify", raw).get("lab"))
        work = prepare(home)
    except BoundaryError as exc:
        return _refused(home, "verify", exc, raw)
    return _run([sys.executable, "evidence.py", "verify"], work, _env(lab))


def trace(path, home=None, lab=None):
    home = home or default_home()
    raw = {"path": path} if lab is None else {"path": path, "lab": lab}
    if path is None:
        raw.pop("path")
    args = {"path": path}
    try:
        args = check_args("trace", raw)
        lab = check_lab(args.get("lab"))
        work = prepare(home)
        data = read_trace_input(args["path"])
    except FileNotFoundError:
        return 2, f"No such file: {args['path']}"
    except BoundaryError as exc:
        return _refused(home, "trace", exc, raw)
    inbox = tempfile.mkdtemp(prefix="trace-", dir=work)  # 0700, removed after the run
    try:
        copy = os.path.join(inbox, "input.txt")
        _write_new(copy, data)
        return _run([sys.executable, "evidence.py", "trace", copy], work, _env(lab))
    finally:
        shutil.rmtree(inbox, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wetpaint", description="Caution: Wet Paint, local runner",
                                 allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("demo", "verify", "trace"):
        sp = sub.add_parser(name, allow_abbrev=False)
        if name == "trace":
            sp.add_argument("file")
        sp.add_argument("--home", default=None)
        if name != "demo":
            sp.add_argument("--lab", default=None)
    a = ap.parse_args(argv)
    if a.home is not None:
        try:
            a.home = _path_value("home", a.home)
        except BoundaryError as exc:
            print(f"rejected: {exc}")
            return 2
    if a.cmd == "demo":
        rc, out = demo(a.home)
    elif a.cmd == "verify":
        rc, out = verify(a.home, a.lab)
    else:
        rc, out = trace(a.file, a.home, a.lab)
    print(out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
