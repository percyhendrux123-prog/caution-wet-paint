# A824 r5 host review of 9233069 (AXIOM, 2026-12-03 ~10:20-10:35 PM CST)
macOS 27.2.1, kern.ipc.somaxconn=128 (unchanged), /opt/homebrew/bin/python3.14 (3.14.8). Tree = `git archive 9233069`.
- listen(128) regression (unchanged test): FAIL 3/3. accepted 135/134/136 of 200; resets 65/65/64; connection-cap rejections 0. (Bare accept-only control from r4: 139/144/150 accepted.) Log: listen128-py314.log
- E7 serial: PASS, FAIL (31 resets), PASS. Logs e7-run1..3.log; JSON tree/eval/results-20261204T0418*/0419*.json
- E7 interleaved with shipped f0b7fc6 (same session, same client workload; e7_load.py diff is reset accounting only):
  f0b7fc6 5/5 PASS (540x429, 0 other, RSS 24->31-34 MB). 9233069 0/5 PASS (2, 24, 29, 30, 25 resets). Log: interleaved-control.log
- Totals for 9233069 E7 on this Mac: 2 pass / 8 runs.
