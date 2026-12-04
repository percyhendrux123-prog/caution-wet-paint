"""E4 calibrated pass mark (decision A837-F1, adopted from the commit that adds this file).

E4 checks texts against sessions that never saw them. Each such "null check" has a small, exactly known chance of a
false MATCH. Pooled over the run, the expected false-MATCH count is

    mu = sum over checked texts of  checks x (seg_size + whole_size + window sizes)

  seg_size   = shipped tail[w*], w* = the smallest W whose tail is <= the sentence budget (0 if none): the sentence
               test's size. The budget is SEG_ALPHA, or SEG_ALPHA_WINDOWED when the text has sliding windows (A846).
  windows    = (A846) the same size for each sliding window's tail at WIN_ALPHA / number of windows.
  whole_size = exact null size of the whole-text rule (z >= 5 and 90% agreement); a slot position seen with both
               words of its pair contributes exactly one agree.

E4 passes its null part iff P(Poisson(mu) >= k) >= 0.001, where k is the observed false-MATCH count. The tail's
exactness is not sampled here; it is a hard unit test (test_e4_tail_exactness.py)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paint

P_FLOOR = 0.001  # pass iff P(Poisson(mu) >= k) >= P_FLOOR


def seg_size(tail, alpha=None):
    alpha = paint.SEG_ALPHA if alpha is None else alpha
    ws = [w for w, t in enumerate(tail) if t <= alpha]
    return tail[ws[0]] if ws else 0.0


def whole_size(slots):
    n = len(slots)
    if not n:
        return 0.0
    posc = {}
    for prev, pid, _ in slots:
        posc[(prev, pid)] = posc.get((prev, pid), 0) + 1
    m = sum(1 for v in posc.values() if v == 2)  # complementary pairs: exactly one of the two agrees
    free = n - 2 * m
    need = max(math.ceil(n / 2 + 5 * math.sqrt(n / 4) - 1e-12), math.ceil(0.9 * n - 1e-12))
    return sum(math.comb(free, j) for j in range(max(0, need - m), free + 1)) / 2 ** free


def text_size(text):
    """Exact chance that one null check of `text` returns MATCH (whole-text rule + sentence test + every sliding
    window, Bonferroni)."""
    slots, _, tail, _ = paint._parse(text)
    wins = paint._windows(text)
    if not wins:
        return seg_size(tail) + whole_size(slots)
    per = paint.WIN_ALPHA / len(wins)
    return (seg_size(tail, paint.SEG_ALPHA_WINDOWED) + whole_size(slots)
            + sum(seg_size(wt, per) for _, _, wt in wins))


def poisson_sf(k, mu):
    """P(Poisson(mu) >= k), summed from the tail so it stays accurate for tiny mu."""
    if k <= 0:
        return 1.0
    if mu <= 0:
        return 0.0
    term = math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1))
    total, i = 0.0, k
    while True:
        total += term
        i += 1
        term *= mu / i
        if term < total * 1e-17 and i > mu:
            return min(1.0, total)


def poisson_upper95(k):
    """Exact one-sided 95% upper bound on a Poisson mean after observing k (Garwood): P(Poisson(lam) <= k) = 0.05."""
    lo, hi = 0.0, 10.0 + 4 * k
    for _ in range(200):
        mid = (lo + hi) / 2
        if 1.0 - poisson_sf(k + 1, mid) > 0.05:
            lo = mid
        else:
            hi = mid
    return hi


def critical_k(mu):
    """Smallest count that fails the mark."""
    k = 0
    while poisson_sf(k, mu) >= P_FLOOR:
        k += 1
    return k


def verdict(k, mu, checks):
    """Receipt fields for the pooled null checks."""
    p = poisson_sf(k, mu)
    kc = critical_k(mu)
    return {"k": k, "mu": mu, "null_checks": checks, "p_poisson_ge_k": p, "p_floor": P_FLOOR, "pass": p >= P_FLOOR,
            "run_false_fail_chance": 1 - math.exp(-mu),  # chance of >= 1 false MATCH in a clean run
            "fail_at_k": kc, "false_fail_chance_this_mark": poisson_sf(kc, mu),
            "rate_upper95_per_check": poisson_upper95(k) / checks if checks else None}


class Pool:
    """Accumulates k and mu over every null check of the run."""

    def __init__(self, size=None):
        """size(text): exact per-check null size; the word channel's text_size by default (A851: claims_size)."""
        self.k, self.mu, self.checks, self.parts = 0, 0.0, 0, {}
        self.size = size or text_size

    def add(self, part, text, checks, false):
        if checks <= 0:
            return
        m = checks * self.size(text)
        self.k += false
        self.mu += m
        self.checks += checks
        p = self.parts.setdefault(part, {"checks": 0, "false_MATCH": 0, "mu": 0.0})
        p["checks"] += checks
        p["false_MATCH"] += false
        p["mu"] += m

    def result(self):
        return dict(verdict(self.k, self.mu, self.checks), parts=self.parts)
