"""Wet Red Paint core: per-visitor marked text, canary facts, tamper-evident log.

Defense only. Everything here runs on OUR machine. Nothing is sent to, or run on,
a visitor's system. Canary facts are fictional and harmless (no real people,
companies or products).
"""
import bisect, functools, hashlib, hmac, json, math, os, random, re, threading, time

# Word pairs that read naturally either way. The keyed choice between them is the mark.
PAIRS = [
    ("big", "large"), ("quick", "fast"), ("begin", "start"), ("help", "assist"),
    ("show", "display"), ("buy", "purchase"), ("often", "frequently"), ("about", "roughly"),
    ("maybe", "perhaps"), ("enough", "sufficient"), ("simple", "basic"), ("hard", "difficult"),
    ("get", "obtain"), ("need", "require"), ("end", "finish"), ("pick", "choose"),
    ("main", "primary"), ("whole", "entire"), ("rule", "policy"), ("team", "crew"),
    ("goal", "aim"), ("clear", "plain"), ("check", "verify"), ("fix", "repair"),
    ("near", "close"), ("same", "identical"), ("also", "too"), ("record", "log"),
    ("plan", "schedule"), ("small", "little"), ("method", "approach"), ("issue", "problem"),
]
WORD2PAIR = {}
for i, (a, b) in enumerate(PAIRS):
    WORD2PAIR[a] = (i, 0)
    WORD2PAIR[b] = (i, 1)

TEMPLATES = [
    "The {main} {goal} of the {team} is to {check} each {record} before the {end} of the day.",
    "A {simple} {method} will {help} you {pick} the right {plan} {often} without a {big} {issue}.",
    "We {need} a {clear} {rule} so the {whole} {team} can {begin} work {quick} and {also} stay safe.",
    "It is {hard} to {fix} a {small} {issue} when the {same} {record} is not {near} at hand.",
    "{maybe} the {main} {plan} can {show} {about} ten steps, which is {enough} to {get} started.",
    "To {buy} time, the {team} will {check} the {whole} {plan} and {fix} what is {hard} to {show}.",
]


def _bit(key: bytes, sid: str, prev: str, pair_id: int) -> int:
    msg = f"{sid}|{prev.lower()}|{pair_id}".encode()
    return hmac.new(key, msg, hashlib.sha256).digest()[0] & 1


def painted_paragraph(key: bytes, sid: str, seed: str, n_sentences: int = 5) -> str:
    """Deterministic decoy text for page `seed`, marked for visitor session `sid`."""
    rng = random.Random(seed)
    out = []
    for _ in range(n_sentences):
        tpl = rng.choice(TEMPLATES)
        words, prev = [], ""
        for token in re.split(r"(\{\w+\})", tpl):
            m = re.fullmatch(r"\{(\w+)\}", token)
            if m:
                pid, _ = WORD2PAIR[m.group(1).lower()]
                w = PAIRS[pid][_bit(key, sid, prev, pid)]
                words.append(w)
                prev = w
            else:
                words.append(token)
                tail = re.findall(r"[A-Za-z]+", token)
                if tail:
                    prev = tail[-1]
        s = "".join(words)
        out.append(s[0].upper() + s[1:])
    return " ".join(out)


ALPHA = 0.5 * math.erfc(5 / math.sqrt(2))  # one-sided chance of z >= 5: about 1 in 3.5 million (the MATCH bar)
# Two tests share that one false-alarm budget (Bonferroni). The whole-text rule (z >= 5 AND 90% agreement) has an
# exact worst-case size of 1.14e-7 (at 36 slots), under ALPHA/2; the sentence test is held to ALPHA/2 = 1.43e-7.
SEG_ALPHA = ALPHA / 2
SEG_MIN_SLOTS = 2   # a sentence needs 2+ mark slots to count in the sentence test (fixed before the A771 eval run)
SEG_EXACT_MAX = 18  # linked sentence clusters up to this size get an exact null; bigger ones use a disjoint split
_SENT_END = re.compile(r"(?<=[.!?])\s+")


