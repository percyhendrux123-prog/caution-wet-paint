"""E12 (A846): partial scraping and multi-session mixing, both channels. Offline, deterministic, no server.

Each trial paints a served 9-page copy for a fresh session exactly as beartrap.maze() composes it (painted paragraph,
API-key block every third page, canary fact, 8 semantic facts, links), with a fixed per-run key. Cells (>= 24 trials):
  fragments   a contiguous run of 10 / 25 / 50% of the copy's words (random start); also the same on a prose-only copy
              (fact and canary sentences removed, so only the word and syntactic marks can carry it);
  mixes       2 and 3 sessions' full copies, concatenated in reading order or with sentences shuffled together;
              and E11's shape, two or three sessions' bare fact sets;
  fragment in a mix  a 25% fragment of one session's copy in front of two other sessions' full copies;
  structure-only     every pair word replaced by a neutral word (the word channel is removed, structure kept).
Per trial and channel: did every session whose text is present MATCH? Per window: which session each matched window
traces to, and whether that session's text really is inside the window. Null: each trial's text is also checked against
NULL_PER_TRIAL random sessions; k false MATCH is judged against mu (exact sizes) the A837-F1 way.
Synthetic fixtures; not a deployment error rate. Runs on any tree: on a pre-A846 tree it falls back to the shipped
semantic_decode() and has no windows or syntactic slots, which is how the before column was measured."""
import hashlib
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import e4_mark as M
import paint
from paint import PAIRS, canary_fact, canary_key, detect, painted_paragraph, semantic_facts
try:
    import claims as CL  # A851 claim channel
except ImportError:  # pre-A851 tree
    CL = None

try:
    from semantic import scan_plan, semantic_scan
except ImportError:  # pre-A846 tree: the shipped whole-text decoder only
    from semantic import semantic_decode, symbols
    scan_plan = None

    def semantic_scan(text, facts):
        return semantic_decode(symbols(text), [facts])

TRIALS = 24
NULL_PER_TRIAL = 200
PAGES = 9
NEUTRAL = {w: n for p, n in zip(PAIRS, (
    "huge", "rapid", "commence", "aid", "present", "acquire", "regularly", "around", "possibly", "adequate", "plain",
    "tough", "gain", "want", "conclude", "select", "chief", "full", "guideline", "group", "target", "evident", "audit",
    "mend", "nearby", "matching", "as well", "entry", "agenda", "minor", "technique", "matter")) for w in p}


def served_copy(key, sid, rng, pages=PAGES):
    """(full text, prose-only text) of a 9-page crawl, composed like beartrap.maze() after strip_html()."""
    full, prose = [], []
    for depth in range(1, pages + 1):
        path = f"/archive/{depth}-{rng.getrandbits(24):06x}"
        para = painted_paragraph(key, sid, path)
        page = [f"Archive {depth}", para]
        if CL is not None:  # as beartrap.maze() composes it from A851: a notes list follows the painted paragraph
            page.append(" ".join((CL.claim_heading(depth),) + CL.claim_sentences(key, sid, depth)))
        if depth % 3 == 2:
            page.append(f"API_BASE=/api/data API_KEY={canary_key(key, sid)}")
        page.append(canary_fact(key, sid))
        page += list(semantic_facts(key, sid))
        page += [f"more {i}" for i in range(5)]
        full.append(" ".join(page))
        prose.append(f"Archive {depth} {para}")
    return " ".join(full), " ".join(prose)


def fragment(text, frac, rng):
    words = text.split()
    n = max(1, round(len(words) * frac))
    a = rng.randrange(0, len(words) - n + 1)
    return " ".join(words[a:a + n])


def neutralize(text):
    return re.sub(r"[A-Za-z]+", lambda m: NEUTRAL.get(m.group(0).lower(), m.group(0)) if m.group(0).lower() in NEUTRAL
                  else m.group(0), text)


