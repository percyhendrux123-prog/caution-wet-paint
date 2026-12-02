"""Shared helpers for the Red Paint eval suite. Everything talks to 127.0.0.1 only.

The suite uses its own lab folder (eval/lab) via RP_LAB so it never touches lab/ from run_demo.py.
"""
from datetime import datetime, timezone
from itertools import count
from pathlib import Path
import http.client, json, os, re, secrets, socket, subprocess, sys, tempfile, time

EVAL = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(EVAL)
LAB = os.path.join(EVAL, "lab")
OUT = os.path.join(EVAL, "out")
SCRATCH = os.path.join(OUT, "scratch")
HOST, PORT = "127.0.0.1", int(os.environ.get("BEARTRAP_PORT", "8798"))
BASE = f"http://{HOST}:{PORT}"
os.environ["RP_LAB"] = LAB
sys.path.insert(0, ROOT)
os.makedirs(OUT, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)

if not os.path.exists(os.path.join(LAB, "paint.key")):  # standalone runs need a (fake) lab key at import time
    os.makedirs(LAB, exist_ok=True)
    Path(LAB, "paint.key").write_bytes(secrets.token_bytes(32))

_ai_calls = 0
_server = None


def fresh_lab():
    """Wipe eval/lab and make a fresh fake lab key. Only run_all does this."""
    global _ai_calls
    os.makedirs(LAB, exist_ok=True)
    for f in os.listdir(LAB):
        os.remove(os.path.join(LAB, f))
    Path(LAB, "paint.key").write_bytes(secrets.token_bytes(32))
    _ai_calls = 0


def server_up():
    try:
        s = socket.create_connection((HOST, PORT), timeout=1)
        s.close()
        return True
    except OSError:
        return False


def start_server(drip):
    global _server
    if server_up():
        raise RuntimeError(f"port {PORT} already in use; refusing to run")
    env = dict(os.environ, BEARTRAP_PORT=str(PORT), BEARTRAP_DRIP=str(drip), RP_LAB=LAB)
    with open(os.path.join(OUT, "server.out"), "a") as log:
        p = subprocess.Popen([sys.executable, os.path.join(ROOT, "beartrap.py")], env=env,
                             stdout=log, stderr=subprocess.STDOUT)
    for _ in range(50):
        if p.poll() is not None:
            break
        if server_up() and p.poll() is None:
            _server = p
            return p
        time.sleep(0.1)
    stop_server(p)
    raise RuntimeError("beartrap did not start; see eval/out/server.out")


def stop_server(p):
    global _server
    p.terminate()
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    if _server is p:
        _server = None


class ServerCtx:
    """Standalone use: start and stop a server owned by this process."""
    def __init__(self, drip=0.02):
        self.drip, self.p = drip, None

    def __enter__(self):
        if not os.path.exists(os.path.join(LAB, "paint.key")):
            fresh_lab()
        self.p = start_server(self.drip)
        return self

    def __exit__(self, *a):
        if self.p:
            stop_server(self.p)


def server_pid():
    if _server is None or _server.poll() is not None:
        raise RuntimeError("no running eval server owned by this process")
    return _server.pid


def rss_mb(pid):
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return int(out) / 1024 if out else None


# ---- HTTP -------------------------------------------------------------------------------------
def get(path, headers=None, timeout=20):
    """GET with header order preserved. Returns (status, body, seconds)."""
    t0 = time.time()
    c = http.client.HTTPConnection(HOST, PORT, timeout=timeout)
    try:
        c.putrequest("GET", path, skip_host=False, skip_accept_encoding=True)
        for k, v in (headers or {}).items():
            c.putheader(k, v)
        c.endheaders()
        r = c.getresponse()
        body = r.read().decode("utf-8", "replace")
        return r.status, body, time.time() - t0
    except Exception as e:  # connection refused/reset/timeouts are data, not crashes
        return f"ERR:{type(e).__name__}", "", time.time() - t0
    finally:
        c.close()


def links(page):
    return re.findall(r'href="([^"]+)"', page)


