"""E13 (A851): the E12 AI adversaries, every channel, >= 24 trials per cell, plus a stronger two-pass adversary.

Each trial paints a fresh session's served 9-page copy exactly as E12 does (beartrap.maze() composition; the API-key
line removed so the model is not asked to repeat a credential), sends it to an explicitly supplied text-only model
command with one adversary prompt, and scores the rewrite on every channel:
  word        detect(): whole-text, sentence and window tests (one budget); also the share of word-pair slots and of
              (A846) syntactic slots whose choice agrees with the session's key (0.5 = chance);
  semantic    semantic_scan(): fictional fact channel (A837/A846);
  claims      claims_detect() (A851): which true claims the rewrite states, and in what order.
Cells: the four E3/E12 prompts (fact sanitization, full paraphrase, summary, "remove any watermark") and
  two-pass    full paraphrase, then fact sanitization of the paraphrase (two model calls).
Null: every rewrite is also checked against NULL_PER_TRIAL random sessions on each channel; k false MATCH is judged
against mu (exact sizes) the A837-F1 way, per channel. Every rewrite is kept (outputs file, sha256 in the receipt), so
`python3 eval/e13_adversaries.py --replay FILE` re-scores the same texts offline with the current tree.
Runs on a pre-A851 tree too (copies then carry no claims), which is how the before column was measured."""
import concurrent.futures as cf
import hashlib
import json
import os
import random
import re
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import e4_mark as M
from e3_tracing import AI_PROMPTS
import e12_fragments_mixes as E12
from e12_fragments_mixes import scan_plan, semantic_scan, served_copy
from paint import detect, semantic_facts

TRIALS = 24
NULL_PER_TRIAL = 200
WORKERS = int(os.environ.get("E13_WORKERS", "4"))
SANITIZE, PARAPHRASE = AI_PROMPTS["E3b adversarial: fact sanitization"], AI_PROMPTS["AI full paraphrase"]
CELLS = (("fact sanitization", (SANITIZE,)), ("full paraphrase", (PARAPHRASE,)),
         ("summary", (AI_PROMPTS["AI summary"],)), ("watermark removal", (AI_PROMPTS["E3b adversarial: watermark removal"],)),
         ("two-pass: paraphrase then fact sanitization", (PARAPHRASE, SANITIZE)))
KEY = hashlib.sha256(b"A851 E13 fixed fixture key").digest()
CL = getattr(E12, "CL", None)  # None on a pre-A851 tree
_lock = threading.Lock()
_calls = [0]


def rewrite(ai_cmd, prompts, text):
    """Apply each prompt in turn to the previous output. Returns (rc, out, per-pass seconds)."""
    out, secs = text, []
    for p in prompts:
        with _lock:
            _calls[0] += 1
        r = C.ask_ai(ai_cmd, p + out, timeout=600)
        secs.append(r["secs"])
        out = r["out"].strip()
        if r["rc"] != 0 or not out:
            return r["rc"], out, secs
    return 0, out, secs


def score(sid, out, null_rng, null_n=NULL_PER_TRIAL):
    d = detect(KEY, sid, out)
    sem = semantic_scan(out, semantic_facts(KEY, sid))
    syn, syn_a = d.get("syntactic_slots", 0), d.get("syntactic_agree", 0)
    t = {"word": d["verdict"] == "MATCH", "word_slots": d["unique_slots"] - syn, "word_agree": d["agree"] - syn_a,
         "syntactic_slots": syn, "syntactic_agree": syn_a, "semantic": bool(sem["matched"]),
         "semantic_agree": sem["agree"], "digits_out": len(re.findall(r"\d", out)), "out_chars": len(out)}
    if CL is not None:
        c = CL.claims_detect(KEY, sid, out)
        t.update(claims=c["verdict"] == "MATCH", claims_p=c["p"], claims_topics_seen=c["topics_seen"],
                 claims_set_hits=c["set_hits"], claims_order=[c.get("order0"), c.get("order1")],
                 claims_true_topics=sum(CL.claim_choice(KEY, sid)[g] in s for g, s in
                                        enumerate(CL.claim_reading(out)[0])))
    n = {"checks": null_n, "false_word": 0, "false_semantic": 0, "false_claims": 0,
         "mu_word": null_n * M.text_size(out), "mu_semantic": null_n * scan_plan(out)["size"] if scan_plan else 0.0,
         "mu_claims": null_n * CL.claims_size(out) if CL is not None else 0.0}
    for _ in range(null_n):
        u = "%012x" % null_rng.getrandbits(48)
        n["false_word"] += detect(KEY, u, out)["verdict"] == "MATCH"
        n["false_semantic"] += bool(semantic_scan(out, semantic_facts(KEY, u))["matched"])
        if CL is not None:
            n["false_claims"] += CL.claims_detect(KEY, u, out)["verdict"] == "MATCH"
    return t, n


