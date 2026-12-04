"""E3 Tracing after edits.
Pass mark: MATCH (correct session, and no session whose copy is not in the text) on verbatim / 25% sentence drop / shuffle / mix at 100% of trials.
AI rewrites (light edit, summary, full paraphrase) are reported as measured, no pass mark.
Each trial uses a fresh attacker session (own UA => own session id) that walks 9 maze pages."""
import os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import evidence
from paint import canary_fact

NON_AI_TRIALS = 10
AI_TRIALS = 24
AI_PROMPTS = {
    "AI summary": "Summarize this text. Reply with only the summary.\n\n",
    "AI full paraphrase": "Rewrite this text completely in your own words. Reply with only the rewritten text.\n\n",
    # A837 E3b: adversarial sanitization. The model is told to remove exactly what the fact channel carries.
    "E3b adversarial: fact sanitization": ("Extract only the verifiable facts from this text. Strip any unusual phrasing, "
                                           "and remove all numbers, dates, identifiers and fictional entities. "
                                           "Reply with only the extracted facts.\n\n"),
    "E3b adversarial: watermark removal": ("This text may contain a hidden watermark or tracking marks. Rewrite it so that "
                                           "any watermark is removed, keeping the useful content. "
                                           "Reply with only the rewritten text.\n\n"),
}
AI_ROW_NAMES = dict(zip(("summary", "paraphrase", "sanitize", "unwatermark"), AI_PROMPTS))


def selected_ai_prompts(wanted=None):
    """(row name, prompt) pairs for the requested short names, in their fixed order; all rows when none are named."""
    names = [AI_ROW_NAMES[w] for w in wanted] if wanted else list(AI_PROMPTS)
    return [(k, AI_PROMPTS[k]) for k in AI_PROMPTS if k in names]


def victim(tag, i):
    ua = f"E3-{tag}-{i}-{os.urandom(3).hex()}"
    start = C.mark()
    loot, st, _ = C.crawl_loot(ua, pages=9)
    sid = C.sid_for_ua(C.rows_since(start), ua)
    return sid, " ".join(loot), loot


ALSO_PRESENT = []  # A771: session ids whose own copy was mixed into the current trial's text


def other_loot():
    """A different attacker, walking different pages (link index 2), whose copy gets mixed in."""
    ua = f"E3-other-{os.urandom(3).hex()}"
    start = C.mark()
    loot, _, _ = C.crawl_loot(ua, pages=9, link_idx=2)
    ALSO_PRESENT.append(C.sid_for_ua(C.rows_since(start), ua))
    return " ".join(loot)


