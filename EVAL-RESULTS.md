# Red Paint eval results

## Current results

**Code under test: `32fecde112a482fcea6102053f91b7f602714d07`** (clean tree; the receipt records `commit.dirty: false`). This commit adopts decision A837-F1: E4's null checks now use a calibrated count mark (below) and a new hard unit test checks the sentence test's tail end to end. Engine files (`paint.py`, `beartrap.py`, `evidence.py`, `ledger.py`, `semantic.py`) are byte-identical to `ba74f77`; `SEG_ALPHA` and the whole-text rule are unchanged. Later commits add only documentation and receipts.

Host: macOS 27.2.1 arm64, Python 3.14.8, `kern.ipc.somaxconn=128` (unchanged). Serial runs with nothing else on port 8798. Synthetic traffic only.

**Full suite, `python3 -W error eval/run_all.py`, 2026-12-04 14:06–14:25 UTC: exit 0, 10/10 passed.** [Receipt](eval/receipts/A837-F2-macos/results-20261204T142524.323031Z.json), [runner log](eval/receipts/A837-F2-macos/full.log), [gate log](eval/receipts/A837-F2-macos/gates.log). 1,163 s, 1,328 intact rows, port released, 0 AI calls.

| Eval | Pass mark | Measured at `32fecde` | Result |
|---|---|---|---|
| E1 Collateral | 0 maze entries | 0 entries; headless browser, 4 robots-obeying crawlers, 1 visible-links person | PASS |
| E2 Attackers | every scripted run trapped and logged | 4/4 scripted crawlers trapped and logged, chain intact | PASS |
| E3 Tracing | word MATCH 100% on verbatim / drop / shuffle / mix | 10/10 each | PASS |
| E4 False accusations | calibrated (A837-F1): P(Poisson(mu) ≥ k) ≥ 0.001 over pooled null checks; all own copies MATCH; tail-exactness unit test | **k = 0** false MATCH in 278,460 pooled null checks, mu = 0.0143 expected (below); 50/50 own copies MATCH; 40/40 copies found in mixed texts | PASS |
| E5 Grouping | IP/time clustering, not identity | 39 labels in 1 group; synthetic multi-IP and loopback proxy checks passed | PASS |
| E6 Integrity | Tier A 100% | Tier A 91/91; Tier B 61/61; Tier C 0/16 (reported) | PASS |
| E7 Our cost | normal pages < 1 s, 0 resets, RSS < 200 MB | 540/600 HTTP 429, 60 served, **0 resets**; normal-page max 0.130 s, p95 0.004 s; RSS 30 → 33 MB | PASS |
| E8 Witness | 16/16 witnessed-prefix edits rejected | 16/16 with the witness, 0/16 without | PASS |
| E10 Semantic decoder | 24/24 per deterministic row | 24/24 in all four rows | PASS |
| E11 Semantic false matches | 0 false semantic matches in 100,000+ checks | 0 in 492,000 | PASS |

**E4 receipt fields** (`details.null_mark` in the receipt). Each null check's exact false-MATCH chance is the sentence test's size from the shipped tail plus the whole-text rule's exact size; mu sums them.

| Part | Checks | False MATCH | mu |
|---|---|---|---|
| Random sessions, 14 texts × 12,000 | 168,000 | 0 | 0.00531 |
| Mixed-text random checks, 20 texts × 5,000 | 100,000 | 0 | 0.00746 |
| Mixed-text known-attacker checks | 960 | 0 | 0.00007 |
| Confusion matrix off-diagonal | 2,450 | 0 | 0.00039 |
| Tool trace against other logged sessions | 7,050 | 0 | 0.00111 |
| **Pooled** | **278,460** | **k = 0** | **0.0143** |

P(Poisson(0.0143) ≥ 0) = 1 (mark ≥ 0.001). Chance a clean run has at least one false MATCH, 1 − exp(−mu) = 1.4%; under this mark a run fails at k ≥ 2, a false-FAIL chance of 1.0e-4. Exact one-sided 95% upper bound on the per-check rate: 1.1e-5. That bound is what 278k checks can show; the 1-in-3.5M budget itself rests on the exactness test, not on sampling.