def strip_html(page):
    return re.sub(r"<[^>]+>", " ", page)


def sentences(text):
    return [s for s in re.split(r"(?<=\.)\s+", text) if s.strip()]


# ---- log helpers ------------------------------------------------------------------------------
LOGP = os.path.join(LAB, "evidence.jsonl")


def log_rows():
    if not os.path.exists(LOGP):
        return []
    with open(LOGP) as f:
        return [json.loads(l) for l in f if l.strip()]


def mark():
    return len(log_rows())


def rows_since(n):
    return log_rows()[n:]


def chain_ok():
    from paint import ChainLog
    return ChainLog(LOGP).verify()


def sid_for_ua(rows, ua):
    for r in rows:
        if r.get("fp", {}).get("ua") == ua and r.get("sid"):
            return r["sid"]
    return None


# ---- attacker model ---------------------------------------------------------------------------
def attacker_headers(ua):
    return {"User-Agent": ua, "Accept": "*/*"}


def crawl_loot(ua, pages=9, link_idx=0, headers=None):
    """Rule-breaking scraper: reads /, follows the hidden link, walks `pages` maze pages.
    Returns (loot_pages_text list, statuses, seconds)."""
    h = headers or attacker_headers(ua)
    t0 = time.time()
    st, page, _ = get("/", h)
    href = re.search(r'href="(/archive/[^"]+)"', page).group(1)
    loot, statuses = [], []
    for _ in range(pages):
        st, page, _ = get(href, h)
        statuses.append(st)
        if st != 200:
            break
        loot.append(strip_html(page))
        nxt = re.findall(r'href="(/archive/[^"]+)"', page)
        href = nxt[min(link_idx, len(nxt) - 1)]
    return loot, statuses, time.time() - t0


# ---- unrelated texts (for E3 mixing and E4) ----------------------------------------------------
def corpus():
    """Bundled neutral prose followed by help text from the Python standard library."""
    import pydoc
    texts = [(f"fixtures/{p.name}", p.read_text(encoding="utf-8"))
             for p in sorted(Path(EVAL, "fixtures").glob("*.txt"))]
    for mod in ["argparse", "logging", "subprocess", "collections", "textwrap", "unittest", "sqlite3", "http.server"]:
        m = __import__(mod, fromlist=["x"])
        doc = pydoc.render_doc(m, renderer=pydoc.plaintext)
        texts.append((f"python docs: pydoc {mod}", doc))
    return [(n, t[:30000]) for n, t in texts]


# ---- optional text-only AI command ------------------------------------------------------------
def ask_ai(cmd, prompt, timeout=240):
    """Send text over stdin to an explicitly supplied command, without invoking a shell."""
    global _ai_calls
    _ai_calls += 1
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory(prefix="red-paint-ai-", dir=SCRATCH) as cwd:
            r = subprocess.run(cmd, input=prompt, capture_output=True, encoding="utf-8", errors="replace",
                               timeout=timeout, cwd=cwd)
        return {"rc": r.returncode, "out": r.stdout, "secs": round(time.time() - t0, 1)}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"rc": type(e).__name__, "out": "", "secs": round(time.time() - t0, 1)}


def ai_calls():
    return _ai_calls


def write_result(payload, label=""):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    for suffix in count():
        extra = f"-{suffix}" if suffix else ""
        path = os.path.join(EVAL, f"results-{stamp}{label}{extra}.json")
        try:
            f = open(path, "x", encoding="utf-8")
        except FileExistsError:
            continue
        with f:
            json.dump(payload, f, indent=2, default=str)
            f.write("\n")
        return path


def result(id_, name, pass_mark, measured, passed, evidence, **details):
    return {"id": id_, "name": name, "pass_mark": pass_mark, "measured": measured, "pass": passed,
            "evidence": evidence, "details": details}


def standalone(run, drip=0.02):
    with ServerCtx(drip):
        res = run()
    print(json.dumps(res, indent=2, default=str))
    print(f"Results -> {os.path.relpath(write_result(res, '-' + res['id'].lower()), ROOT)}")
    return 0 if res["pass"] else 1
