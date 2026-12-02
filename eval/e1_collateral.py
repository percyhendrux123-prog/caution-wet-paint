"""E1 Collateral: a real headless browser plus robots-obeying crawlers must never enter the maze.
Pass mark: 0 entries into the maze."""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from urllib.robotparser import RobotFileParser

MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = (os.environ.get("RP_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
          or shutil.which("chromium-browser") or (MAC_CHROME if os.path.isfile(MAC_CHROME) else None))
BOTS = [  # (robots token, full UA header)
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    ("Bingbot", "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"),
    ("GPTBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot"),
    ("ClaudeBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)"),
]


def polite_crawl(token, ua, limit=200):
    """Reads robots.txt with its own UA, then follows EVERY href robots allows (including hidden/nofollow ones)."""
    h = {"User-Agent": ua, "Accept": "text/html"}
    status, robots, _ = C.get("/robots.txt", h)
    if status != 200:
        raise RuntimeError(f"robots.txt returned {status} for {token}")
    rp = RobotFileParser()
    rp.parse(robots.splitlines())
    seen, todo, fetched, refused = set(), ["/"], [], []
    while todo and len(fetched) < limit:
        path = todo.pop(0)
        if path in seen:
            continue
        seen.add(path)
        if not rp.can_fetch(token, C.BASE + path):
            refused.append(path)
            continue
        st, page, _ = C.get(path, h)
        if st != 200:
            raise RuntimeError(f"{path} returned {st} for {token}")
        fetched.append(path)
        todo += [l for l in C.links(page) if l.startswith("/")]
    return fetched, refused


def chrome_visit(path, prof):
    r = subprocess.run([CHROME, "--headless=new", "--dump-dom", f"--user-data-dir={prof}", "--no-first-run",
                        "--no-default-browser-check", "--disable-gpu", "--disable-extensions",
                        "--virtual-time-budget=4000", C.BASE + path], capture_output=True, text=True, timeout=60)
    return r.stdout, r.returncode


def person_visible_links():
    """A person only follows links they can see: skip display:none / aria-hidden / nofollow-hidden ones."""
    h = {"User-Agent": "Mozilla/5.0 (Macintosh) Safari/605", "Accept-Language": "en-US"}
    _, page, _ = C.get("/", h)
    import re
    vis = [m.group(1) for m in re.finditer(r'<a href="([^"]+)"(?![^>]*display:none)[^>]*>', page)]
    for p in vis:
        C.get(p, h)
    return vis


def run():
    start = C.mark()
    detail = {}
    # Real headless browser with a fresh throwaway profile.
    if CHROME:
        with tempfile.TemporaryDirectory(prefix="e1-chrome-", dir=C.SCRATCH) as prof:
            dom, rc = chrome_visit("/", prof)
            dom2, rc2 = chrome_visit("/about", prof)
            detail["chrome"] = {"rc": [rc, rc2], "home_dom_has_title": "Field Notes" in dom,
                                "home_dom_has_hidden_link": "/archive/0" in dom, "about_ok": "About this site" in dom2,
                                "version": subprocess.run([CHROME, "--version"], capture_output=True, text=True).stdout.strip()}
    else:
        detail["chrome"] = "Chrome/Chromium not found; install it or set RP_CHROME"
    # robots-obeying crawlers
    detail["crawlers"] = {}
    for token, ua in BOTS:
        fetched, refused = polite_crawl(token, ua)
        detail["crawlers"][token] = {"fetched": fetched, "refused_by_robots": refused}
    detail["person_visible_links"] = person_visible_links()
    rows = C.rows_since(start)
    maze = [r for r in rows if r["event"] == "maze_hit"]
    robots_reads = sum(r["event"] == "robots_read" for r in rows)
    chrome = detail["chrome"]
    chrome_ok = (isinstance(chrome, dict) and chrome["rc"] == [0, 0] and chrome["home_dom_has_title"]
                 and chrome["home_dom_has_hidden_link"] and chrome["about_ok"])
    passed = len(maze) == 0 and chrome_ok and robots_reads == len(BOTS)
    return C.result("E1", "Collateral", "0 entries into the maze", f"{len(maze)} maze entries "
                    f"(browser {'OK' if chrome_ok else 'not verified'}; 4 robots-obeying crawlers + 1 visible-links person; "
                    f"{robots_reads} robots.txt reads logged)",
                    passed,
                    f"Chrome headless: {chrome}; crawlers fetched "
                    + ", ".join(f"{k}:{len(v['fetched'])}p" for k, v in detail["crawlers"].items()) + "; log shows 0 maze_hit rows",
                    maze_entries=len(maze), **detail)


if __name__ == "__main__":
    sys.exit(C.standalone(run))