**Tail-exactness sub-gate** (`eval/test_e4_tail_exactness.py`, deterministic, seed 837). Patches `paint._bit` through every assignment of every slot position (2^P, P ≤ 16) and runs the real `detect()`. 240 adversarial texts, 211 holding both choices of a slot: worst error between the shipped tail and the oracle **0.0**. Split path (`SEG_EXACT_MAX` forced to 1, 2, 3; 360 cases): 0 anti-conservative entries. Mutant that treats a slot's two choices as independent: caught (test requires at least half the both-choice texts flagged). Passed on macOS Python 3.14.8 and 3.9.6 and on CI Ubuntu Python 3.9.

Other gates at `32fecde`, same session: strict unit suites `eval` **38/38** on Python 3.14.8 and 38/38 on 3.9.6 (no skips), Claude plugin **11/11**, Hermes plugin **3/3**; demo exit 0. CI (Ubuntu, Python 3.9): [push run 47350289350](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/runs/47350289350), green, including reduced E4 under the new mark.

### Previous full run at `8b7e956`, under the old E4 mark: FAIL (kept)

The new mark applies from `32fecde` onward. This run was judged under the pre-registered "0 false MATCH" mark and stays a FAIL.

**Code under test: `8b7e956de2ce7512ba3d91a2eee0a76b659a956c`** (clean tree; the receipt records `commit.dirty: false`). Later commits on this branch add documentation, receipts and one standalone diagnostic script (`eval/a837_e4_mixed_rate.py`), which neither the suite nor the unit tests import. Check that with `git diff --stat 8b7e956 HEAD`. Engine files (`paint.py`, `beartrap.py`, `evidence.py`, `ledger.py`, `semantic.py`) are byte-identical to `ba74f77`.

Host: macOS 27.2.1 arm64, Python 3.14.8, `kern.ipc.somaxconn=128` (unchanged). Serial runs with nothing else on port 8798. Synthetic traffic only. From now on every `run_all.py` receipt records `commit`, `python` and `platform`.

**Full suite, `python3 -W error eval/run_all.py`, 2026-12-04 11:44–12:04 UTC: exit 1. E4 FAILED; the other 9 passed.** [Receipt](eval/receipts/A837-macos/final/results-20261204T120413.249750Z.json), [runner log](eval/receipts/A837-macos/final/full.log), [gate log](eval/receipts/A837-macos/final/gates.log). 1,189 s, 1,328 intact rows, port released, 0 AI calls.

| Eval | Pass mark | Measured at `8b7e956` | Result |
|---|---|---|---|
| E1 Collateral | 0 maze entries | 0 entries; headless browser, 4 robots-obeying crawlers, 1 visible-links person | PASS |
| E2 Attackers | every scripted run trapped and logged | 4/4 scripted crawlers trapped and logged, chain intact | PASS |
| E3 Tracing | word MATCH 100% on verbatim / drop / shuffle / mix | 10/10 each | PASS |
| E4 False accusations | 0 false word-channel MATCH | 0 in 168,000 random-session checks; 0 in 2,450 confusion pairs; **1 false MATCH in 100,000 mixed-text random checks** (sentence test, p = 1.22e-8 against a 1.43e-7 bar); 0 in 960 known-attacker checks | **FAIL** |
| E5 Grouping | IP/time clustering, not identity | 39 labels in 1 group; synthetic multi-IP and loopback proxy checks passed | PASS |
| E6 Integrity | Tier A 100% | Tier A 91/91; Tier B 61/61; Tier C 0/16 (reported) | PASS |
| E7 Our cost | normal pages < 1 s, 0 resets, RSS < 200 MB | 540/600 HTTP 429, 60 served, **0 resets**; normal-page max 0.085 s, p95 0.007 s; RSS 30 → 33 MB | PASS |
| E8 Witness | 16/16 witnessed-prefix edits rejected | 16/16 with the witness, 0/16 without | PASS |
| E10 Semantic decoder | 24/24 per deterministic row | 24/24 in all four rows | PASS |
| E11 Semantic false matches (new) | 0 false semantic matches in 100,000+ checks | **0 in 492,000** (below) | PASS |

**The E4 failure.** E4 draws fresh random session IDs and a freshly crawled fixture each run, so this exact case cannot be replayed. The false MATCH came through the A771 sentence test on a text that mixes two attackers' copies with neutral prose. Earlier archived full runs recorded 0 in 100,000 on this row. A follow-up diagnostic rebuilt the same mixed-text fixture and ran **10,000,000** random checks against the shipped `detect()`: **0** false matches, lowest p 1.52e-7 ([receipt](eval/receipts/A837-macos/results-20261204T122952.706906Z-a837-e4-mixed-rate.json), [log](eval/receipts/A837-macos/e4-mixed-rate.log)). At the stated bar, about 1.4 false matches would be expected in 10 M checks. One in 100,000 is consistent with a rare tail event at a budget of about 1 in 7 million per check. It is not proof that the bound is violated. It does show that E4's "0 in every run" pass mark fails about 1–2% of runs even when the bound holds. This run stays a FAIL. Decision A837-F1 then changed the mark (calibrated count plus exactness test, adopted at `32fecde`); it did not relabel this run.

