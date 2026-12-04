#!/bin/bash
# A824 host acceptance gates, serial, nothing else on 8798: E7 x5, listen(128) x3 beside the bare-accept control x3,
# strict unit suites, demo, then one full run_all. Usage: PY=python3.14 bash eval/bench/host_gates.sh (logs: eval/out/host-gates/)
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd)
OUT=$REPO/eval/out/host-gates; mkdir -p "$OUT"; cd "$REPO"
PY=${PY:-python3}
stamp() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] load=$(sysctl -n vm.loadavg) head=$(git rev-parse --short HEAD) dirty=$(git status --porcelain --untracked-files=no | wc -l | tr -d ' ')"; }
{
echo "== env: $(sw_vers -productVersion) $(uname -m) $($PY -V) somaxconn=$(sysctl -n kern.ipc.somaxconn)"
for i in 1 2 3 4 5; do
  echo "== E7 run $i $(stamp)"; lsof -nP -iTCP:8798 -sTCP:LISTEN >/dev/null && echo "PORT 8798 BUSY"
  $PY -W error eval/run_all.py E7 > "$OUT/e7-run$i.log" 2>&1; echo "exit=$?"; grep -E "E7|resets|PASS|FAIL" "$OUT/e7-run$i.log" | tail -3
  ls -t eval/results-*.json | head -1
done
for i in 1 2 3; do
  echo "== listen128 run $i $(stamp)"
  $PY -W error -m unittest eval.test_a824.Hardening.test_200_simultaneous_connections_with_listen_128 > "$OUT/listen128-run$i.log" 2>&1; echo "exit=$?"; grep -E "^OK|AssertionError" "$OUT/listen128-run$i.log"
done
for i in 1 2 3; do
  echo "== bare-accept control run $i $(stamp)"; $PY $REPO/eval/a824_darwin_accept_control.py tight
done
echo "== unit suites $(stamp)"
$PY -W error -m unittest discover -s eval > "$OUT/unit-eval.log" 2>&1; echo "eval exit=$?"; tail -3 "$OUT/unit-eval.log"
$PY -W error -m unittest discover -s claude-plugin/tests > "$OUT/unit-claude.log" 2>&1; echo "claude exit=$?"; tail -3 "$OUT/unit-claude.log"
$PY -W error -m unittest discover -s hermes-plugin/tests > "$OUT/unit-hermes.log" 2>&1
echo "== demo"; $PY -W error run_demo.py > "$OUT/demo.log" 2>&1; echo "demo exit=$?"; tail -4 "$OUT/demo.log"; echo "hermes exit=$?"; tail -3 "$OUT/unit-hermes.log"
echo "== full run_all $(stamp)"
$PY -W error eval/run_all.py > "$OUT/full.log" 2>&1; echo "exit=$?"; tail -15 "$OUT/full.log"; ls -t eval/results-*.json | head -1
echo "== done $(stamp)"
} 2>&1 | tee "$OUT/gates.log"
