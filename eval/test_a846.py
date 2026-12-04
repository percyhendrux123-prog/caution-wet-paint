"""A846 unit gates: exact semantic null sizes, sliding-window tails, the syntactic channel and the shared budget.
Deterministic: fixed seeds and keys, no network, no server."""
import itertools
import math
import os
import random
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "eval"))
import paint
import semantic as S
import e4_mark as M
from test_e4_tail_exactness import compare, synth, tail_of

KEY = bytes(range(32))


def clear():
    paint._parse.cache_clear()
    paint._windows.cache_clear()
    paint._structure.cache_clear()


class SemanticNullSize(unittest.TestCase):
    """null_size() against brute force over every codeword of a small field (p^4 of them)."""

    def check_field(self, p, cases):
        allcw = [tuple(sum(a[i] * pow(x, i, p) for i in range(4)) % p for x in S._XS)
                 for a in itertools.product(range(p), repeat=4)]
        rng = random.Random(p)
        nonzero = 0
        for _ in range(cases):
            cap = rng.choice((1, 2, 3))
            sets = tuple(frozenset(rng.sample(range(p), rng.choice((0, 1, 1, 1, 2, 3, 4)))) for _ in range(8))
            brute = sum(S.set_decode(sets, cw, cap)["matched"] for cw in allcw) / p ** 4
            self.assertEqual(S.null_size(sets, cap, p), brute, (p, cap, sets))
            nonzero += brute > 0
        self.assertGreater(nonzero, cases // 4, "too few cases with a nonzero size")

    def test_gf11(self):
        self.check_field(11, 60)

    def test_gf13(self):
        self.check_field(13, 40)

    def test_legacy_decode_unchanged_and_mix_recovered(self):
        a, b, c = (S.semantic_facts(KEY, s) for s in ("one", "two", "three"))
        mix = " ".join(a + b)
        self.assertFalse(S.semantic_decode(S.symbols(mix), [a])["matched"])  # legacy: conflicts are erasures
        for f in (a, b):
            r = S.semantic_scan(mix, f)
            self.assertTrue(r["matched"])
            self.assertEqual(r["by"], "all")
        self.assertFalse(S.semantic_scan(mix, c)["matched"])
        four = [S.semantic_facts(KEY, f"s{i}") for i in range(4)]  # four values per position: the whole-text set
        text = " ".join(x for f in four for x in f)                 # decode erases them; only windows can localize
        self.assertFalse(any(S.semantic_scan(text, f)["set_match_all"] for f in four))
        self.assertTrue(all(S.semantic_scan(text, f)["windows"] for f in four))

    def test_windows_localize(self):
        books = [S.semantic_facts(KEY, f"w{i}") for i in range(5)]
        text = " ".join(x for f in books for x in f)  # 5 sessions in reading order: whole-text sets overflow
        plan = S.scan_plan(text)
        self.assertGreater(len(plan["decodes"]), 1)
        for i, f in enumerate(books):
            r = S.semantic_scan(text, f)
            self.assertTrue(r["matched"], i)
            self.assertTrue(r["windows"])
        self.assertGreater(plan["size"], 0)
        self.assertLess(plan["size"], 1e-6)


class WindowTailExactness(unittest.TestCase):
    """Each sliding window's shipped tail against the end-to-end oracle (paint._bit patched over every assignment)."""

    def test_window_tails_exact(self):
        old = (paint.WIN_SENTS, paint.WIN_STEP)
        paint.WIN_SENTS, paint.WIN_STEP = 3, 2
        rng = random.Random(846)
        texts = windows = 0
        worst = 0.0
        try:
            while texts < 60:
                text = " ".join(synth(rng) for _ in range(2))
                clear()
                slots, _, _, _ = paint._parse(text)
                positions = sorted({s[:2] for s in slots}, key=str)
                wins = paint._windows(text)
                if not wins or len(positions) > 14:
                    continue
                texts += 1
                pidx = {q: i for i, q in enumerate(positions)}
                hist = [dict() for _ in wins]
                orig = paint._bit
                try:
                    for a in range(1 << len(positions)):
                        paint._bit = lambda key, sid, prev, pid, a=a: (a >> pidx[(prev.lower(), pid)]) & 1
                        for k, w in enumerate(paint.detect(b"k", "s", text)["window_slots"]):
                            hist[k][w] = hist[k].get(w, 0) + 1
                finally:
                    paint._bit = orig
                n = 1 << len(positions)
                for (_, _, tail), h in zip(wins, hist):
                    windows += 1
                    true = tail_of([h.get(w, 0) / n for w in range(max(h) + 1)])
                    worst = max(worst, compare(list(tail), true)[0])
        finally:
            paint.WIN_SENTS, paint.WIN_STEP = old
            clear()
        self.assertGreaterEqual(windows, 100)
        self.assertLessEqual(worst, 1e-12)


class Budget(unittest.TestCase):
    def test_split_stays_inside_alpha(self):
        whole_max = M.whole_size([("p%d" % i, 0, 0) for i in range(36)])  # worst case quoted in paint.py
        self.assertLessEqual(whole_max + paint.SEG_ALPHA, paint.ALPHA)
        self.assertLessEqual(whole_max + paint.SEG_ALPHA_WINDOWED + paint.WIN_ALPHA, paint.ALPHA)

    def test_text_size_within_alpha(self):
        rng = random.Random(7)
        for i in range(12):
            sents = [paint.painted_paragraph(KEY, "s%d" % (i % 3), f"/p/{i}/{j}") for j in range(rng.randint(1, 12))]
            text = " ".join(sents)
            clear()
            self.assertLessEqual(M.text_size(text), paint.ALPHA)
        clear()


class Syntactic(unittest.TestCase):
    def test_variants_keep_slots_and_numbers(self):
        for v in paint.VARIANTS:
            forms = [v[a][b] for a in (0, 1) for b in (0, 1)]
            slots = [sorted(re.findall(r"\{\w+\}", f)) for f in forms]
            self.assertTrue(all(s == slots[0] for s in slots), forms)  # same pair-word slots, same count

    def test_recognizers_read_every_variant(self):
        words = {w: w for p in paint.PAIRS for w in p}
        for t, v in enumerate(paint.VARIANTS):
            for a, b in itertools.product((0, 1), (0, 1)):
                s = v[a][b].format(**words)
                want = [((paint.SYN_PREV, paint.SYN_BASE + 2 * t), a), ((paint.SYN_PREV, paint.SYN_BASE + 2 * t + 1), b)]
                self.assertEqual(paint.syntactic_slots(s[0].upper() + s[1:]), want, s)
                self.assertEqual(paint.syntactic_slots("Archive 4  " + s), want, s)  # page heading glued on

    def test_painted_text_agrees_and_facts_untouched(self):
        for sid in ("alpha", "beta", "gamma"):
            text = " ".join(paint.painted_paragraph(KEY, sid, f"/archive/{i}") for i in range(6))
            clear()
            r = paint.detect(KEY, sid, text)
            self.assertEqual(r["agree"], r["unique_slots"])
            self.assertGreater(r["syntactic_slots"], 0)
            self.assertEqual(r["syntactic_agree"], r["syntactic_slots"])
            self.assertEqual(S.symbols(text), (None,) * 8)  # the decoy prose carries no fact-shaped values
        clear()

    def test_template_draw_unchanged(self):
        """The template sequence per page is the pre-A846 rng.choice(TEMPLATES) draw."""
        for seed in ("/archive/1-abc", "/archive/7-fff"):
            r1, r2 = random.Random(seed), random.Random(seed)
            self.assertEqual([r1.choice(paint.TEMPLATES) for _ in range(5)],
                             [paint.TEMPLATES[r2.choice(range(len(paint.VARIANTS)))] for _ in range(5)])


if __name__ == "__main__":
    unittest.main()
