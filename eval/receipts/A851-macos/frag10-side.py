"""A851 side measurement: 10% fragments, 480 trials, copies with vs without the claim block (same detect())."""
import hashlib, json, random, sys
sys.path[:0] = ["<repo>", "<repo>/eval"]
import e12_fragments_mixes as E, paint, claims
from semantic import semantic_scan
from paint import semantic_facts
key = hashlib.sha256(b"A851 fragment side key").digest()
N = 480
out = {}
for mode in ("without claims (pre-A851 copy)", "with claims (A851 copy)"):
    E.CL = None if mode.startswith("without") else claims
    rng = random.Random(10)
    c = {"word": 0, "semantic": 0, "claims": 0, "any": 0, "prose_word": 0}
    for i in range(N):
        sid = "%012x" % rng.getrandbits(48)
        full, prose = E.served_copy(key, sid, rng)
        fr = E.fragment(full, 0.10, rng)
        w = paint.detect(key, sid, fr)["verdict"] == "MATCH"
        s = semantic_scan(fr, semantic_facts(key, sid))["matched"]
        cl = claims.claims_detect(key, sid, fr)["verdict"] == "MATCH" if E.CL else False
        c["word"] += w; c["semantic"] += bool(s); c["claims"] += cl; c["any"] += w or bool(s) or cl
        c["prose_word"] += paint.detect(key, sid, E.fragment(prose, 0.10, rng))["verdict"] == "MATCH"
        for f in (paint._parse, paint._windows, paint._structure, claims.claim_plan, claims.claim_reading):
            f.cache_clear()
    out[mode] = c
    print(mode, c, flush=True)
json.dump({"trials": N, "results": out}, open("<repo>/eval/receipts/A851-macos/frag10-side.json", "w"), indent=1)
