"""A837-F1 hard sub-gate for E4: the sentence test's null tail is exact.

End-to-end oracle: patch paint._bit to every assignment of every slot position (2^P, P <= 16), run the real detect(),
tabulate seg_slots, and compare that true tail with the tail paint._parse ships. Texts are seeded and adversarial:
few word pairs (heavy collisions), duplicated sentences, and sentences repeated with the other choice of each slot.
Deterministic: fixed seeds, no keys, no network."""
import math
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "eval"))
import paint
import e4_mark as M

MAX_POSITIONS = 16
TOL = 1e-12  # relative; the oracle is exact up to float rounding of the same sums


def synth(rng):
    words = [w for p in rng.sample(paint.PAIRS, rng.randint(2, 4)) for w in p]
    fill = ["the", "a", "so"]
    sents = []
    for _ in range(rng.randint(2, 7)):
        toks = []
        for _ in range(rng.randint(2, 6)):
            if rng.random() < .4:
                toks.append(rng.choice(fill))
            toks.append(rng.choice(words))
        sents.append(" ".join(toks) + ".")
    if rng.random() < .5:
        sents.append(rng.choice(sents))  # duplicate sentence
    if rng.random() < .5:  # a sentence repeated with the other choice of every slot
        sw = {a: b for a, b in paint.PAIRS}
        sw.update({b: a for a, b in paint.PAIRS})
        sents.append(" ".join(sw.get(t.strip("."), t.strip(".")) for t in sents[0].split()) + ".")
    rng.shuffle(sents)
    return " ".join(sents)


def tail_of(dist):
    t = [0.0] * (len(dist) + 1)
    for w in range(len(dist) - 1, -1, -1):
        t[w] = t[w + 1] + dist[w]
    return t


def compare(t_impl, t_true):
    """(worst |relative error|, most negative relative error) over tail entries >= 1e-14.
    Negative means the shipped tail is smaller than the truth: anti-conservative."""
    worst, anti = 0.0, 0.0
    for w in range(max(len(t_impl), len(t_true))):
        a = t_impl[w] if w < len(t_impl) else 0.0
        b = t_true[w] if w < len(t_true) else 0.0
        if max(a, b) < 1e-14:
            continue
        rel = (a - b) / b if b else math.inf
        worst = max(worst, abs(rel))
        anti = min(anti, rel)
    return worst, anti


def e2e(text):
    """None if the text has more than MAX_POSITIONS slot positions, else (worst, anti, positions, both_choice, info)."""
    paint._parse.cache_clear()
    slots, _, tail, info = paint._parse(text)
    positions = sorted({s[:2] for s in slots}, key=str)
    if not positions or len(positions) > MAX_POSITIONS:
        return None
    pidx = {p: i for i, p in enumerate(positions)}
    hist = {}
    orig = paint._bit
    try:
        for a in range(1 << len(positions)):
            paint._bit = lambda key, sid, prev, pid, a=a: (a >> pidx[(prev.lower(), pid)]) & 1
            w = paint.detect(b"k", "s", text)["seg_slots"]
            hist[w] = hist.get(w, 0) + 1
    finally:
        paint._bit = orig
    n = 1 << len(positions)
    true = tail_of([hist.get(w, 0) / n for w in range(max(hist) + 1)])
    both = sum(1 for p in positions if sum(1 for s in slots if s[:2] == p) == 2)
    return compare(list(tail), true) + (len(positions), both, info)


def corpus(seed, n):
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        t = synth(rng)
        r = e2e(t)
        if r is not None:
            out.append((t, r))
    return out


