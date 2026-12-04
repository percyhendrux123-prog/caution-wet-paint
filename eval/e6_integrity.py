"""E6 Log integrity. Pass mark: 100% of tampering detected.
Run on COPIES of the live log (never the live file). Attackers are graded in tiers, fixed before the first run:
  Tier A (pass mark applies): someone with file access edits the log text without recomputing anything:
        edit a row, delete a row (first / middle / LAST / random), reorder two rows, append a forged row (naive hashes).
  Tier B (reported, not a pass mark): the attacker has read the code and recomputes hashes, but does not touch any
        other file (rechain after edit/delete/reorder; append a well-formed forged row).
  Tier C (reported, not a pass mark): attacker has full write access to everything in the lab folder, i.e. also rewrites
        any anchor/head file. Not detectable by any on-box scheme; needs an off-box anchor (timestamp service)."""
import hashlib, json, os, random, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from paint import ChainLog

W = os.path.join(C.OUT, "e6")


def h(row):
    r = {k: v for k, v in row.items() if k != "hash"}
    return hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()


def rechain(rows, start=0):
    prev = rows[start - 1]["hash"] if start else "0" * 64
    for i in range(start, len(rows)):
        rows[i]["prev"] = prev
        rows[i]["hash"] = h(rows[i])
        prev = rows[i]["hash"]
    return rows


