"""A837 diagnostic: estimate the word-channel false MATCH rate on E4's mixed texts (no pass mark).

Rebuilds E4's mixed-text fixture exactly as e4_false_accusations.mixed_text_checks does (50 crawled attackers,
20 texts = two marked copies + neutral filler, rng seed 4), then checks N fresh random session ids per text with the
shipped paint.detect(). Records every false MATCH with its route (whole text / sentence test), seg_p and slot counts.
Usage: python3 eval/a837_e4_mixed_rate.py PER_TEXT   (server on BEARTRAP_PORT; run via C.ServerCtx below)
"""
import json, os, random, secrets, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from paint import detect, SEG_ALPHA


def main(per_text):
    C.fresh_lab()
    out = {"per_text_checks": per_text, "seg_alpha": SEG_ALPHA, "texts": []}
    with C.ServerCtx(0.02):
        key = C.mark_key()
        uas = [f"E4-att-{i}-{os.urandom(3).hex()}" for i in range(50)]
        loots, start = {}, C.mark()
        for ua in uas:
            loot, _, _ = C.crawl_loot(ua, pages=9)
            loots[ua] = " ".join(loot)
    rng = random.Random(4)
    filler = C.sentences(" ".join(t for _, t in C.corpus()[:2]))
    t0, total, matches = time.time(), 0, []
    for ti in range(20):
        a, b = rng.sample(uas, 2)
        s2 = C.sentences(loots[a]) + C.sentences(loots[b]) + filler
        rng.shuffle(s2)
        text = " ".join(s2)
        low, n_match = 1.0, 0
        for _ in range(per_text):
            sid = secrets.token_hex(6)
            r = detect(key, sid, text)
            total += 1
            low = min(low, r["seg_p"])
            if r["verdict"] == "MATCH":
                n_match += 1
                matches.append({"text": ti, "by": r["by"], "seg_p": r["seg_p"], "seg_slots": r["seg_slots"],
                                "z": r["z"], "agree": r["agree"], "unique_slots": r["unique_slots"]})
        out["texts"].append({"text": ti, "checks": per_text, "false_match": n_match, "lowest_seg_p": low,
                             "unique_slots": r["unique_slots"]})
        print(f"text {ti}: {n_match} false MATCH in {per_text}, lowest seg_p {low:.3g}", flush=True)
    out.update(total_checks=total, false_matches=len(matches), matches=matches, secs=round(time.time() - t0, 1),
               expected_at_alpha=round(total * SEG_ALPHA, 4))
    print(json.dumps({k: v for k, v in out.items() if k != "texts"}, indent=1))
    return out


if __name__ == "__main__":
    res = main(int(sys.argv[1]))
    C.write_result(res, label="-a837-e4-mixed-rate")
