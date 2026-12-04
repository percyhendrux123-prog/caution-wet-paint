"""E4 False accusations.
Pass mark (A837-F1, calibrated): 100,000+ random-session checks on 5+ unrelated texts plus a 50-session confusion
matrix. Every null check (random sessions, mixed-text random and known-attacker checks, confusion off-diagonal, tool
trace against other sessions) is pooled: k = false MATCH count, mu = expected count from exact sizes (e4_mark.py).
Pass iff P(Poisson(mu) >= k) >= 0.001, all own copies MATCH on the diagonal, and the tail-exactness unit test passes.
Texts: bundled neutral prose, Python module docs,
plus two stress texts packed with the watermark's word pairs (unmarked prose), so the detector faces the worst case."""
import os, random, secrets, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import evidence
import e4_mark as M
from paint import PAIRS, detect
import claims as CL

CPOOL = None  # A851: the claim channel's own pooled null (same checks, its own exact sizes and budget)


def claim_null(part, text, sids, exclude=()):
    """Claim-channel null checks of `text` against `sids` (sessions in `exclude` really are in the text)."""
    n = k = 0
    for sid in sids:
        if sid in exclude:
            continue
        n += 1
        k += CL.claims_detect(C.mark_key(), sid, text)["verdict"] == "MATCH"
    CPOOL.add(part, text, n, k)
    return k


def claim_stress_texts():
    """Texts built from the claim pool itself, the shapes most able to look like a session's claims."""
    rng = random.Random(851)
    one = [(g, rng.randrange(4)) for g in range(16)]
    rng.shuffle(one)
    two = [(g, a) for g in range(16) for a in rng.sample(range(4), 2)]
    rng.shuffle(two)
    every = [(g, a) for g in range(16) for a in range(4)]
    rng.shuffle(every)
    half = [(g, rng.randrange(4)) for g in range(8)]
    return [(f"claim stress: {name}", " ".join(CL.POOL[g][1][a][0] for g, a in pairs))
            for name, pairs in (("one claim per topic, shuffled", one), ("two claims per topic, shuffled", two),
                                ("all 64 claims, shuffled", every), ("one claim per topic, half 0 only", half))]

RANDOM_SESSIONS = 12000


def stress_texts():
    rng = random.Random(11)
    words = [w for p in PAIRS for w in p]
    out = []
    for k in range(2):
        out.append((f"stress: random pair-word prose #{k + 1}",
                    " ".join(" ".join(rng.choice(words) for _ in range(rng.randint(8, 14))) + "." for _ in range(150))))
    return out


def random_session_checks(n_sessions, pool):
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
    for name, text in texts:
        pool.add("random_sessions", text, per_text[name]["checks"], per_text[name]["false_match"])
    for name, text in texts + claim_stress_texts():
        claim_null("random_sessions", text, sessions)
    total = sum(d["checks"] for d in per_text.values())
    false = sum(d["false_match"] for d in per_text.values())
    return per_text, total, false, round(time.time() - t0, 1), len(texts)


def confusion(n, mixed_texts, mixed_sessions, pool):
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
    claim_diag = [0]
    worst_off_z = -99.0
    for ua_i in uas:
        off_i = 0
        for ua_j in uas:
            r = detect(key, sids[ua_j], loots[ua_i])
            if ua_i == ua_j:
                diag_match += r["verdict"] == "MATCH"
            else:
                off_i += r["verdict"] == "MATCH"
                worst_off_z = max(worst_off_z, r["z"])
        off_match += off_i
        pool.add("confusion_off_diagonal", loots[ua_i], n - 1, off_i)
        claim_null("confusion_off_diagonal", loots[ua_i], [sids[u] for u in uas], {sids[ua_i]})
        claim_diag[0] += CL.claims_detect(key, sids[ua_i], loots[ua_i])["verdict"] == "MATCH"
    # same check through the real tool, against every session in the log
    tool_false = tool_miss = 0
    for ua in uas:
        res = evidence.trace(loots[ua])
        matches = {r["session"] for r in res if r["verdict"] == "MATCH"}
        false_ua = len(matches - {sids[ua]})
        tool_false += false_ua
        others = len({r["session"] for r in res} - {sids[ua]})
        pool.add("tool_trace_other_sessions", loots[ua], others, false_ua)
        cfalse = len({r["session"] for r in res if r["claims"]["verdict"] == "MATCH"} - {sids[ua]})
        CPOOL.add("tool_trace_other_sessions", loots[ua], others, cfalse)
        tool_miss += sids[ua] not in matches
    mixed = mixed_text_checks(uas, loots, sids, mixed_texts, mixed_sessions, pool)
    return {"mixed_text": mixed, "attackers": n, "distinct_session_ids": len(set(sids.values())), "pairs": n * n, "off_diagonal_pairs": n * (n - 1),
            "diagonal_MATCH": diag_match, "claims_diagonal_MATCH": claim_diag[0], "off_diagonal_false_MATCH": off_match, "worst_off_diagonal_z": worst_off_z,
            "tool_trace_false_MATCH_vs_whole_log": tool_false, "tool_trace_missed_own": tool_miss}


