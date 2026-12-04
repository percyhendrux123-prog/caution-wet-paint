"""Run selected Red Paint evals (default: E1-E7) against a loopback fixture.

Starts and stops its own server, uses a fresh eval/lab, and writes a dated
results file. AI rows are skipped unless --ai-agent CMD is supplied.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import sys
import time
import traceback

TEST_IDS = tuple(f"E{i}" for i in range(1, 9)) + ('E10',)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", metavar="E1..E8/E10", help="tests to run (default: all)")
    parser.add_argument("--reduced-e4", action="store_true", help="run a smaller E4 smoke sample")
    parser.add_argument("--ai-agent", nargs='?', const='', metavar="CMD", help="opt in to a text-only command; omit CMD at end to use local Claude Code")
    args = parser.parse_args(argv)
    for test in args.tests:
        if test not in TEST_IDS:
            parser.error(f"unknown test: {test}")
    args.tests = args.tests or TEST_IDS
    if args.reduced_e4 and "E4" not in args.tests:
        parser.error("--reduced-e4 requires E4")
    if args.ai_agent is not None:
        if not {"E2", "E3"}.intersection(args.tests):
            parser.error("--ai-agent requires E2 or E3")
        try:
            cmd = shlex.split(args.ai_agent) if args.ai_agent else ['claude', '-p', '--tools', '', '--strict-mcp-config', '--no-session-persistence']
        except ValueError as e:
            parser.error(f"invalid --ai-agent command: {e}")
        executable = shutil.which(cmd[0]) if cmd else None
        if not executable:
            parser.error("--ai-agent needs an executable command")
        args.ai_agent = [os.path.abspath(executable), *cmd[1:]]
    return args


def main(argv=None):
    args = parse_args(argv)
    import common as C
    if C.server_up():
        sys.exit(f"port {C.PORT} already in use; refusing to run")
    C.fresh_lab()  # evidence.py reads the fake key when imported
    import e1_collateral, e2_attackers, e3_tracing, e4_false_accusations, e5_evasion, e6_integrity, e7_load
    import e8_witness, e10_semantic

    tests = [e1_collateral, e2_attackers, e3_tracing, e4_false_accusations,
             e5_evasion, e6_integrity, e7_load, e8_witness, e10_semantic]
    if not args.ai_agent and {"E2", "E3"}.intersection(args.tests):
        print("AI observations skipped (no --ai-agent command supplied).", flush=True)
    kwargs = {"E2": {"ai_cmd": args.ai_agent}, "E3": {"ai_cmd": args.ai_agent},
              "E4": {"reduced": args.reduced_e4}}
    t0 = time.monotonic()
    ran_at = datetime.now(timezone.utc).isoformat()
    results, srv, cur_drip = [], None, None
    try:
        for tid, mod in zip(TEST_IDS, tests):
            if tid not in args.tests:
                continue
            drip = 0.5 if tid == "E7" else 0.02
            if tid not in {'E8', 'E10'} and drip != cur_drip:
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
    ok, nrows = C.chain_ok() if os.path.exists(C.LOGP) else (set(args.tests) <= {'E1', 'E8', 'E10'}, 0)
    code_hash = {f: hashlib.sha256(Path(C.ROOT, f).read_bytes()).hexdigest()[:12]
                 for f in ("paint.py", "beartrap.py", "evidence.py")}
    out = {"ran_at": ran_at, "total_secs": round(time.monotonic() - t0, 1), "port": C.PORT,
           "port_free_after": free, "live_log_rows": nrows, "live_log_chain_intact_at_end": ok,
           "ai_calls": C.ai_calls(), "code_sha256_prefix": code_hash, "results": results}
    path = os.path.relpath(C.write_result(out), C.ROOT)
    print(f"\nPort {C.PORT} free: {free}; chain intact: {ok} ({nrows} rows); AI calls: {C.ai_calls()}; results -> {path}")
    return 0 if free and ok and all(res["pass"] for res in results) else 1


if __name__ == "__main__":
    sys.exit(main())
