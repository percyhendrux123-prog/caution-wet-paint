"""A851 unit gates: claim channel exactness, recognizer isolation, page composition, trace integration."""
import hashlib
import itertools
import math
import os
import random
import re
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import claims as CL
import paint
import semantic

KEY = hashlib.sha256(b"A851 unit key").digest()


def text_of(pairs):
    """A text stating claim (g, a) for each pair, in that order."""
    return " ".join(CL.POOL[g][1][a][0] for g, a in pairs)


class Recognizers(unittest.TestCase):
    def test_each_claim_reads_as_itself_only(self):
        for g, (_, alts) in enumerate(CL.POOL):
            for a, (claim, _) in enumerate(alts):
                seen, _ = CL.claim_reading(claim)
                self.assertEqual([set(s) for s in seen], [{a} if h == g else set() for h in range(CL.GROUPS)], claim)

    def test_claims_touch_no_other_channel(self):
        """No pair word, no syntactic site, no fictional fact pattern: the old channels read claims as nothing."""
        for _, alts in CL.POOL:
            for claim, _ in alts:
                self.assertFalse([w for w in re.findall(r"[A-Za-z]+", claim) if w.lower() in paint.WORD2PAIR], claim)
                self.assertEqual(paint.syntactic_slots(claim), [], claim)
                self.assertFalse(any(semantic.symbol_sets(claim)), claim)
                self.assertFalse(re.search(r"\d", claim), claim)

    def test_painted_prose_and_facts_read_as_no_claim(self):
        for i in range(20):
            sid = f"s{i}"
            t = paint.painted_paragraph(KEY, sid, f"/archive/{i}", 12) + " " + " ".join(paint.semantic_facts(KEY, sid))
            t += " " + paint.canary_fact(KEY, sid)
            self.assertFalse(any(CL.claim_reading(t)[0]), t)