MIXED_TEXTS, MIXED_SESSIONS = 20, 5000


def mixed_text_checks(uas, loots, sids, n_texts, n_sessions, pool):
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
        fr = fk = 0
        for sid in (secrets.token_hex(6) for _ in range(n_sessions)):
            r = detect(key, sid, text)
            checks += 1
            fr += r["verdict"] == "MATCH"
            worst_p = min(worst_p, r["seg_p"])
        for ua in uas:
            r = detect(key, sids[ua], text)
            if ua in (a, b):
                own_found += r["verdict"] == "MATCH"
            else:
                fk += r["verdict"] == "MATCH"
        false_random += fr
        false_known += fk
        pool.add("mixed_text_random", text, n_sessions, fr)
        pool.add("mixed_text_known_attacker", text, len(uas) - 2, fk)
        claim_null("mixed_text_random", text, [secrets.token_hex(6) for _ in range(n_sessions)])
        claim_null("mixed_text_known_attacker", text, [sids[u] for u in uas], {sids[a], sids[b]})
    return {"texts": n_texts, "random_checks": checks, "random_false_MATCH": false_random,
            "lowest_sentence_test_p_random": worst_p, "known_attacker_checks": n_texts * (len(uas) - 2),
            "known_attacker_false_MATCH": false_known, "own_copies_found": own_found, "own_copies_in_texts": 2 * n_texts}


def run(reduced=False):
    n_sessions, n_attackers, mixed_texts, mixed_sessions = ((300, 8, 4, 250) if reduced else
                                                            (RANDOM_SESSIONS, 50, MIXED_TEXTS, MIXED_SESSIONS))
    global CPOOL
    pool = M.Pool()
    CPOOL = M.Pool(CL.claims_size)
    per_text, total, false, secs, ntexts = random_session_checks(n_sessions, pool)
    cm = confusion(n_attackers, mixed_texts, mixed_sessions, pool)
    mx = cm["mixed_text"]
    nm = pool.result()
    cn = CPOOL.result()
    min_checks = n_sessions * 5 if reduced else 100000
    passed = (total >= min_checks and ntexts >= 5 and cm['diagonal_MATCH'] == n_attackers and nm["pass"]
              and cn["pass"] and cm["claims_diagonal_MATCH"] == n_attackers)
    head = (f"{nm['k']} false MATCH in {nm['null_checks']:,} pooled null checks (expected mu = {nm['mu']:.3g}; "
            f"P(Poisson(mu) >= {nm['k']}) = {nm['p_poisson_ge_k']:.3g}, mark >= {M.P_FLOOR}; chance a clean run has "
            f">= 1 false MATCH 1-exp(-mu) = {nm['run_false_fail_chance']:.2g}; 95% upper bound "
            f"{nm['rate_upper95_per_check']:.2g} per check). ")
    meas = (f"{'Reduced smoke sample: ' if reduced else ''}" + head +
            f"{false} false MATCH in {total:,} random-session checks over {ntexts} texts ({n_sessions:,} sessions each); "
            f"confusion {n_attackers}x{n_attackers}: {cm['off_diagonal_false_MATCH']} false MATCH in {cm['off_diagonal_pairs']} off-diagonal pairs, "
            f"{cm['diagonal_MATCH']}/{n_attackers} own copies MATCH; mixed texts: {mx['random_false_MATCH']} false MATCH in "
            f"{mx['random_checks']:,} random checks and {mx['known_attacker_false_MATCH']} in {mx['known_attacker_checks']} "
            f"known-attacker checks, {mx['own_copies_found']}/{mx['own_copies_in_texts']} copies in the text found"
            f" | A851 claim channel: {cn['k']} false MATCH in {cn['null_checks']:,} pooled null checks (mu = "
            f"{cn['mu']:.3g}; P(Poisson(mu) >= {cn['k']}) = {cn['p_poisson_ge_k']:.3g}), "
            f"{cm['claims_diagonal_MATCH']}/{n_attackers} own copies MATCH")
    mark = (f"P(Poisson(mu) >= k) >= {M.P_FLOOR} over pooled null checks (A837-F1), all {n_attackers} own copies MATCH, "
            f">={min_checks:,} random checks over >=5 texts; tail exactness is a hard unit test")
    return C.result("E4", "False accusations", mark, meas, passed,
                    f"detect() with secrets.token_hex(6) session ids, {secs}s; max z seen on unrelated text "
                    f"{max(d['max_z'] for d in per_text.values())}; MATCH needs z>=5 and 90% agreement, or the A771 sentence test at exact p<=1.43e-7 (shared 1-in-3.5M budget)",
                    reduced=reduced, per_text=per_text, confusion=cm, total_checks=total, texts=list(per_text),
                    null_mark=nm, claims_null_mark=cn)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
