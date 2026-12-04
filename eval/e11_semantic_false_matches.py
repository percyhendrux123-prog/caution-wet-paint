"""E11: semantic (fact) channel false matches at scale, E4-style.

Pass mark (A846, the A837-F1 way): 100,000+ checks of texts against sessions that were never served them; k false
matches are judged against mu, the sum of every check's exact null size (semantic.scan_plan: legacy decode + whole-text
set decode + every sliding window), pass iff P(Poisson(mu) >= k) >= 0.001. The size is exact (null_size() is checked
against brute force over small fields in test_a846.py).
Rows:
  - unrelated texts: bundled neutral prose and Python docs, plus four stress texts dense with fact-shaped noise
    (random 2041-2043 dates, random quantities and IDs in every fact pattern, random kiln/tray orderings),
    each checked against RANDOM_SESSIONS random session ids;
  - other sessions' copies: a session's own served facts (verbatim, half kept, two wrong values) checked against
    unrelated random sessions. This is the realistic accusation risk: a real copy, the wrong candidate.
The decoder used is the shipped semantic_scan() with one candidate per check, exactly as evidence.trace() does.
Also reported, no pass mark: self-match on mixed copies of two and three sessions, by the legacy whole-text decode and
by the scan.
Synthetic, deterministic decoder fixtures; not a population or deployment error rate.
"""
import os, random, secrets, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import e4_mark as M
from semantic import MONTHS, scan_plan, semantic_decode, semantic_facts, semantic_scan, symbols

RANDOM_SESSIONS = 12000
SOURCES, PER_SOURCE = 1000, 100


def noise_texts(rng):
    """Unmarked prose packed with values in every fact pattern the decoder reads."""
    out = []
    for k in range(4):
        lines = []
        for _ in range(240):
            pick = rng.randrange(8)
            if pick == 0:
                y, m, d = rng.choice((2041, 2042, 2043)), rng.randint(1, 12), rng.randint(1, 28)
                lines.append(f"The fair opened on {y}-{m:02d}-{d:02d}." if rng.random() < .5
                             else f"It closed on {MONTHS[m - 1]} {d}, {y}.")
            elif pick == 1:
                lines.append(f"The store listed {rng.randint(1000, 9999)} quartz tiles.")
            elif pick == 2:
                lines.append(f"A crate held {rng.randint(1000, 9999)} linen tags.")
            elif pick in (3, 4, 5):
                lines.append(f"Reference {('MRV', 'QPL', 'VGX')[pick - 3]}-{rng.randint(1000, 9999)} was filed.")
            elif pick == 6:
                lines.append(f"The bin had {rng.randint(1000, 9999)} copper rivets.")
            else:
                lines.append(f"Kiln {rng.randint(1, 32)} before Tray {rng.randint(1, 32)}.")
        # Densest case: many values per pattern collide into erasures, so also include a sparse text
        # with exactly one random value per pattern, the shape most able to look like a codeword.
        if k >= 2:
            lines = [
                f"The fair opened on {rng.choice((2041, 2042, 2043))}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}.",
                f"The store listed {rng.randint(2000, 3008)} quartz tiles.",
                f"A crate held {rng.randint(3000, 4008)} linen tags.",
                f"Reference MRV-{rng.randint(4000, 5008)} was filed.",
                f"Ticket QPL-{rng.randint(5000, 6008)} was open.",
                f"Code VGX-{rng.randint(6000, 7008)} was used.",
                f"The bin had {rng.randint(7000, 8008)} copper rivets.",
                f"Kiln {rng.randint(1, 31)} before Tray {rng.randint(1, 32)}."]
        out.append((f"stress: fact-shaped noise #{k + 1} ({'dense' if k < 2 else 'one value per pattern'})", " ".join(lines)))
    return out