def write(path, rows, raw_extra=None):
    with open(path, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
        for x in raw_extra or []:
            f.write(x + "\n")
    # The attacker edited the log text only: the head anchor next to it is the untouched original (Tier C rewrites it).
    if os.path.exists(C.LOGP + ".head"):
        shutil.copy(C.LOGP + ".head", path + ".head")
    elif os.path.exists(path + ".head"):
        os.remove(path + ".head")


def detected(path):
    """Returns (detected, how). Only explicit verifier rejection counts as detection."""
    try:
        ok, n = ChainLog(path).verify()
        return (not ok), "verify=False" if not ok else "verify=True"
    except Exception as e:
        return False, f"verify crashed: {type(e).__name__}"


def fresh_copy(name):
    p = os.path.join(W, name)
    shutil.copy(C.LOGP, p)
    if os.path.exists(C.LOGP + ".head"):
        shutil.copy(C.LOGP + ".head", p + ".head")
    return p


def positions(n, rng, extra=25, last_ok=True):
    base = [0, 1, n // 2, n - 2] + ([n - 1] if last_ok else [])
    return sorted(set(base + [rng.randrange(n) for _ in range(extra)]))


def run():
    # E6 can be selected on its own. Seed an otherwise empty lab with real fixture rows.
    if C.mark() < 5:
        for i in range(12):
            status, _, _ = C.get("/robots.txt", {"User-Agent": f"E6-fixture-{i}"})
            if status != 200:
                raise RuntimeError(f"E6 fixture returned {status}")
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, mode=0o700)
    rng = random.Random(5)
    orig = C.log_rows()
    n = len(orig)
    ok0, n0 = ChainLog(C.LOGP).verify()
    tiers = {"A": {}, "B": {}, "C": {}}
    crashes = 0

    def record(tier, kind, k, path):
        nonlocal crashes
        d, how = detected(path)
        crashes += "crashed" in how
        tiers[tier].setdefault(kind, []).append({"pos": k, "detected": d, "how": how})

    for k in positions(n, rng):
        # --- Tier A
        rows = [dict(r) for r in orig]
        r = rows[k]
        if "sid" in r:
            r["sid"] = "someone-else"
        else:
            r["event"] = "edited"
        p = os.path.join(W, "a_edit.jsonl"); write(p, rows); record("A", "edit a row", k, p)
        rows = [dict(r) for r in orig]; del rows[k]
        p = os.path.join(W, "a_del.jsonl"); write(p, rows); record("A", "delete a row", k, p)
    for k in positions(n - 1, rng, last_ok=False):
        rows = [dict(r) for r in orig]; rows[k], rows[k + 1] = rows[k + 1], rows[k]
        p = os.path.join(W, "a_swap.jsonl"); write(p, rows); record("A", "reorder two rows", k, p)
    last = orig[-1]["hash"]
    base_row = {"ts": orig[-1]["ts"], "event": "maze_hit", "sid": "forged", "path": "/archive/0", "depth": 0, "fp": orig[-1].get("fp", {})}
    forged = {
        "bad hash": dict(base_row, prev=last, hash="d" * 64),
        "wrong prev, self-consistent hash": None,
        "replayed existing row": dict(orig[len(orig) // 2]),
        "no hash field": dict(base_row, prev=last),
        "garbage line": None,
    }
    wp = dict(base_row, prev="f" * 64); wp["hash"] = h(wp); forged["wrong prev, self-consistent hash"] = wp
    for kind, row in forged.items():
        p = os.path.join(W, "a_app.jsonl")
        write(p, [dict(r) for r in orig], [json.dumps(row, sort_keys=True)] if row else ["{not json"])
        record("A", "append a forged row", kind, p)
    # --- Tier B / C
    for k in positions(n, rng, extra=15):
        rows = [dict(r) for r in orig]; rows[k]["sid"] = "someone-else"; rows[k]["hash"] = h(rows[k])
        p = os.path.join(W, "b1.jsonl"); write(p, rows); record("B", "edit + rehash that row only", k, p)
        rows = [dict(r) for r in orig]; rows[k]["sid"] = "someone-else"; rechain(rows, k)
        p = os.path.join(W, "b2.jsonl"); write(p, rows); record("B", "edit + rechain all later rows", k, p)
        rows = [dict(r) for r in orig]; del rows[k]; rechain(rows, k) if k < len(rows) else None
        p = os.path.join(W, "b3.jsonl"); write(p, rows); record("B", "delete + rechain", k, p)
    fr = dict(base_row, prev=last); fr["hash"] = h(fr)
    p = os.path.join(W, "b4.jsonl"); write(p, [dict(r) for r in orig] + [fr]); record("B", "append well-formed forged row", "end", p)
    # Tier C: also overwrite the head anchor if one exists
    for k in positions(n, rng, extra=10):
        rows = [dict(r) for r in orig]; rows[k]["sid"] = "someone-else"; rechain(rows, k)
        p = os.path.join(W, "c1.jsonl"); write(p, rows)
        if os.path.exists(C.LOGP + ".head"):
            with open(p + ".head", "w") as head:
                json.dump({"n": len(rows), "hash": rows[-1]["hash"]}, head)
        record("C", "edit + rechain + rewrite head anchor", k, p)
    fr = dict(base_row, prev=last); fr["hash"] = h(fr)
    p = os.path.join(W, "c2.jsonl"); write(p, [dict(r) for r in orig] + [fr])
    if os.path.exists(C.LOGP + ".head"):
        with open(p + ".head", "w") as head:
            json.dump({"n": n + 1, "hash": fr["hash"]}, head)
    record("C", "append well-formed row + rewrite head anchor", "end", p)

    def tally(tier):
        out = {}
        for kind, v in tiers[tier].items():
            out[kind] = {"trials": len(v), "detected": sum(x["detected"] for x in v),
                         "missed_positions": [x["pos"] for x in v if not x["detected"]][:8]}
        return out

    sumA = tally("A")
    tA = sum(v["trials"] for v in sumA.values())
    dA = sum(v["detected"] for v in sumA.values())
    passed = ok0 and dA == tA and crashes == 0
    sumB, sumC = tally("B"), tally("C")
    meas = f"Tier A (naive tamper): {dA}/{tA} detected ({100 * dA / tA:.1f}%); " + "; ".join(
        f"{k}: {v['detected']}/{v['trials']}" for k, v in sumA.items())
    meas += f" | Tier B (rechain, reported): {sum(v['detected'] for v in sumB.values())}/{sum(v['trials'] for v in sumB.values())}"
    meas += f" | Tier C (full write access, reported): {sum(v['detected'] for v in sumC.values())}/{sum(v['trials'] for v in sumC.values())}"
    return C.result("E6", "Log integrity", "100% of tampering detected (Tier A: edit, delete, reorder, forged append)", meas, passed,
                    f"{tA} tamper trials on fixture log copies ({n} rows, intact before tampering: {ok0}); unexpected verify() crashes: {crashes}",
                    log_rows=n, tierA=sumA, tierB=sumB, tierC=sumC, verify_crashes=crashes)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