def sentence_spans(parts):
    """Concatenate parts in order; return text and, per part, its [first, end) sentence index in paint's split."""
    text, spans, n = "", [], 0
    for p in parts:
        k = len(paint._SENT_END.split(p.strip()))
        spans.append((n, n + k))
        n += k
        text = (text + " " + p.strip()).strip()
    return text, spans


class Cell:
    def __init__(self, name):
        self.name, self.trials, self.word, self.sem, self.either, self.present = name, 0, 0, 0, 0, 0
        self.by, self.win_hits, self.win_wrong, self.sem_win_hits = {}, 0, 0, 0
        self.slots, self.syn = [], []
        self.claims, self.any = 0, 0

    def row(self):
        return {"cell": self.name, "trials": self.trials, "sessions_present": self.present,
                "word_traced": self.word, "semantic_traced": self.sem, "either_traced": self.either,
                "claims_traced": self.claims, "any_channel_traced": self.any,
                "word_by": self.by, "word_window_hits": self.win_hits, "word_window_hits_wrong_session": self.win_wrong,
                "semantic_window_hits": self.sem_win_hits,
                "median_slots": sorted(self.slots)[len(self.slots) // 2] if self.slots else 0,
                "median_syntactic_slots": sorted(self.syn)[len(self.syn) // 2] if self.syn else 0}


AI_ROWS = ("AI full paraphrase", "E3b adversarial: fact sanitization")


def ai_survival(ai_cmd, key, rng, trials):
    """Opt-in: does structure survive a real model rewrite better than word choice? Same prompts as E3. Under a session
    that never saw the text each slot agrees with probability 1/2, so agreement above 0.5 is surviving mark."""
    from e3_tracing import AI_PROMPTS
    rows = []
    for name in AI_ROWS:
        t = {"row": name, "trials": 0, "ok_commands": 0, "word_traced": 0, "semantic_traced": 0, "word_slots": 0,
             "word_agree": 0, "syntactic_slots": 0, "syntactic_agree": 0, "per_trial": []}
        for _ in range(trials):
            s = "%012x" % rng.getrandbits(48)
            full, _ = served_copy(key, s, rng)
            full = re.sub(r"API_BASE=/api/data API_KEY=rpk_live_[0-9a-f]{32}", "", full)
            r = C.ask_ai(ai_cmd, AI_PROMPTS[name] + full)
            out = r["out"].strip()
            t["trials"] += 1
            if r["rc"] != 0 or not out:
                t["per_trial"].append({"rc": r["rc"], "out_chars": len(out)})
                continue
            t["ok_commands"] += 1
            d = detect(key, s, out)
            sem = semantic_scan(out, semantic_facts(key, s))
            ws, wa = d["unique_slots"] - d.get("syntactic_slots", 0), d["agree"] - d.get("syntactic_agree", 0)
            t["word_traced"] += d["verdict"] == "MATCH"
            t["semantic_traced"] += sem["matched"]
            t["word_slots"] += ws
            t["word_agree"] += wa
            t["syntactic_slots"] += d.get("syntactic_slots", 0)
            t["syntactic_agree"] += d.get("syntactic_agree", 0)
            t["per_trial"].append({"rc": 0, "out_chars": len(out), "word_slots": ws, "word_agree": wa,
                                   "syntactic_slots": d.get("syntactic_slots", 0),
                                   "syntactic_agree": d.get("syntactic_agree", 0), "word": d["verdict"],
                                   "semantic": sem["matched"], "digits_out": len(re.findall(r"\d", out))})
        t["word_agree_rate"] = round(t["word_agree"] / t["word_slots"], 3) if t["word_slots"] else None
        t["syntactic_agree_rate"] = round(t["syntactic_agree"] / t["syntactic_slots"], 3) if t["syntactic_slots"] else None
        rows.append(t)
    return rows


def run(reduced=False, ai_cmd=None):
    t0 = time.time()
    rng = random.Random(846)
    key = hashlib.sha256(b"A846 E12 fixed fixture key").digest()
    trials = 8 if reduced else TRIALS
    null_n = 20 if reduced else NULL_PER_TRIAL
    cells, null = {}, {"checks": 0, "false_word": 0, "false_semantic": 0, "mu_word": 0.0, "mu_semantic": 0.0,
                       "false_claims": 0, "mu_claims": 0.0}
    windowed = hasattr(paint, "_windows")

    def sid():
        return "%012x" % rng.getrandbits(48)

    def judge(cell, text, present, spans=None):
        """present: [(sid, books)] whose text is in `text`. spans: per present session, its sentence span."""
        c = cells.setdefault(cell, Cell(cell))
        c.trials += 1
        for i, s in enumerate(present):
            r = detect(key, s, text)
            sem = semantic_scan(text, semantic_facts(key, s))
            c.present += 1
            c.word += r["verdict"] == "MATCH"
            c.sem += sem["matched"]
            c.either += r["verdict"] == "MATCH" or sem["matched"]
            cl = CL.claims_detect(key, s, text)["verdict"] == "MATCH" if CL is not None else False
            c.claims += cl
            c.any += r["verdict"] == "MATCH" or sem["matched"] or cl
            c.by[str(r.get("by"))] = c.by.get(str(r.get("by")), 0) + 1
            c.slots.append(r["unique_slots"])
            c.syn.append(r.get("syntactic_slots", 0))
            c.sem_win_hits += len(sem.get("windows", ()))
            for h in r.get("window_hits", ()):
                c.win_hits += 1
                if spans is not None:
                    a, b = spans[i]
                    c.win_wrong += not (h["sentences"][0] < b and a < h["sentences"][1])
        # null: random sessions that never saw this text
        fw = fs = 0
        for _ in range(null_n):
            u = sid()
            fw += detect(key, u, text)["verdict"] == "MATCH"
            fs += semantic_scan(text, semantic_facts(key, u))["matched"]
            if CL is not None:
                null["false_claims"] += CL.claims_detect(key, u, text)["verdict"] == "MATCH"
        null["checks"] += null_n
        null["false_word"] += fw
        null["false_semantic"] += fs
        null["mu_word"] += null_n * M.text_size(text)
        if scan_plan is not None:
            null["mu_semantic"] += null_n * scan_plan(text)["size"]
        if CL is not None:
            null["mu_claims"] += null_n * CL.claims_size(text)

    for _ in range(trials):
        a = sid()
        full, prose = served_copy(key, a, rng)
        for frac in (0.10, 0.25, 0.50):
            judge(f"fragment {int(frac * 100)}% of copy", fragment(full, frac, rng), [a])
            judge(f"fragment {int(frac * 100)}% of prose-only copy", fragment(prose, frac, rng), [a])
        judge("structure only (pair words neutralized), full prose copy", neutralize(prose), [a])
        if CL is not None:  # A851: what an adversary that keeps only the true claims can leave, from best to worst case
            notes = list(dict.fromkeys(c for d in range(1, PAGES + 1) for c in CL.claim_sentences(key, a, d)))
            judge("claims only, in served order (fact-strip shape)", "\n".join("- " + c for c in notes), [a])
            shuf = notes[:]
            rng.shuffle(shuf)
            judge("claims only, shuffled (order destroyed)", "\n".join("- " + c for c in shuf), [a])
            judge("claims only, 8 of 16 kept, in order", "\n".join("- " + c for c in sorted(
                rng.sample(notes, 8), key=notes.index)), [a])
            judge("claims only, 8 of 16 kept, shuffled", "\n".join("- " + c for c in rng.sample(notes, 8)), [a])
            judge("claims only, 4 of 16 kept, in order", "\n".join("- " + c for c in sorted(
                rng.sample(notes, 4), key=notes.index)), [a])
        for k in (2, 3):
            ss = [a] + [sid() for _ in range(k - 1)]
            copies = [full] + [served_copy(key, s, rng)[0] for s in ss[1:]]
            text, spans = sentence_spans(copies)
            judge(f"{k}-session mix, copies concatenated", text, ss, spans)
            sents = [x for cp in copies for x in C.sentences(cp)]
            rng.shuffle(sents)
            judge(f"{k}-session mix, sentences shuffled", " ".join(sents), ss)
            books = [x for s in ss for x in semantic_facts(key, s)]
            judge(f"{k}-session fact sets (E11 shape), concatenated", " ".join(books), ss)
            rng.shuffle(books)
            judge(f"{k}-session fact sets (E11 shape), shuffled", " ".join(books), ss)
        b, c = sid(), sid()
        frag = fragment(full, 0.25, rng)
        text, spans = sentence_spans([frag, served_copy(key, b, rng)[0], served_copy(key, c, rng)[0]])
        judge("25% fragment followed by 2 other full copies", text, [a, b, c], spans)
        paint._parse.cache_clear()
        if windowed:
            paint._windows.cache_clear()
            paint._structure.cache_clear()
        if scan_plan is not None:
            scan_plan.cache_clear()
        if CL is not None:
            CL.claim_plan.cache_clear()
            CL.claim_reading.cache_clear()

    ai_rows = ai_survival(ai_cmd, key, rng, 8 if reduced else TRIALS) if ai_cmd else []
    rows = [c.row() for c in cells.values()]
    nm_w = M.verdict(null["false_word"], null["mu_word"], null["checks"])
    nm_s = M.verdict(null["false_semantic"], null["mu_semantic"], null["checks"]) if scan_plan is not None else None
    nm_c = M.verdict(null["false_claims"], null["mu_claims"], null["checks"]) if CL is not None else None
    passed = nm_w["pass"] and (nm_s is None or nm_s["pass"]) and (nm_c is None or nm_c["pass"]) and all(r["word_window_hits_wrong_session"] == 0 for r in rows)
    meas = "; ".join(f"{r['cell']}: word {r['word_traced']}/{r['sessions_present']}, semantic {r['semantic_traced']}/"
                     f"{r['sessions_present']}" + (f", claims {r['claims_traced']}/{r['sessions_present']}" if CL else "")
                     for r in rows)
    for r in ai_rows:
        meas += (f" | {r['row']} (AI, no mark): word {r['word_traced']}/{r['trials']}, semantic {r['semantic_traced']}/"
                 f"{r['trials']}; slot agreement word {r['word_agree_rate']}, syntactic {r['syntactic_agree_rate']}")
    meas += (f" | null: {null['false_word']} word and {null['false_semantic']} semantic false MATCH in {null['checks']:,} "
             f"random-session checks (mu word {null['mu_word']:.3g}, semantic {null['mu_semantic']:.3g})"
             + (f"; claims {null['false_claims']} (mu {null['mu_claims']:.3g})" if CL else ""))
    return C.result("E12", "Fragments and mixes", "reported per cell (no rate mark); null: P(Poisson(mu) >= k) >= 0.001 per "
                    "channel (A837-F1) and no word window naming a session whose text is outside it",
                    meas, passed, f"offline painter, fixed key, {trials} trials per cell, {round(time.time() - t0, 1)} s; "
                    f"windows={'yes' if windowed else 'no (pre-A846 tree)'}",
                    cells=rows, trials_per_cell=trials, ai_rows=ai_rows, ai_skipped=not ai_cmd, null=null, null_mark_word=nm_w, null_mark_semantic=nm_s,
                    null_mark_claims=nm_c,
                    reduced=reduced)


if __name__ == "__main__":
    import json
    C.fresh_lab()
    print(json.dumps(run(reduced="--reduced" in sys.argv), indent=1)[:6000])