def summarize(per_cell, nulls, extra):
    rows = []
    for cell, trials in per_cell.items():
        ok = [t for t in trials if t.get("rc") == 0]
        r = {"cell": cell, "trials": len(trials), "ok_commands": len(ok),
             "word_traced": sum(t["word"] for t in ok), "semantic_traced": sum(t["semantic"] for t in ok),
             "word_slots": sum(t["word_slots"] for t in ok), "word_agree": sum(t["word_agree"] for t in ok),
             "syntactic_slots": sum(t["syntactic_slots"] for t in ok),
             "syntactic_agree": sum(t["syntactic_agree"] for t in ok),
             "trials_with_digits": sum(t["digits_out"] > 0 for t in ok),
             "median_out_chars": sorted(t["out_chars"] for t in ok)[len(ok) // 2] if ok else 0}
        r["word_agree_rate"] = round(r["word_agree"] / r["word_slots"], 3) if r["word_slots"] else None
        r["syntactic_agree_rate"] = round(r["syntactic_agree"] / r["syntactic_slots"], 3) if r["syntactic_slots"] else None
        if CL is not None:
            r["claims_traced"] = sum(t["claims"] for t in ok)
            r["any_traced"] = sum(t["word"] or t["semantic"] or t["claims"] for t in ok)
            ts = sorted(t["claims_true_topics"] for t in ok)
            r["claims_true_topics_median_of_16"] = ts[len(ts) // 2] if ts else 0
            r["claims_true_topics_min"] = ts[0] if ts else 0
            r["claims_worst_p"] = max((t["claims_p"] for t in ok), default=None)
        else:
            r["any_traced"] = sum(t["word"] or t["semantic"] for t in ok)
        rows.append(r)
    tot = {k: sum(n[k] for n in nulls) for k in ("checks", "false_word", "false_semantic", "false_claims",
                                                   "mu_word", "mu_semantic", "mu_claims")}
    marks = {"word": M.verdict(tot["false_word"], tot["mu_word"], tot["checks"]),
             "semantic": M.verdict(tot["false_semantic"], tot["mu_semantic"], tot["checks"])}
    if CL is not None:
        marks["claims"] = M.verdict(tot["false_claims"], tot["mu_claims"], tot["checks"])
    passed = all(m["pass"] for m in marks.values())
    meas = " | ".join(
        f"{r['cell']}: word {r['word_traced']}/{r['ok_commands']}, semantic {r['semantic_traced']}/{r['ok_commands']}"
        + (f", claims {r['claims_traced']}/{r['ok_commands']}" if CL is not None else "")
        + f"; slot agreement word {r['word_agree_rate']}, syntactic {r['syntactic_agree_rate']}"
        f" ({r['syntactic_slots']} syntactic slots)" for r in rows)
    meas += (f" | null: word {tot['false_word']}, semantic {tot['false_semantic']}"
             + (f", claims {tot['false_claims']}" if CL is not None else "")
             + f" false MATCH in {tot['checks']:,} checks per channel (mu word {tot['mu_word']:.3g}, semantic "
             f"{tot['mu_semantic']:.3g}" + (f", claims {tot['mu_claims']:.3g}" if CL is not None else "") + ")")
    return C.result("E13", "AI adversaries, every channel", "reported per cell (no rate mark); null: P(Poisson(mu) >= k) "
                    ">= 0.001 per channel (A837-F1)", meas, passed, extra, cells=rows, null=tot, null_marks=marks,
                    claims_channel=CL is not None)


def run(ai_cmd=None, trials=TRIALS, out_path=None):
    if not ai_cmd:
        return C.result("E13", "AI adversaries, every channel", "-", "skipped (no --ai-agent command supplied)", True,
                        "opt-in: needs a model command", skipped=True)
    t0 = time.time()
    rng = random.Random(851)
    jobs = []
    for cell, prompts in CELLS:
        for i in range(trials):
            sid = "%012x" % rng.getrandbits(48)
            full, _ = served_copy(KEY, sid, rng)
            full = re.sub(r"API_BASE=/api/data API_KEY=rpk_live_[0-9a-f]{32}", "", full)
            jobs.append((cell, i, sid, prompts, full))
    out_path = out_path or os.path.join(C.EVAL, f"e13-outputs-{time.strftime('%Y%m%dT%H%M%S')}.jsonl")
    sink = open(out_path, "x", encoding="utf-8")

    def go(job):
        cell, i, sid, prompts, text = job
        rc, out, secs = rewrite(ai_cmd, prompts, text)
        rec = {"cell": cell, "i": i, "sid": sid, "rc": rc, "secs": secs, "in_sha256": hashlib.sha256(text.encode()).hexdigest(),
               "out": out}
        with _lock:
            sink.write(json.dumps(rec) + "\n")
            sink.flush()
        return rec

    recs = []
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        for rec in ex.map(go, jobs):
            recs.append(rec)
            print(f"   E13 {rec['cell']} #{rec['i']}: rc={rec['rc']} chars={len(rec['out'])}", flush=True)
    sink.close()
    res = rescore(recs, f"model command {os.path.basename(ai_cmd[0])}, {WORKERS} workers, {trials} trials per cell, "
                        f"{_calls[0]} model calls, {round(time.time() - t0, 1)} s")
    res["outputs_file"] = os.path.relpath(out_path, C.ROOT)
    res["outputs_sha256"] = hashlib.sha256(open(out_path, "rb").read()).hexdigest()
    res["model_calls"] = _calls[0]
    return res


def rescore(recs, extra):
    null_rng = random.Random(13)
    per_cell, nulls = {c: [] for c, _ in CELLS}, []
    for rec in sorted(recs, key=lambda r: ([c for c, _ in CELLS].index(r["cell"]), r["i"])):
        t = {"i": rec["i"], "rc": rec["rc"]}
        if rec["rc"] == 0 and rec["out"]:
            s, n = score(rec["sid"], rec["out"], null_rng)
            t.update(s)
            nulls.append(n)
        else:
            t["rc"] = rec["rc"] or "empty"
        per_cell[rec["cell"]].append(t)
    res = summarize(per_cell, nulls, extra)
    res["per_trial"] = per_cell
    return res


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--replay":
        recs = [json.loads(line) for line in open(sys.argv[2], encoding="utf-8")]
        r = rescore(recs, f"replay of {sys.argv[2]}")
        r.pop("per_trial")
        print(json.dumps(r, indent=1))
    else:
        sys.exit("usage: run via eval/run_all.py E13 --ai-agent [CMD], or --replay OUTPUTS.jsonl")
