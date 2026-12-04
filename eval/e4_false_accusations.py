"""E4 False accusations.
Pass mark: 0 false MATCH over 100,000+ random-session checks on 5+ unrelated texts, plus a 50-session confusion matrix.
Texts: bundled neutral prose, Python module docs,
plus two stress texts packed with the watermark's word pairs (unmarked prose), so the detector faces the worst case."""
import os, random, secrets, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import evidence
from paint import PAIRS, detect

RANDOM_SESSIONS = 12000


def stress_texts():
    rng = random.Random(11)
    words = [w for p in PAIRS for w in p]
    out = []
    for k in range(2):
        out.append((f"stress: random pair-word prose #{k + 1}",
                    " ".join(" ".join(rng.choice(words) for _ in range(rng.randint(8, 14))) + "." for _ in range(150))))
    return out


def random_session_checks(n_sessions):
    texts = C.corpus() + stress_texts()
    key = C.mark_key()
    per_text = {n: {"checks": 0, "false_match": 0, "max_z": -99.0, "slots": None} for n, _ in texts}
    t0 = time.time()
    sessions = [secrets.token_hex(6) for _ in range(n_sessions)]
    for name, text in texts:
        d = per_text[name]
        for sid in sessions:
            r = detect(key, sid, text)
            d["checks"] += 1
            d["slots"] = r["unique_slots"]
            d["max_z"] = max(d["max_z"], r["z"])
            d["false_match"] += r["verdict"] == "MATCH"
    total = sum(d["checks"] for d in per_text.values())
    false = sum(d["false_match"] for d in per_text.values())
    return per_text, total, false, round(time.time() - t0, 1), len(texts)


def confusion(n, mixed_texts, mixed_sessions):
    key = C.mark_key()
    uas = [f"E4-att-{i}-{os.urandom(3).hex()}" for i in range(n)]
    loots, sids = {}, {}
    start = C.mark()
    for ua in uas:
        loot, _, _ = C.crawl_loot(ua, pages=9)
        loots[ua] = " ".join(loot)
    rows = C.rows_since(start)
    for ua in uas:
        sids[ua] = C.sid_for_ua(rows, ua)
    diag_match = off_match = 0
    worst_off_z = -99.0
    for ua_i in uas:
        for ua_j in uas:
            r = detect(key, sids[ua_j], loots[ua_i])
            if ua_i == ua_j:
                diag_match += r["verdict"] == "MATCH"
            else:
                off_match += r["verdict"] == "MATCH"
                worst_off_z = max(worst_off_z, r["z"])
    # same check through the real tool, against every session in the log
    tool_false = tool_miss = 0
    for ua in uas:
        res = evidence.trace(loots[ua])
        matches = {r["session"] for r in res if r["verdict"] == "MATCH"}
        tool_false += len(matches - {sids[ua]})
        tool_miss += sids[ua] not in matches
    mixed = mixed_text_checks(uas, loots, sids, mixed_texts, mixed_sessions)
    return {"mixed_text": mixed, "attackers": n, "distinct_session_ids": len(set(sids.values())), "pairs": n * n, "off_diagonal_pairs": n * (n - 1),
            "diagonal_MATCH": diag_match, "off_diagonal_false_MATCH": off_match, "worst_off_diagonal_z": worst_off_z,
            "tool_trace_false_MATCH_vs_whole_log": tool_false, "tool_trace_missed_own": tool_miss}


MIXED_TEXTS, MIXED_SESSIONS = 20, 5000


def mixed_text_checks(uas, loots, sids, n_texts, n_sessions):
    """Each text mixes two marked copies with neutral prose. Check against random sessions and all matrix sessions."""
    key = C.mark_key()
    rng = random.Random(4)
    filler = C.sentences(" ".join(t for _, t in C.corpus()[:2]))
    false_random = false_known = own_found = checks = 0
    worst_p = 1.0
    for _ in range(n_texts):
        a, b = rng.sample(uas, 2)
        s2 = C.sentences(loots[a]) + C.sentences(loots[b]) + filler
        rng.shuffle(s2)
        text = " ".join(s2)
        for sid in (secrets.token_hex(6) for _ in range(n_sessions)):
            r = detect(key, sid, text)
            checks += 1
            false_random += r["verdict"] == "MATCH"
            worst_p = min(worst_p, r["seg_p"])
        for ua in uas:
            r = detect(key, sids[ua], text)
            if ua in (a, b):
                own_found += r["verdict"] == "MATCH"
            else:
                false_known += r["verdict"] == "MATCH"
    return {"texts": n_texts, "random_checks": checks, "random_false_MATCH": false_random,
            "lowest_sentence_test_p_random": worst_p, "known_attacker_checks": n_texts * (len(uas) - 2),
            "known_attacker_false_MATCH": false_known, "own_copies_found": own_found, "own_copies_in_texts": 2 * n_texts}


def run(reduced=False):
    n_sessions, n_attackers, mixed_texts, mixed_sessions = ((300, 8, 4, 250) if reduced else
                                                            (RANDOM_SESSIONS, 50, MIXED_TEXTS, MIXED_SESSIONS))
    per_text, total, false, secs, ntexts = random_session_checks(n_sessions)
    cm = confusion(n_attackers, mixed_texts, mixed_sessions)
    mx = cm["mixed_text"]
    min_checks = n_sessions * 5 if reduced else 100000
    passed = (total >= min_checks and ntexts >= 5 and false == 0 and cm['diagonal_MATCH'] == n_attackers and cm["off_diagonal_false_MATCH"] == 0
              and cm["tool_trace_false_MATCH_vs_whole_log"] == 0 and mx["random_false_MATCH"] == 0 and mx["known_attacker_false_MATCH"] == 0)
    meas = (f"{'Reduced smoke sample: ' if reduced else ''}"
            f"{false} false MATCH in {total:,} random-session checks over {ntexts} texts ({n_sessions:,} sessions each); "
            f"confusion {n_attackers}x{n_attackers}: {cm['off_diagonal_false_MATCH']} false MATCH in {cm['off_diagonal_pairs']} off-diagonal pairs, "
            f"{cm['diagonal_MATCH']}/{n_attackers} own copies MATCH; mixed texts: {mx['random_false_MATCH']} false MATCH in "
            f"{mx['random_checks']:,} random checks and {mx['known_attacker_false_MATCH']} in {mx['known_attacker_checks']} "
            f"known-attacker checks, {mx['own_copies_found']}/{mx['own_copies_in_texts']} copies in the text found")
    mark = f"0 false MATCH (>={min_checks:,} random checks, >=5 texts, {n_attackers}-session confusion matrix)"
    return C.result("E4", "False accusations", mark, meas, passed,
                    f"detect() with secrets.token_hex(6) session ids, {secs}s; max z seen on unrelated text "
                    f"{max(d['max_z'] for d in per_text.values())}; MATCH needs z>=5 and 90% agreement, or the A771 sentence test at exact p<=1.43e-7 (shared 1-in-3.5M budget)",
                    reduced=reduced, per_text=per_text, confusion=cm, total_checks=total, texts=list(per_text))


if __name__ == "__main__":
    sys.exit(C.standalone(run))
