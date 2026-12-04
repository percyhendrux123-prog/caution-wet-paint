"""Run selected Red Paint evals (default: E1-E7) against a loopback fixture.

Starts and stops its own server, uses a fresh eval/lab, and writes a dated
results file. AI rows are skipped unless --ai-agent CMD is supplied.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import time
import traceback

TEST_IDS = tuple(f"E{i}" for i in range(1, 9)) + ('E10', 'E11', 'E12', 'E13')


def git_commit(root):
    """Exact commit under test, with 'dirty' when tracked files differ from it (A837: every receipt is bound to a commit)."""
    try:
        head = subprocess.run(['git', 'rev-parse', 'HEAD', '--show-toplevel'], cwd=root, capture_output=True, text=True, timeout=10)
        dirty = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=root,
                               capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {'hash': None, 'dirty': None}
    lines = head.stdout.split()
    # Only this tree's own repository counts; an export nested in another checkout must not borrow its HEAD.
    if head.returncode or len(lines) != 2 or os.path.realpath(lines[1]) != os.path.realpath(root):
        return {'hash': None, 'dirty': None}
    return {'hash': lines[0], 'dirty': bool(dirty.stdout.strip())}


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", metavar="E1..E8/E10..E13", help="tests to run (default: all)")
    parser.add_argument("--reduced-e4", action="store_true", help="run a smaller E4 smoke sample")
    parser.add_argument("--ai-agent", nargs='?', const='', metavar="CMD", help="opt in to a text-only command; omit CMD at end to use local Claude Code")
    parser.add_argument("--ai-rows", metavar="ROWS", help="comma list of E3 AI rows to run with --ai-agent: "
                        "summary, paraphrase, sanitize, unwatermark (default: all)")
    args = parser.parse_args(argv)
    for test in args.tests:
        if test not in TEST_IDS:
            parser.error(f"unknown test: {test}")
    args.tests = args.tests or TEST_IDS
    if args.reduced_e4 and "E4" not in args.tests:
        parser.error("--reduced-e4 requires E4")
    if args.ai_agent is not None:
        if not {"E2", "E3", "E12", "E13"}.intersection(args.tests):
            parser.error("--ai-agent requires E2, E3, E12 or E13")
        try:
            cmd = shlex.split(args.ai_agent) if args.ai_agent else ['claude', '-p', '--tools', '', '--strict-mcp-config', '--no-session-persistence']
        except ValueError as e:
            parser.error(f"invalid --ai-agent command: {e}")
        executable = shutil.which(cmd[0]) if cmd else None
        if not executable:
            parser.error("--ai-agent needs an executable command")
        args.ai_agent = [os.path.abspath(executable), *cmd[1:]]
    if args.ai_rows is not None:
        if args.ai_agent is None or "E3" not in args.tests:
            parser.error("--ai-rows requires --ai-agent and E3")
        args.ai_rows = [r.strip() for r in args.ai_rows.split(",") if r.strip()]
        unknown = set(args.ai_rows) - {"summary", "paraphrase", "sanitize", "unwatermark"}
        if unknown or not args.ai_rows:
            parser.error(f"unknown --ai-rows: {', '.join(sorted(unknown)) or '(empty)'}")
    return args


def main(argv=None):
    args = parse_args(argv)
    import common as C
    if C.server_up():
        sys.exit(f"port {C.PORT} already in use; refusing to run")
    C.fresh_lab()  # evidence.py reads the fake key when imported
    import e1_collateral, e2_attackers, e3_tracing, e4_false_accusations, e5_evasion, e6_integrity, e7_load
    import e8_witness, e10_semantic, e11_semantic_false_matches, e12_fragments_mixes, e13_adversaries

    tests = [e1_collateral, e2_attackers, e3_tracing, e4_false_accusations,
             e5_evasion, e6_integrity, e7_load, e8_witness, e10_semantic, e11_semantic_false_matches,
             e12_fragments_mixes, e13_adversaries]
    if not args.ai_agent and {"E2", "E3", "E12", "E13"}.intersection(args.tests):
        print("AI observations skipped (no --ai-agent command supplied).", flush=True)
    kwargs = {"E2": {"ai_cmd": args.ai_agent}, "E3": {"ai_cmd": args.ai_agent, "ai_rows_wanted": args.ai_rows},
              "E4": {"reduced": args.reduced_e4}, "E11": {"reduced": args.reduced_e4},
              "E12": {"reduced": args.reduced_e4, "ai_cmd": args.ai_agent}, "E13": {"ai_cmd": args.ai_agent}}
    t0 = time.monotonic()
    ran_at = datetime.now(timezone.utc).isoformat()
    results, srv, cur_drip = [], None, None
    try:
        for tid, mod in zip(TEST_IDS, tests):
            if tid not in args.tests:
                continue
            drip = 0.5 if tid == "E7" else 0.02
            if tid not in {'E8', 'E10', 'E11', 'E12', 'E13'} and drip != cur_drip:
                if srv is not None:
                    C.stop_server(srv)
                    srv = None
                srv, cur_drip = C.start_server(drip), drip
            print(f"== {tid} (drip {drip}) ...", flush=True)
            t1 = time.monotonic()
            try:
                res = mod.run(**kwargs.get(tid, {}))
            except Exception:
                res = C.result(tid, tid, "-", "test crashed", False, traceback.format_exc()[-800:])
            res["secs"] = round(time.monotonic() - t1, 1)
            results.append(res)
            print(f"   {tid}: {'PASS' if res['pass'] else 'FAIL'} - {res['measured']}", flush=True)
            if res["measured"] == "test crashed":
                print(res["evidence"], file=sys.stderr, flush=True)
    finally:
        if srv is not None:
            C.stop_server(srv)
    free = not C.server_up()
    ok, nrows = C.chain_ok() if os.path.exists(C.LOGP) else (set(args.tests) <= {'E1', 'E8', 'E10', 'E11', 'E12', 'E13'}, 0)
    code_hash = {f: hashlib.sha256(Path(C.ROOT, f).read_bytes()).hexdigest()[:12]
                 for f in ("paint.py", "beartrap.py", "evidence.py", "semantic.py", "claims.py")}
    out = {"ran_at": ran_at, "total_secs": round(time.monotonic() - t0, 1), "port": C.PORT, "commit": git_commit(C.ROOT),
           "python": sys.version.split()[0], "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
           "port_free_after": free, "live_log_rows": nrows, "live_log_chain_intact_at_end": ok,
           "ai_calls": C.ai_calls(), "code_sha256_prefix": code_hash, "results": results}
    path = os.path.relpath(C.write_result(out), C.ROOT)
    print(f"\nPort {C.PORT} free: {free}; chain intact: {ok} ({nrows} rows); AI calls: {C.ai_calls()}; results -> {path}")
    return 0 if free and ok and all(res["pass"] for res in results) else 1


if __name__ == "__main__":
    sys.exit(main())
