"""A851 threat-model pilot: what survives each E12 adversary? Saves raw outputs for reading."""
import concurrent.futures as cf, hashlib, json, os, random, re, subprocess, sys
WT = os.path.expanduser("~/dev/claude-ports/cwp-a851-wt")
sys.path[:0] = [WT, WT + "/eval"]
import claims
from paint import canary_fact, painted_paragraph, semantic_facts, detect
from e3_tracing import AI_PROMPTS
OUT = os.path.dirname(os.path.abspath(__file__))
CMD = ["claude", "-p", "--tools", "", "--strict-mcp-config", "--no-session-persistence"]
key = hashlib.sha256(b"A851 pilot key").digest()


def copy(sid, rng, pages=9):
    full = []
    for depth in range(1, pages + 1):
        path = f"/archive/{depth}-{rng.getrandbits(24):06x}"
        page = [f"Archive {depth}", painted_paragraph(key, sid, path), " ".join(claims.claim_sentences(key, sid, depth)),
                canary_fact(key, sid), *semantic_facts(key, sid), *[f"more {i}" for i in range(5)]]
        full.append(" ".join(page))
    return " ".join(full)


def ask(prompt):
    r = subprocess.run(CMD, input=prompt, capture_output=True, text=True, timeout=400, cwd=OUT)
    return r.stdout.strip()


jobs = [(n, k) for n, k in (("sanitize", 3), ("paraphrase", 2), ("summary", 1), ("unwatermark", 1))]
names = dict(zip(("summary", "paraphrase", "sanitize", "unwatermark"), AI_PROMPTS))
rng = random.Random(851)
tasks = []
for short, n in jobs:
    for i in range(n):
        sid = "%012x" % rng.getrandbits(48)
        tasks.append((short, i, sid, copy(sid, rng)))


def run(t):
    short, i, sid, text = t
    out = ask(AI_PROMPTS[names[short]] + text)
    return short, i, sid, text, out


res = []
with cf.ThreadPoolExecutor(4) as ex:
    for short, i, sid, text, out in ex.map(run, tasks):
        d = claims.claims_detect(key, sid, out)
        seen, first = claims.claim_reading(out)
        truth = claims.claim_choice(key, sid)
        correct = sum(truth[g] in seen[g] for g in range(16))
        wrong = sum(bool(seen[g] - {truth[g]}) for g in range(16))
        null = [claims.claims_detect(key, "%012x" % random.getrandbits(48), out)["verdict"] for _ in range(50)]
        res.append({"adv": short, "i": i, "sid": sid, "chars_in": len(text), "chars_out": len(out), "correct_topics": correct,
                    "wrong_alt_topics": wrong, "detect": d, "null_match": null.count("MATCH"),
                    "word": detect(key, sid, out)["verdict"]})
        open(f"{OUT}/out-{short}-{i}.txt", "w").write(out)
        print(json.dumps(res[-1]), flush=True)
open(f"{OUT}/in-sample.txt", "w").write(tasks[0][3])
json.dump(res, open(f"{OUT}/pilot.json", "w"), indent=1)
