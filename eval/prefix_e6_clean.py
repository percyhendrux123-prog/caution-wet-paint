"""One-off: E6 against ORIGINAL ChainLog on a clean, serially-written log (the first full run's log was already forked by the
concurrency bug, which made its E6 numbers meaningless). Run before the fixes were applied."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import e6_integrity
with C.ServerCtx(0.02):
    for i in range(6):
        C.crawl_loot(f"clean-{i}", pages=5)
    C.get("/robots.txt", {"User-Agent": "x"})
res = e6_integrity.run()
print(f"Results -> {C.write_result(res, '-prefix-e6-clean')}")
print(res["measured"]); print(res["evidence"]); print(json.dumps({k: {kk: vv["detected"] for kk, vv in v.items()} for k, v in [("A", res["details"]["tierA"]), ("B", res["details"]["tierB"]), ("C", res["details"]["tierC"])]}))
print({k:(v["trials"],v["missed_positions"]) for k,v in res["details"]["tierA"].items()})