class TailExactness(unittest.TestCase):
    N = 240

    @classmethod
    def setUpClass(cls):
        cls.rows = corpus(837, cls.N)

    def tearDown(self):
        paint._parse.cache_clear()

    def test_exact_on_adversarial_texts(self):
        both = sum(1 for _, r in self.rows if r[3] > 0)
        worst = max(r[0] for _, r in self.rows)
        self.assertGreaterEqual(len(self.rows), 200)
        self.assertGreaterEqual(both, len(self.rows) // 2, "too few texts hold both choices of a slot")
        self.assertTrue(any(r[4]["sentences_scored"] > 1 for _, r in self.rows))
        self.assertLessEqual(worst, TOL, f"shipped tail differs from the end-to-end oracle (worst rel err {worst})")

    def test_split_path_is_conservative(self):
        old = paint.SEG_EXACT_MAX
        n = split = 0
        worst_anti = 0.0
        try:
            for cap in (1, 2, 3):
                paint.SEG_EXACT_MAX = cap
                for t, _ in self.rows[:120]:
                    r = e2e(t)
                    n += 1
                    split += r[4]["split_clusters"] > 0
                    worst_anti = min(worst_anti, r[1])
        finally:
            paint.SEG_EXACT_MAX = old
            paint._parse.cache_clear()
        self.assertGreaterEqual(split, 100, "split path barely exercised")
        self.assertGreaterEqual(worst_anti, -TOL, f"split path is anti-conservative ({worst_anti})")

    def test_mutant_independent_choices_is_caught(self):
        """Teeth: a tail that treats the two choices of a slot as independent coins must fail the oracle."""
        orig = paint._cluster_dist_exact

        def mutant(groups, slots):  # give each choice its own position, so no complementary pair is seen
            return orig(groups, [(f"{prev}#{ch}", pid, ch) for prev, pid, ch in slots])
        flagged = tested = 0
        paint._cluster_dist_exact = mutant
        try:
            for t, r in self.rows:
                if r[3] == 0:
                    continue
                m = e2e(t)
                tested += 1
                flagged += m[0] > TOL
        finally:
            paint._cluster_dist_exact = orig
            paint._parse.cache_clear()
        self.assertGreaterEqual(tested, 100)
        self.assertGreaterEqual(flagged, tested // 2, f"mutant flagged in only {flagged}/{tested} texts")


class Mark(unittest.TestCase):
    def test_poisson_sf(self):
        self.assertEqual(M.poisson_sf(0, 0.3), 1.0)
        self.assertAlmostEqual(M.poisson_sf(1, 0.3), 1 - math.exp(-0.3), places=15)
        self.assertAlmostEqual(M.poisson_sf(2, 0.01), 1 - math.exp(-0.01) * 1.01, places=12)
        self.assertAlmostEqual(M.poisson_sf(3, 2.0), 1 - math.exp(-2) * 5, places=12)

    def test_upper_bound(self):
        self.assertAlmostEqual(M.poisson_upper95(0), -math.log(0.05), places=9)  # 2.9957
        self.assertAlmostEqual(M.poisson_upper95(1), 4.743865, places=5)

    def test_decision_numbers(self):
        mu = 0.0087 + 0.0049  # worst rebuilt mixed fixture + random part (A837-F1)
        self.assertTrue(M.verdict(0, mu, 268000)["pass"])
        self.assertTrue(M.verdict(1, mu, 268000)["pass"])  # the 8b7e956 count passes under the new mark
        v = M.verdict(2, mu, 268000)
        self.assertFalse(v["pass"])
        self.assertEqual(v["fail_at_k"], 2)
        self.assertLess(v["false_fail_chance_this_mark"], 1e-4)
        self.assertTrue(M.verdict(3, 2.0, 1000)["pass"])
        self.assertFalse(M.verdict(10, 2.0, 1000)["pass"])

    def test_whole_size_complementary_pairs(self):
        # 36 free slots: exact worst-case size quoted in paint.py (1.14e-7)
        slots = [("p%d" % i, 0, 0) for i in range(36)]
        self.assertAlmostEqual(M.whole_size(slots) / 1.14e-7, 1, places=2)
        # a slot seen with both words: exactly one agrees, so 20 slots incl. 10 pairs can never reach 90%
        slots = [("q%d" % i, 1, c) for i in range(10) for c in (0, 1)]
        self.assertEqual(M.whole_size(slots), 0.0)

    def test_seg_size_threshold(self):
        a = paint.SEG_ALPHA
        self.assertEqual(M.seg_size((1.0, 0.5, a * 0.9, a * 0.1, 0.0)), a * 0.9)
        self.assertEqual(M.seg_size((1.0, 0.5)), 0.0)


if __name__ == "__main__":
    unittest.main()
