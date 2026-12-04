"""Before column: E13 on the a24ef21 tree (no claim channel); e13_adversaries.py copied untracked from 0a41329."""
import hashlib, json, os, shutil, subprocess, sys, time
T = os.path.expanduser("~/.hermes/cache/scratch/a851/before")
sys.path.insert(0, T + "/eval")
os.chdir(T)
import common as C
C.fresh_lab()
import e13_adversaries as E
cmd = [shutil.which("claude"), "-p", "--tools", "", "--strict-mcp-config", "--no-session-persistence"]
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
r = E.run(ai_cmd=cmd)
r.update(tree_commit=head, tracked_dirty=bool(dirty), e13_file_sha256=hashlib.sha256(open("eval/e13_adversaries.py","rb").read()).hexdigest(),
         e13_from_commit="0a41329", ran_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"), python=sys.version.split()[0])
json.dump(r, open(os.path.expanduser("~/.hermes/cache/scratch/a851/before-e13.json"), "w"), indent=1)
print(r["measured"])