class Painting(unittest.TestCase):
    def test_page_shows_one_half_in_session_order(self):
        for depth in range(1, 7):
            sents = CL.claim_sentences(KEY, "abc", depth)
            half = (depth - 1) % 2
            order = CL.claim_order(KEY, "abc", half)
            choice = CL.claim_choice(KEY, "abc")
            self.assertEqual(sents, tuple(CL.POOL[g][1][choice[g]][0] for g in order))
            self.assertEqual(sorted(order), list(range(8 * half, 8 * half + 8)))

    def test_keyed_draws_are_uniform(self):
        n = 12000
        cc, oc = Counter(), Counter()
        for i in range(n):
            ch = CL.claim_choice(KEY, f"u{i}")
            cc.update((g, a) for g, a in enumerate(ch))
            oc.update(enumerate(CL.claim_order(KEY, f"u{i}", 0)))
        for g in range(16):
            for a in range(4):
                self.assertLess(abs(cc[(g, a)] - n / 4), 5 * math.sqrt(n * 3 / 16))
        for pos in range(8):
            for g in range(8):
                self.assertLess(abs(oc[(pos, g)] - n / 8), 5 * math.sqrt(n * 7 / 64))

    def test_maze_page_carries_claims(self):
        import beartrap
        with open(os.path.join(ROOT, "beartrap.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn("claim_sentences(key, sid, depth)", src)
        self.assertTrue(hasattr(beartrap, "claim_sentences"))


class Exactness(unittest.TestCase):
    """The shipped null laws equal brute-force enumeration over every candidate, so the channel's size is exact."""

    def test_mahonian_matches_enumeration(self):
        for m in range(1, 9):
            got = Counter(sum(p[i] < p[j] for i in range(m) for j in range(i + 1, m))
                          for p in itertools.permutations(range(m)))
            self.assertEqual(list(CL.mahonian(m)), [got[k] for k in range(m * (m - 1) // 2 + 1)])

    def test_set_law_matches_enumeration(self):
        sets = [frozenset({0}), frozenset({1, 2}), frozenset({0, 1, 3}), frozenset({2}), frozenset({3, 0}),
                frozenset({1})]
        law = CL._poibin([len(s) / 4 for s in sets])
        got = Counter(sum(c in s for c, s in zip(ch, sets)) for ch in itertools.product(range(4), repeat=len(sets)))
        for k, p in enumerate(law):
            self.assertAlmostEqual(p, got[k] / 4 ** len(sets), places=14)

    def _brute(self, text, half_topics):
        """Every candidate: all choices on observed topics x all orders of each half's observed topics."""
        plan = CL.claim_plan(text)
        obs = plan["obs"]
        halves = dict(plan["halves"])
        dist = Counter()
        perms = {h: list(itertools.permutations(halves[h])) for h in halves}
        for ch in itertools.product(range(4), repeat=len(obs)):
            choice = [0] * 16
            for g, c in zip(obs, ch):
                choice[g] = c
            for combo in itertools.product(*(perms[h] for h in sorted(perms))):
                orders = {h: tuple(combo[i]) + tuple(g for g in range(8 * h, 8 * h + 8) if g not in combo[i])
                          for i, h in enumerate(sorted(perms))}
                for h in (0, 1):
                    orders.setdefault(h, tuple(range(8 * h, 8 * h + 8)))
                r = CL.evaluate(plan, tuple(choice), orders)
                dist[r["fisher_t"]] += 1
        total = sum(dist.values())
        return plan, {t: c / total for t, c in dist.items()}

    def test_fisher_law_and_p_match_enumeration(self):
        # 3 topics of half 0 (one with two claims), 3 topics of half 1: 4^6 choices x 3! x 3! orders
        text = text_of([(2, 1), (5, 0), (5, 2), (7, 2), (12, 1), (9, 0), (15, 3)])
        plan, brute = self._brute(text, None)
        law = {}
        for t, q in plan["law"].items():
            law[round(t, 3)] = law.get(round(t, 3), 0.0) + q
        self.assertEqual(set(law), set(brute))
        for t in brute:
            self.assertAlmostEqual(law[t], brute[t], places=12)
        # p reported for any candidate equals the enumerated tail at its statistic
        for t in brute:
            tail = sum(q for u, q in brute.items() if u >= t - 1e-9)
            plaw = sum(q for u, q in plan["law"].items() if round(u, 3) >= t - 1e-9)
            self.assertAlmostEqual(tail, plaw, places=12)

    def test_size_is_the_tail_at_the_threshold(self):
        rng = random.Random(5)
        for _ in range(30):
            pairs = [(g, rng.randrange(4)) for g in rng.sample(range(16), rng.randint(3, 16))]
            if rng.random() < 0.3:
                pairs += [(g, rng.randrange(4)) for g in rng.sample(range(16), 4)]
            plan = CL.claim_plan(text_of(pairs))
            passing = sum(q for t, q in plan["law"].items()
                          if sum(r for u, r in plan["law"].items() if u >= t - 1e-9) <= CL.CLAIM_ALPHA)
            self.assertAlmostEqual(plan["size"], passing, delta=1e-15)
            self.assertLessEqual(plan["size"], CL.CLAIM_ALPHA)

    def test_all_claims_or_none_never_match(self):
        everything = text_of([(g, a) for g in range(16) for a in range(4)])
        plan = CL.claim_plan(everything)  # every claim of a topic present: the set says nothing, only order is left
        self.assertEqual([n for n, _, _ in plan["laws"]], ["order0", "order1"])
        self.assertLessEqual(plan["size"], CL.CLAIM_ALPHA)
        self.assertEqual(CL.claims_detect(KEY, "x", "nothing here")["verdict"], "no match")


class Tracing(unittest.TestCase):
    def test_own_page_matches_and_strangers_do_not(self):
        t = " ".join(CL.claim_sentences(KEY, "own", 1))
        self.assertEqual(CL.claims_detect(KEY, "own", t)["verdict"], "MATCH")
        self.assertFalse(any(CL.claims_detect(KEY, f"z{i}", t)["verdict"] == "MATCH" for i in range(2000)))

    def test_fact_strip_shape_still_traces(self):
        """The shape a fact-strip rewrite leaves: bullet list of the true claims, numbers and fiction gone."""
        lines = [f"- {s}" for d in (1, 2) for s in CL.claim_sentences(KEY, "own", d)]
        self.assertEqual(CL.claims_detect(KEY, "own", "\n".join(lines))["verdict"], "MATCH")

    def test_alphabetized_claims_lose_order_but_set_alone_is_reported(self):
        lines = sorted(s for d in (1, 2) for s in CL.claim_sentences(KEY, "own", d))
        r = CL.claims_detect(KEY, "own", " ".join(lines))
        self.assertEqual(r["set_hits"], 16)
        self.assertEqual(r["verdict"], "MATCH")  # 16/16 topics at 1/4 each: 2.3e-10 alone


if __name__ == "__main__":
    unittest.main()
