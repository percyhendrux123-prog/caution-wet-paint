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
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(HERE), "engine")
ENGINE_FILES = ("paint.py", "evidence.py", "beartrap.py", "run_demo.py", "ledger.py", "semantic.py")
TIMEOUT = 180


def default_home():
    return os.environ.get("WET_PAINT_HOME") or os.path.join(os.path.expanduser("~"), ".axiom-wet-paint")


def prepare(home):
    """Copy the engine into <home>/engine (refreshed every run) and return that folder."""
    work = os.path.join(os.path.abspath(home), "engine")
    os.makedirs(work, exist_ok=True)
    for name in ENGINE_FILES:
        shutil.copyfile(os.path.join(ENGINE, name), os.path.join(work, name))
    return work


def _run(argv, cwd, env=None):
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {TIMEOUT}s"
    out = (p.stdout or "") + (("\n" + p.stderr) if p.returncode and p.stderr else "")
    return p.returncode, out.strip()


def _env(lab):
    env = dict(os.environ)
    env.pop('RP_LAB', None)
    if lab:
        env['RP_LAB'] = os.path.abspath(lab)
    return env


def demo(home=None):
    work = prepare(home or default_home())
    return _run([sys.executable, "run_demo.py"], work, _env(None))


def verify(home=None, lab=None):
    work = prepare(home or default_home())
    return _run([sys.executable, "evidence.py", "verify"], work, _env(lab))


def trace(path, home=None, lab=None):
    work = prepare(home or default_home())

    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        return 2, f"No such file: {path}"
    return _run([sys.executable, "evidence.py", "trace", path], work, _env(lab))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wetpaint", description="Caution: Wet Paint, local runner")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("demo", "verify", "trace"):
        sp = sub.add_parser(name)
        if name == "trace":
            sp.add_argument("file")
        sp.add_argument("--home", default=None)
        if name != "demo":
            sp.add_argument("--lab", default=None)
    a = ap.parse_args(argv)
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