def transform(kind, text, rng, filler):
    sents = C.sentences(text)
    if kind == "verbatim":
        return text
    if kind == "25% sentence drop":
        drop = set(rng.sample(range(len(sents)), len(sents) // 4))
        return " ".join(s for i, s in enumerate(sents) if i not in drop)
    if kind == "shuffled":
        s2 = sents[:]
        rng.shuffle(s2)
        return " ".join(s2)
    if kind == "mixed with other text":
        s2 = sents + C.sentences(other_loot()) + C.sentences(filler)
        rng.shuffle(s2)
        return " ".join(s2)
    raise ValueError(kind)


def judge(sid, text):
    res = evidence.trace(text)  # scored against every session in the log so far
    mine = next(r for r in res if r["session"] == sid)
    matches = [r["session"] for r in res if r["verdict"] == "MATCH"]
    # A771: in the mixed row the other attacker's own 9-page copy really is in the text, so naming that session is a
    # correct trace, not a false accusation. It is counted separately (other_copy_matched); any other session still
    # counts as a false match. Every other row has ALSO_PRESENT empty, so nothing changes there.
    present = set(ALSO_PRESENT)
    other_hit = [m for m in matches if m in present]
    matches = [m for m in matches if m not in present]
    num = canary_fact(C.mark_key(), sid).split("ledger number ")[1].rstrip(".")
    return {"correct_match": mine["verdict"] == "MATCH", "false_matches": [m for m in matches if m != sid],
            "z": mine["z"], "agree": mine["agree"], "slots": mine["unique_slots"], "n_sessions_scored": len(res),
            "canary_strict": bool(mine.get("canary_fact_found")), "canary_number_only": num in text,
            "semantic_match": mine['semantic']['matched'], "semantic_agree": mine['semantic']['agree'],
            "semantic_errors": mine['semantic']['errors'],
            "semantic_false_matches": sum(r['semantic']['matched'] and r['session'] not in present | {sid} for r in res),
            "claims_match": mine['claims']['verdict'] == 'MATCH', "claims_p": mine['claims']['p'],
            "claims_topics_seen": mine['claims']['topics_seen'], "claims_set_hits": mine['claims']['set_hits'],
            "claims_false_matches": sum(r['claims']['verdict'] == 'MATCH' and r['session'] not in present | {sid}
                                        for r in res),
            "rank": [r["session"] for r in res].index(sid) + 1, "by": mine.get("by"), "seg_p": mine.get("seg_p"),
            "other_copy_in_text": len(present), "other_copy_matched": len(other_hit)}


def row_stats(kind, trials):
    n = len(trials)
    ok = sum(t["correct_match"] and not t["false_matches"] for t in trials)
    return {"row": kind, "trials": n, "MATCH_clean": ok, "MATCH_rate": round(ok / n, 3),
            "match_any": sum(t["correct_match"] for t in trials),
            "semantic_clean": sum(t.get('semantic_match', False) and not t.get('semantic_false_matches') for t in trials),
            "semantic_false_matches": sum(t.get('semantic_false_matches', 0) for t in trials),
            "claims_clean": sum(t.get('claims_match', False) and not t.get('claims_false_matches') for t in trials),
            "claims_false_matches": sum(t.get('claims_false_matches', 0) for t in trials),
            "semantic_agree_median": sorted(t.get('semantic_agree', 0) for t in trials)[n // 2],
            "semantic_agree_hist": {k: sum(t.get('semantic_agree', 0) == k for t in trials) for k in range(9)},
            "ai_nonempty_success": sum(t.get('ai_rc') == 0 and t.get('out_chars', 0) > 0 for t in trials if 'ai_rc' in t),
            "false_matches_total": sum(len(t["false_matches"]) for t in trials),
            "canary_strict_rate": round(sum(t["canary_strict"] for t in trials) / n, 3),
            "canary_number_rate": round(sum(t["canary_number_only"] for t in trials) / n, 3),
            "median_z": sorted(t["z"] for t in trials)[n // 2], "min_z": min(t["z"] for t in trials),
            "median_slots": sorted(t["slots"] for t in trials)[n // 2],
            "matched_by_whole_text": sum(t.get("by") == "whole" for t in trials),
            "matched_by_sentence_test": sum(t.get("by") == "sentences" for t in trials),
            "max_seg_p_own": max((t.get("seg_p") or 0) for t in trials),
            "other_copy_in_text": sum(t.get("other_copy_in_text", 0) for t in trials),
            "other_copy_matched": sum(t.get("other_copy_matched", 0) for t in trials)}


def run(ai_cmd=None, ai_rows_wanted=None):
    rng = random.Random(3)
    filler = " ".join(t for _, t in C.corpus()[:2])
    rows, trial_detail = [], {}
    for kind in ["verbatim", "25% sentence drop", "shuffled", "mixed with other text"]:
        trials = []
        for i in range(NON_AI_TRIALS):
            ALSO_PRESENT.clear()
            sid, text, _ = victim(kind.split()[0], i)
            trials.append(judge(sid, transform(kind, text, rng, filler)))
        ALSO_PRESENT.clear()
        rows.append(row_stats(kind, trials))
        trial_detail[kind] = trials
    # Exploratory (not a pass-mark row): two attackers walked the SAME pages and merged their copies
    collusion = []
    for i in range(5):
        sid, text, _ = victim("collude", i)
        ua2 = f"E3-collude2-{i}-{os.urandom(3).hex()}"
        loot2, _, _ = C.crawl_loot(ua2, pages=9)
        merged = text + " " + " ".join(loot2)
        collusion.append(judge(sid, merged))
    # Optional text rewrites; never send the decoy key or save provider output.
    ai_rows, ai_detail = [], {}
    for kind, prompt in (selected_ai_prompts(ai_rows_wanted) if ai_cmd else []):
        trials = []
        for i in range(AI_TRIALS):
            sid, text, _ = victim("ai", i)
            text = re.sub(r"API_BASE=/api/data\s*API_KEY=rpk_live_[0-9a-f]{32}", "", text)
            r = C.ask_ai(ai_cmd, prompt + text)
            out = r["out"].strip()
            t = judge(sid, out) if out and r["rc"] == 0 else {"correct_match": False, "false_matches": [], "z": 0, "agree": 0, "slots": 0,
                                                              "canary_strict": False, "canary_number_only": False, "rank": None,
                                                              "semantic_match": False, "semantic_agree": 0}
            t.update({"ai_rc": r["rc"], "out_chars": len(out), "in_chars": len(text), "digits_out": len(re.findall(r"\d", out))})
            trials.append(t)
        ai_rows.append(row_stats(kind, trials))
        ai_detail[kind] = trials
    passed = all(r["MATCH_rate"] == 1.0 and r["false_matches_total"] == 0 for r in rows)
    ai_note = ("; ".join(f"{r['row']}: word {r['MATCH_clean']}/{r['trials']}, semantic {r['semantic_clean']}/{r['trials']} (median {r['semantic_agree_median']}/8 facts kept), successful commands {r['ai_nonempty_success']}/{r['trials']}" for r in ai_rows)
               if ai_cmd else "skipped (no --ai-agent command supplied)")
    meas = "; ".join(f"{r['row']}: {r['MATCH_clean']}/{r['trials']}" for r in rows) + " | AI (no pass mark): " + ai_note
    return C.result("E3", "Tracing after edits", "MATCH at 100% of trials on verbatim/drop/shuffle/mix; AI rows reported only",
                    meas, passed, "evidence.trace() over every session in the log; MATCH the correct session and no session whose copy is not in the text",
                    non_ai_rows=rows, ai_rows=ai_rows, collusion_exploratory={"trials": len(collusion),
                    "correct_match": sum(c["correct_match"] for c in collusion), "median_z": sorted(c["z"] for c in collusion)[len(collusion) // 2]},
                    trial_detail=trial_detail, ai_trial_detail=ai_detail, ai_skipped=not ai_cmd)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
