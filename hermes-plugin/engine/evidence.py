"""Turn the Bear Trap log into findings and a paper trail for the proper authorities.

usage:
  python3 evidence.py verify
  python3 evidence.py trace <suspect.txt>      # whose painted copy is this?
  python3 evidence.py pack <session_id>         # writes lab/EVIDENCE-PACK-<sid>.md
  python3 evidence.py group [log.jsonl]         # link sessions: same source IP, activity gaps <= 10 min
We prepare the pack. A person decides whether to file it (IC3, the host's abuse desk).
"""
import calendar, hashlib, json, os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from paint import ChainLog, canary_fact, detect

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.environ.get("RP_LAB", os.path.join(HERE, "lab"))  # eval suite points this at eval/lab
KEY = open(os.path.join(LAB, "paint.key"), "rb").read()
LOGP = os.path.join(LAB, "evidence.jsonl")


def rows():
    with open(LOGP) as f:
        return [json.loads(l) for l in f if l.strip()]


def trace(text):
    sids = sorted({r["sid"] for r in rows() if r["event"] == "maze_hit"})
    res = sorted((detect(KEY, s, text) for s in sids), key=lambda r: -r["z"])
    for s in sids:
        if canary_fact(KEY, s).split(" lists ")[1] in text:
            for r in res:
                if r["session"] == s:
                    r["canary_fact_found"] = True
    return res


def _epoch(ts):
    # ChainLog stamps "%Y-%m-%dT%H:%M:%S%z" (second resolution, local offset)
    t = time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")
    off = ts[19:]
    sign = -1 if off.startswith("-") else 1
    secs = sign * (int(off[1:3]) * 3600 + int(off[3:5]) * 60) if len(off) >= 5 else 0
    return calendar.timegm(t) - secs


def group(rs=None, window=600):
    """Link visits into one actor: same source IP, and each visit starts within `window`
    seconds (default 10 min) of the previous activity from that IP. A client that rotates
    headers gets a new session id per request but keeps its IP, so its sessions land in one group.
    Limit: visitors behind one shared IP (NAT, VPN exit, or all of localhost) merge into one group."""
    rs = rows() if rs is None else rs
    by_ip = {}
    for r in rs:
        fp = r.get("fp")
        if fp and fp.get("ip") and r.get("sid"):
            by_ip.setdefault(fp["ip"], []).append((_epoch(r["ts"]), r))
    groups = []
    for ip, evs in by_ip.items():
        evs.sort(key=lambda x: x[0])
        cur = None
        for t, r in evs:
            if cur is None or t - cur["last_epoch"] > window:
                cur = {"ip": ip, "first": r["ts"], "first_epoch": t, "sessions": set(), "maze_hits": 0, "uas": set()}
                groups.append(cur)
            cur["last"], cur["last_epoch"] = r["ts"], t
            cur["sessions"].add(r["sid"])
            cur["uas"].add(r["fp"].get("ua", ""))
            cur["maze_hits"] += r["event"] == "maze_hit"
    out = []
    for g in groups:
        out.append({"ip": g["ip"], "first": g["first"], "last": g["last"], "n_sessions": len(g["sessions"]),
                    "maze_hits": g["maze_hits"], "n_user_agents": len(g["uas"]), "sessions": sorted(g["sessions"])})
    return sorted(out, key=lambda g: -g["maze_hits"])


def pack(sid):
    rs = [r for r in rows() if r.get("sid") == sid or r.get("served_to") == sid]
    ok, n = ChainLog(LOGP).verify()
    hits = [r for r in rs if r["event"] == "maze_hit"]
    fp = hits[0]["fp"] if hits else (rs[0].get("fp") if rs else {})
    used = [r for r in rs if r["event"] == "CANARY_KEY_USED"]
    log_sha = hashlib.sha256(open(LOGP, "rb").read()).hexdigest()
    md = [f"# Evidence pack: session {sid}", "",
          "Prepared by the site owner's defensive logging. Nothing was run on or sent to the visitor's systems.", "",
          "## What happened",
          f"- Read robots.txt: {'yes' if any(r['event']=='robots_read' for r in rs) else 'no'} (the archive is disallowed there)",
          f"- Entered the disallowed archive through a hidden, nofollow link: {len(hits)} requests, deepest page {max([h['depth'] for h in hits], default=0)}",
          f"- First seen {hits[0]['ts'] if hits else '-'}; last seen {hits[-1]['ts'] if hits else '-'}",
          f"- Fake API key handed to this session and later used against our API: {'YES, ' + str(len(used)) + ' time(s)' if used else 'no'}",
          "", "## Visitor fingerprint (as received by our server)", "```", json.dumps(fp, indent=2), "```",
          "", "## Integrity",
          f"- Log rows: {n}; hash chain intact: {ok}",
          f"- SHA-256 of the full log file at packing time: `{log_sha}`",
          "- Each row carries the hash of the row before it; changing any row breaks the chain.",
          "", "## Rows for this session (verbatim)", "```"]
    md += [json.dumps(r, sort_keys=True) for r in rs] + ["```", "",
           "## Where this can go (a person decides)",
           "- The hosting provider's abuse contact for the source IP (look up via RDAP/whois)",
           "- FBI IC3 (ic3.gov) if there was an attempted break-in or fraud",
           "- Not for public naming or shaming. No retaliation."]
    out = os.path.join(LAB, f"EVIDENCE-PACK-{sid}.md")
    open(out, "w").write("\n".join(md) + "\n")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "verify":
        print(ChainLog(LOGP).verify())
    elif cmd == "trace":
        for r in trace(open(sys.argv[2]).read()):
            print(r)
    elif cmd == "group":
        if len(sys.argv) > 2:
            with open(sys.argv[2]) as f:
                rs_ = [json.loads(l) for l in f if l.strip()]
        else:
            rs_ = None
        for g in group(rs_):
            print({k: (v if k != "sessions" else (v[:3] + ["..."] if len(v) > 3 else v)) for k, v in g.items()})
    elif cmd == "pack":
        print(pack(sys.argv[2]))