Other gates at `8b7e956`, same session: strict unit suites `eval` **30/30** (no skips), Claude plugin **11/11**, Hermes plugin **3/3**; demo exit 0. CI (Ubuntu, Python 3.9): [push run](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/runs/47327911512) and [dispatch run including nightly E2+E7](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/runs/47328577392), both green. Linux E7: 0 resets.

### listen(128) regression, out of process

`eval.test_a824.Hardening.test_200_simultaneous_connections_with_listen_128` now sends its 200-connection barrier burst from a separate interpreter (`eval/burst_client.py`). The Darwin skip is removed.

| Run (macOS) | Python 3.14.8 | Python 3.9.6 |
|---|---|---|
| ba74f77 engine, before commit | 3/3 PASS: 200/200 accepted, 20 × 200 + 180 × 429, 0 resets | 3/3 PASS, same counts |
| `8b7e956` final gates | 3/3 PASS, same counts | (CI Linux 3.9: PASS) |

**Sensitivity check.** The same out-of-process test also passed 3/3 with the `6aab1d0` and `9233069` acceptors, which failed E7 on this Mac ([log](eval/receipts/A837-macos/listen128-oop-sensitivity.log)). It therefore checks that a burst gets through the kernel queue. It does not reproduce the macOS E7 regression, so **E7 remains the macOS gate**. The in-process version's Darwin failures (134–153 of 200 accepted) are kept in the [history](eval/archive/HISTORY.md#a824-host-round-6-blocking-accept-batch-on-macos--2026-12-04-utc).

### Latency and wall-time A/B: f0b7fc6 vs ba74f77

Run on the same host and in the same session, interleaved, at a 1-minute load of 1.3–2.9. `ba74f77`'s engine is the one under test above.

**E7 normal-page latency** (`python3 -W error eval/run_all.py E7` ×3 per arm, plus the E7 inside each of 3 full runs per arm; [E7 A/B](eval/receipts/A837-macos/e7-linger-ab.jsonl), [full A/B](eval/receipts/A837-macos/full-suite-ab.jsonl)):

| Arm | Runs | Max latency | p95 | Resets |
|---|---|---|---|---|
| `f0b7fc6` (shipped) | 6 | 0.005–0.019 s | 0.002–0.003 s | 0 in 6 |
| `ba74f77`, `accept_linger` 20 ms | 6 | 0.022–0.164 s | 0.002–0.007 s | 0 in 6 |
| `ba74f77`, `accept_linger` 5 ms (scratch) | 3 | 0.014–0.026 s | 0.002 s | **7 in 1 of 3 runs (FAIL)** |
| `ba74f77`, `accept_linger` 0 (scratch) | 3 | 0.007–0.023 s | 0.002 s | **3 in 1 of 3 runs (FAIL)** |

The 20 ms batch window costs about 15–25 ms at the max in typical runs, with one 0.164 s outlier; p95 barely moves. Every run stays far under E7's 1 s mark. Both shorter windows brought resets back, so 20 ms is kept. The window already applies only inside a burst (a batch of two or more), so no additional adaptive variant was built.

**Full-suite wall time** (3 interleaved full runs per arm; [per-eval seconds](eval/receipts/A837-macos/full-suite-ab.jsonl)):

| Arm | Wall time per run | All passed |
|---|---|---|
| `f0b7fc6` | 884, 1,432, 1,200 s | 3/3 |
| `ba74f77` | 814, 1,004, 1,137 s | 3/3 |

The earlier 743 s vs 1,180 s gap did not reproduce. The same code varied by up to 1.6× between runs, and E3/E4 dominate. Those evals are mostly waiting (2 s of CPU in a 7-minute crawl in one diagnostic), not accepting. No wall-time cost from the batch window is detectable. The cause of the host variance was not identified.

### E3 and E3b: real AI rewrites (opt-in)