def run(reduced=False):
    rng = random.Random(1101)
    key = C.mark_key()
    n_sessions = RANDOM_SESSIONS // 10 if reduced else RANDOM_SESSIONS
    n_sources = SOURCES // 10 if reduced else SOURCES
    t0 = time.time()
    sessions = [secrets.token_hex(6) for _ in range(n_sessions)]
    books = {}

    def book(sid):
        if sid not in books:
            books[sid] = semantic_facts(key, sid)
        return books[sid]

    per_text = {}
    texts = C.corpus() + noise_texts(rng)
    mu = {"unrelated_texts": 0.0, "other_session_copies": 0.0}
    for name, text in texts:
        obs = symbols(text)
        plan = scan_plan(text)
        d = per_text[name] = {"checks": 0, "false_match": 0, "observed_symbols": 8 - obs.count(None), "max_agree": 0,
                              "windows": len(plan["decodes"]) - 1, "null_size_per_check": plan["size"]}
        for sid in sessions:
            r = semantic_scan(text, book(sid))
            d["checks"] += 1
            d["false_match"] += r["matched"]
            d["max_agree"] = max(d["max_agree"], r["agree"], r["best_set_agree"])
        mu["unrelated_texts"] += d["checks"] * plan["size"]

    copies = {k: {"checks": 0, "false_match": 0, "max_agree": 0, "own_match": 0, "own_checks": 0}
              for k in ("verbatim", "half kept", "two errors")}
    for _ in range(n_sources):
        src = secrets.token_hex(6)
        facts = list(book(src))
        wrong = semantic_facts(key, secrets.token_hex(6))
        variants = {"verbatim": facts, "half kept": rng.sample(facts, 4),
                    "two errors": [wrong[i] if i in (1, 6) else f for i, f in enumerate(facts)]}
        others = rng.sample(sessions, PER_SOURCE)
        for kind, v in variants.items():
            text = " ".join(v)
            d = copies[kind]
            d["own_checks"] += 1
            d["own_match"] += semantic_scan(text, book(src))["matched"]
            for sid in others:
                r = semantic_scan(text, book(sid))
                d["checks"] += 1
                d["false_match"] += r["matched"]
                d["max_agree"] = max(d["max_agree"], r["agree"], r["best_set_agree"])
            mu["other_session_copies"] += len(others) * scan_plan(text)["size"]
        books.pop(src, None)
        scan_plan.cache_clear()

    mixed = {}
    for k in (2, 3):
        for order in ("concatenated", "shuffled"):
            m = mixed[f"{k} sessions, {order}"] = {"trials": 0, "sessions": 0, "legacy_matched": 0, "scan_matched": 0}
            for _ in range(n_sources // 10):
                bs = [book(secrets.token_hex(6)) for _ in range(k)]
                facts = [f for b in bs for f in b]
                if order == "shuffled":
                    rng.shuffle(facts)
                text = " ".join(facts)
                m["trials"] += 1
                for b in bs:
                    m["sessions"] += 1
                    m["legacy_matched"] += semantic_decode(symbols(text), [b])["matched"]
                    m["scan_matched"] += semantic_scan(text, b)["matched"]

    total = sum(d["checks"] for d in per_text.values()) + sum(d["checks"] for d in copies.values())
    false = sum(d["false_match"] for d in per_text.values()) + sum(d["false_match"] for d in copies.values())
    own_ok = all(d["own_match"] == d["own_checks"] for d in copies.values())
    nm = M.verdict(false, sum(mu.values()), total)
    passed = nm["pass"] and total >= (10000 if reduced else 100000) and own_ok
    meas = (f"{false} false semantic matches in {total:,} checks ({len(texts)} unrelated texts x {n_sessions:,} random sessions, "
            f"plus {n_sources:,} sessions' own copies x {PER_SOURCE} unrelated sessions x 3 variants); "
            f"own copies matched: " + ", ".join(f"{k} {d['own_match']}/{d['own_checks']}" for k, d in copies.items())
            + f"; max agreeing facts with an unrelated session: {max(d['max_agree'] for d in list(per_text.values()) + list(copies.values()))}/8; "
            f"expected mu = {nm['mu']:.3g}, P(Poisson(mu) >= {false}) = {nm['p_poisson_ge_k']:.3g}; "
            f"mixed fact sets (no pass mark), legacy decode vs scan: "
            + ", ".join(f"{k} {m['legacy_matched']}/{m['sessions']} vs {m['scan_matched']}/{m['sessions']}" for k, m in mixed.items()))
    return C.result("E11", "Semantic false matches", "P(Poisson(mu) >= k) >= 0.001 over 100,000+ null checks (A837-F1 way, exact "
                    "sizes); own copies still match", meas, passed,
                    f"semantic_scan() per session as in evidence.trace(); {round(time.time() - t0, 1)} s; reduced={reduced}",
                    per_text=per_text, other_session_copies=copies, mixed_fact_sets=mixed, null_mark=dict(nm, parts=mu),
                    checks=total, false_matches=false, reduced=reduced)


if __name__ == "__main__":
    import json
    C.fresh_lab()
    print(json.dumps(run(reduced="--reduced" in sys.argv), indent=1)[:4000])