def _conv(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, pa in enumerate(a):
        if pa:
            for j, pb in enumerate(b):
                if pb:
                    out[i + j] += pa * pb
    return out


def _cluster_dist_exact(groups, slots):
    """Exact chance distribution of W (slots inside fully-agreeing sentences) for one cluster of sentences that
    share slots, for a session unrelated to the text. Inclusion-exclusion over every subset of the cluster, in
    exact integers. A slot position (prev word, pair) can appear with both words; exactly one of the two then
    agrees with any session, so a subset holding both can never be all-agreeing."""
    n = len(groups)
    keys = sorted(set().union(*groups))
    kid = {k: i for i, k in enumerate(keys)}
    masks = [sum(1 << kid[k] for k in g) for g in groups]
    wts = [len(g) for g in groups]
    pos = {}
    for k in keys:
        pos.setdefault(slots[k][:2], []).append(kid[k])
    pairs = [(1 << a) | (1 << b) for a, b in (v for v in pos.values() if len(v) == 2)]
    N = len(keys)
    size = 1 << n
    U, G, Wt = [0] * size, [0] * size, [0] * size
    G[0] = 1 << N
    for S in range(1, size):
        low = S & -S
        i, R = low.bit_length() - 1, S ^ low
        U[S], Wt[S] = U[R] | masks[i], Wt[R] + wts[i]
        G[S] = 0 if any(U[S] & pm == pm for pm in pairs) else 1 << (N - bin(U[S]).count("1"))
    for i in range(n):  # superset Moebius: G[T] becomes 2^N * P(exactly the sentences in T agree)
        bit = 1 << i
        for S in range(size):
            if not S & bit:
                G[S] -= G[S | bit]
    dist = [0.0] * (sum(wts) + 1)
    den = 1 << N
    for T in range(size):
        if G[T]:
            dist[Wt[T]] += G[T] / den
    return dist


@functools.lru_cache(maxsize=512)
def _parse(text: str):
    """Key-independent structure of a text: its unique mark slots, the scored sentences, and the exact chance
    tail P(W >= w) for a session unrelated to the text. Cached, so checking many sessions costs one parse."""
    bounds = [m.end() for m in _SENT_END.finditer(text)]
    toks = list(re.finditer(r"[A-Za-z]+", text))
    slots, idx, sent_keys = [], {}, {}
    for i, m in enumerate(toks):
        t = m.group(0)
        lw = t.lower()
        if lw in WORD2PAIR:
            pid, choice = WORD2PAIR[lw]
            # painted_paragraph() marks a sentence-initial slot with prev="" (and capitalizes it), so a capitalized
            # pair word has an empty context. Using the preceding word here broke shuffled/trimmed copies.
            prev = "" if (i == 0 or t[0].isupper()) else toks[i - 1].group(0).lower()
            k = (prev, pid, choice)
            if k not in idx:  # repeated phrases are one piece of evidence, not many
                idx[k] = len(slots)
                slots.append(k)
            sent_keys.setdefault(bisect.bisect_right(bounds, m.start()), set()).add(idx[k])
    sents, seen = [], set()  # identical sentences count once
    for s in sorted(sent_keys):
        fs = frozenset(sent_keys[s])
        if len(fs) >= SEG_MIN_SLOTS and fs not in seen:
            seen.add(fs)
            sents.append(fs)
    # Sentences that share a slot position are linked; each linked cluster is scored as one unit.
    parent = list(range(len(sents)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    owner = {}
    for g, fs in enumerate(sents):
        for k in fs:
            p = slots[k][:2]
            if p in owner:
                parent[find(g)] = find(owner[p])
            else:
                owner[p] = g
    clusters = {}
    for g in range(len(sents)):
        clusters.setdefault(find(g), []).append(g)
    groups, dist, exact, split = [], [1.0], 0, 0
    for members in clusters.values():
        gs = [sents[g] for g in members]
        if len(gs) <= SEG_EXACT_MAX:
            exact += 1
            groups += gs
            cd = _cluster_dist_exact(gs, slots)
        else:  # too big to enumerate: give each slot position to one sentence only (largest first); then exact DP
            split += 1
            taken, cd = set(), [1.0]
            for fs in sorted(gs, key=len, reverse=True):
                new = [k for k in fs if slots[k][:2] not in taken]
                taken.update(slots[k][:2] for k in fs)
                if len(new) >= SEG_MIN_SLOTS:
                    groups.append(frozenset(new))
                    q = 0.5 ** len(new)
                    cd = _conv(cd, [1 - q] + [0.0] * (len(new) - 1) + [q])
        dist = _conv(dist, cd)
    tail = [0.0] * (len(dist) + 1)
    for w in range(len(dist) - 1, -1, -1):
        tail[w] = tail[w + 1] + dist[w]
    return tuple(slots), tuple(groups), tuple(tail), {"sentences_scored": len(groups), "exact_clusters": exact,
                                                    "split_clusters": split}


def detect(key: bytes, sid: str, text: str):
    """Does `text` carry session `sid`'s mark? Two tests under one false-alarm budget (ALPHA, about 1 in 3.5M).
    1. Whole text (the original rule, unchanged): z >= 5 and 90%+ of unique pair-word choices agree with sid's key.
    2. Sentence test (A771), for a copy diluted by other text: a sentence 'agrees' if every mark slot in it agrees.
       W = slots inside agreeing sentences. MATCH if the exact chance of W this high for an unrelated session is
       <= SEG_ALPHA. Every sentence is scored at once; no window is chosen after looking, so this is one test."""
    slots, groups, tail, info = _parse(text)
    bits = [int(_bit(key, sid, prev, pid) == choice) for prev, pid, choice in slots]
    n, hits = len(slots), sum(bits)
    z = (hits - n / 2) / math.sqrt(n / 4) if n else 0.0
    whole = z >= 5 and hits >= 0.9 * n
    w_obs = sum(len(g) for g in groups if all(bits[i] for i in g))
    seg_p = tail[w_obs]
    seg = seg_p <= SEG_ALPHA
    verdict = "MATCH" if (whole or seg) else "no match"
    return {"session": sid, "unique_slots": n, "agree": hits, "z": round(z, 2), "verdict": verdict,
            "by": "whole" if whole else ("sentences" if seg else None), "seg_slots": w_obs,
            "seg_p": float(f"{seg_p:.3g}"), **info}


def canary_fact(key: bytes, sid: str) -> str:
    """A fictional, harmless, unique detail. If it ever shows up elsewhere, it came from this session."""
    h = hmac.new(key, f"fact|{sid}".encode(), hashlib.sha256).hexdigest()
    town = ["Larkmoor", "Fenwick Bay", "Oxhollow", "Brindle Point"][int(h[0], 16) % 4]
    return f"The {town} archive lists ledger number {int(h[1:7], 16) % 900000 + 100000}."


def canary_key(key: bytes, sid: str) -> str:
    """A fake API key unique to this session. It unlocks nothing; using it on OUR api raises an alert."""
    return "rpk_live_" + hmac.new(key, f"key|{sid}".encode(), hashlib.sha256).hexdigest()[:32]


class ChainLog:
    """Append-only JSONL where each row carries the hash of the row before it.
    Editing or deleting any row breaks every hash after it.
    A small head file (<log>.head: row count + last hash) is rewritten on every append, so deleting the
    LAST rows or appending a well-formed forged row is caught too. An attacker who can rewrite both files
    still wins; the real fix for that is an off-box anchor (a timestamp service)."""

    def __init__(self, path):
        self.path = path
        self.head_path = path + ".head"
        self._lock = threading.Lock()  # the server is multi-threaded; two appends must not share a prev hash
        self._last, self._n = None, 0

    def _scan(self):
        last, n = "0" * 64, 0
        if os.path.exists(self.path):
            with open(self.path) as f:
                for line in f:
                    if line.strip():
                        last, n = json.loads(line)["hash"], n + 1
        return last, n

    def _last_hash(self):
        return self._scan()[0]

    def append(self, event: dict):
        with self._lock:
            if self._last is None:
                self._last, self._n = self._scan()
            row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **event, "prev": self._last}
            row["hash"] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
            with open(self.path, "a") as f:
                f.write(json.dumps(row, sort_keys=True) + "\n")
            self._last, self._n = row["hash"], self._n + 1
            tmp = self.head_path + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"n": self._n, "hash": self._last}, f)
            os.replace(tmp, self.head_path)
            return row

    def verify(self):
        prev, n = "0" * 64, 0
        try:
            with open(self.path) as f:
                for line in f:
                    if not line.strip():
                        continue
                    n += 1
                    row = json.loads(line)
                    h = row.pop("hash")
                    if row["prev"] != prev or hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest() != h:
                        return False, n
                    prev = h
        except (ValueError, KeyError, TypeError):  # garbage line, missing hash/prev field
            return False, n
        if os.path.exists(self.head_path):
            try:
                head = json.load(open(self.head_path))
            except ValueError:
                return False, n
            if head.get("n") != n or head.get("hash") != prev:
                return False, n
        return True, n
