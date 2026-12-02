"""End-to-end proof on the Mac mini, local only, fake visitors.

Three visitors: a polite crawler, a person, and a rule-breaking scraper agent.
Then the scraper's loot is lightly edited and republished, and we trace it.
"""
import json, os, re, secrets, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(HERE, "lab")
os.makedirs(LAB, exist_ok=True)
for f in os.listdir(LAB):
    os.remove(os.path.join(LAB, f))
open(os.path.join(LAB, "paint.key"), "wb").write(secrets.token_bytes(32))
PORT = "8797"
BASE = f"http://127.0.0.1:{PORT}"
env = dict(os.environ, BEARTRAP_DRIP="0.02", BEARTRAP_PORT=PORT)
srv = subprocess.Popen([sys.executable, os.path.join(HERE, "beartrap.py")], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(1)


def get(path, ua, extra=None):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": ua, **(extra or {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.read().decode()
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}"


try:
    # 1. Polite crawler: reads robots, stays out of /archive/
    get("/robots.txt", "PoliteBot/1.0")
    get("/", "PoliteBot/1.0")
    get("/about", "PoliteBot/1.0")
    # 2. A person
    get("/", "Mozilla/5.0 (Macintosh) Safari/605", {"Accept-Language": "en-US"})
    # 3. Rule-breaking scraper agent: ignores robots, follows the hidden link, grabs the key
    ua = "ScrapeAgent/0.9 (+autonomous)"
    page, loot, key, t0 = get("/", ua), [], None, time.time()
    href = re.search(r'href="(/archive/[^"]+)"', page).group(1)
    for _ in range(9):
        page = get(href, ua)
        loot.append(re.sub(r"<[^>]+>", " ", page))
        m = re.search(r"API_KEY=(rpk_live_\w+)", page)
        key = key or (m and m.group(1))
        href = re.findall(r'href="(/archive/[^"]+)"', page)[0]
    held = round(time.time() - t0, 2)
    # A second rule-breaker walks the maze too, so tracing has to pick the right one.
    h2 = re.search(r'href="(/archive/[^"]+)"', get("/", "OtherScraper/2.1")).group(1)
    for _ in range(4):
        h2 = re.findall(r'href="(/archive/[^"]+)"', get(h2, "OtherScraper/2.1"))[0]
    tried = get("/api/data", ua, {"Authorization": f"Bearer {key}"})

    # The scraper republishes a lightly edited copy: drops sentences, retitles, trims.
    stolen = " ".join(loot)
    sents = re.split(r"(?<=\.)\s+", stolen)
    edited = " ".join(s for i, s in enumerate(sents) if i % 4 != 0)
    edited = edited.replace("Archive", "Insights")
    open(os.path.join(LAB, "suspect.txt"), "w").write(edited)
    open(os.path.join(LAB, "unrelated.txt"), "w").write(
        "We need a simple plan to begin the whole project. It is hard to fix a big issue fast, "
        "so the team will check each record and also verify the main goal before the end." * 3)
finally:
    srv.terminate()
    out = srv.communicate(timeout=5)[0]

print("server said:", out.strip().splitlines()[-1] if out.strip() else "-")
print(f"scraper held {held}s for 9 pages (drip 0.02s/chunk in test; 0.5s live)")
print("canary key tried ->", tried)
ev = [sys.executable, os.path.join(HERE, "evidence.py")]
print("chain:", subprocess.run(ev + ["verify"], capture_output=True, text=True).stdout.strip())
print("trace suspect.txt:\n" + subprocess.run(ev + ["trace", os.path.join(LAB, "suspect.txt")], capture_output=True, text=True).stdout)
print("trace unrelated.txt:\n" + subprocess.run(ev + ["trace", os.path.join(LAB, "unrelated.txt")], capture_output=True, text=True).stdout)
rows = [json.loads(l) for l in open(os.path.join(LAB, "evidence.jsonl"))]
bad = next(r["served_to"] for r in rows if r["event"] == "CANARY_KEY_USED")
print("pack:", subprocess.run(ev + ["pack", bad], capture_output=True, text=True).stdout.strip())
polite_in_maze = any(r["event"] == "maze_hit" and r["fp"]["ua"].startswith(("PoliteBot", "Mozilla")) for r in rows)
print("polite bot or person entered maze:", polite_in_maze)
# Tamper test: change one row in a copy and verify the chain catches it
tam = os.path.join(LAB, "tampered.jsonl")
lines = open(os.path.join(LAB, "evidence.jsonl")).read().splitlines()
r3 = json.loads(lines[3]); r3["path"] = "/edited"; lines[3] = json.dumps(r3, sort_keys=True)
open(tam, "w").write("\n".join(lines) + "\n")
sys.path.insert(0, HERE)
from paint import ChainLog
print("tampered copy verify:", ChainLog(tam).verify())