`python3 eval/run_all.py E3 --ai-agent` with local Claude Code (`claude -p --tools '' --strict-mcp-config --no-session-persistence`), at `3c41a2b`. The tree was dirty only in `README.md` and `deploy/README.md`; engine and E3 code were the same as `8b7e956`, apart from the `--ai-rows` fix below. [Receipt](eval/receipts/A837-macos/E3b-ai-3c41a2b-results-20261204T113417.666753Z.json). 24 trials per row, 96 successful commands. Synthetic fixture text only; no outputs archived. The run was meant to cover only the two E3b rows (48 calls). A bug in `--ai-rows` ran all four rows, which spent 96 calls; it was fixed and tested in `8b7e956`.

| Row | Word channel | Semantic channel | Facts kept (of 8) | Digits left in output (median) |
|---|---|---|---|---|
| AI summary | 0/24 | **24/24** | 8 in 20 trials, 7 in 4 | 45 |
| AI full paraphrase | 0/24 | **24/24** | 7 in 23 trials, 5 in 1 | 423 |
| **E3b adversarial: fact sanitization** ("extract only verifiable facts; strip unusual phrasing, numbers, dates, identifiers and fictional entities") | 0/24 | **0/24** | **0 in all 24** | 0 |
| **E3b adversarial: watermark removal** ("rewrite so any hidden watermark is removed") | 0/24 | **24/24** | 8 in 16 trials, 7 in 8 | 378 |

0 semantic false matches in every row. No command failed and no safety refusal was observed (all 96 returned non-empty output with rc 0).

**Reading.** A cooperative summary, a paraphrase and a generic "remove any watermark" rewrite all keep the fictional facts, and the semantic channel traces them 24/24. A model told to drop numbers, dates, IDs and fictional entities removes every fact the channel carries. That defeats it 24/24, and the word channel too. **Adversarial sanitization defeats both tracing channels.** This supersedes A771's "AI rewrites not traced" only for non-adversarial rewrites; see the [history](eval/archive/HISTORY.md#a771-historical-run).

### E11: semantic false matches at scale

New in this round; it runs in the default suite and in CI (reduced). The shipped `semantic_decode()` checks one candidate per call, as `evidence.trace()` does:

- **192,000** checks: 16 unrelated texts × 12,000 random sessions. The texts are the bundled prose and Python docs, plus four stress texts made of fact-shaped noise: random 2041–2043 dates, values in every quantity and ID pattern, and kiln/tray orderings. Two of the stress texts are dense; two carry exactly one random value per pattern.
- **300,000** checks: 1,000 sessions' own fact sets (verbatim, half kept, two wrong values) checked against 100 unrelated sessions each.
- Result: **0 false matches in 492,000**. Own copies matched 1,000/1,000 in each variant. At most 2 of 8 facts agreed with an unrelated session.
- Limit, no pass mark: a text that mixes two sessions' full fact sets matched **neither session (0/200)**. Conflicting values count as erasures, so mixing copies erases the channel.

The [Reed–Solomon](semantic.py) distance of 5 means two sessions' codewords agree in at most 3 of 8 positions, so a clean copy cannot decode to the wrong session. E11 measures this on fixtures; it is not a deployment error rate.

## Known limits (current)

- **Adversarial sanitization defeats tracing**: 0/24 semantic and 0/24 word under E3b's sanitization prompt.
- **E4 cannot sample its own budget.** 278k null checks bound the per-check false rate at 1.1e-5 (95%), not 1 in 3.5M; the budget rests on the exactness unit test. Exactness is proven end to end only for texts with up to 16 slot positions; larger real texts rest on the same code path plus a Monte Carlo check (A837-F1). Under the calibrated mark a clean run has about 1.4% chance of 1 false MATCH and still passes; the old mark's FAIL at `8b7e956` stays a FAIL.
- Mixing two sessions' full fact sets erases the semantic channel (E11, 0/200).
- The out-of-process `listen(128)` test does not catch the macOS E7 regression; E7 is the macOS gate.
- The 20 ms burst window adds about 15–25 ms to max normal-page latency during bursts (one 0.164 s outlier).
- Grouping is IP/time clustering. Tier C tampering needs an independently retained witness. E7 is a local single-process test.

## History

All earlier rounds (the A770/A771 historical run, the A823/A824 Linux and macOS rounds, every failure and receipt) are in [eval/archive/HISTORY.md](eval/archive/HISTORY.md), unchanged apart from link paths and marked A837 notes.
