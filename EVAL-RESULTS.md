# Red Paint eval results

## Current results (A846: sliding windows and syntactic channel)

**Code under test: `837b4e4638516d9eb0fb568b017f7afbe12136c7`** (clean tree; the receipt records `commit.dirty: false`). Branch `a846-windows`, stacked on `a845-witness` (`dcbfc08`). (A first build of the same change, `25197e6`, was committed on the wrong base, `d31fb89`, because another session switched the shared checkout; it was cherry-picked onto `dcbfc08`. `paint.py`, `semantic.py` and `eval/` are byte-identical between the two; `evidence.py` differs only by A844's trace-input cap.) Engine changes: `paint.py` (syntactic channel, sliding-window word test, budget split), `semantic.py` (set decode, sliding fact windows, exact null sizes), `evidence.py` (trace uses the scan and prints a window map). Harness: E11 moves to the pooled calibrated mark, new E12, new unit gates `eval/test_a846.py`. Later commits add only documentation and receipts.

Host: macOS 27.2.1 arm64, Python 3.14.8, `kern.ipc.somaxconn=128`. Serial runs with nothing else on port 8798. Synthetic traffic only.

**Full suite, `python3 -W error eval/run_all.py`, 2026-12-04 17:11–17:24 UTC: exit 0, 11/11 passed.** [Receipt](eval/receipts/A846-macos/results-20261204T172442.940073Z.json), [runner log](eval/receipts/A846-macos/full.log). 766 s, 1,326 intact rows, port released, 0 AI calls. Unit suites at the same commit: `eval` 88/88 (1 network skip) on Python 3.14.8 and 3.9.6, Claude plugin 11/11, Hermes plugin 3/3; demo exit 0. CI (Ubuntu, Python 3.9): [push run 47384351726](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/runs/47384351726), green, including reduced E4, E11 and E12.

| Eval | Pass mark | Measured at `837b4e4` | Result |
|---|---|---|---|
| E1 Collateral | 0 maze entries | 0 entries; headless browser, 4 robots-obeying crawlers, 1 visible-links person | PASS |
| E2 Attackers | every scripted run trapped and logged | 4/4 scripted crawlers trapped and logged, chain intact | PASS |
| E3 Tracing | word MATCH 100% on verbatim / drop / shuffle / mix | 10/10 each | PASS |
| E4 False accusations | calibrated (A837-F1), now including every sliding window's size | **k = 0** false MATCH in 278,460 pooled null checks, mu = 0.0115; 50/50 own copies MATCH; 40/40 copies found in mixed texts | PASS |
| E5 Grouping | IP/time clustering, not identity | 39 labels in 1 group; synthetic multi-IP and loopback proxy checks passed | PASS |
| E6 Integrity | Tier A 100% | Tier A 91/91; Tier B 61/61; Tier C 1/16 (reported; was 0/16 in earlier runs; the ledger code is unchanged by A846; not investigated) | PASS |
| E7 Our cost | normal pages < 1 s, 0 resets, RSS < 200 MB | 540/600 HTTP 429, 60 served, **0 resets**; normal-page max 0.065 s, p95 0.003 s; RSS 30 → 33 MB | PASS |
| E8 Witness | 16/16 witnessed-prefix edits rejected | 16/16 with the witness, 0/16 without | PASS |
| E10 Semantic decoder | 24/24 per deterministic row | 24/24 in all four rows (legacy decoder, unchanged) | PASS |
| E11 Semantic false matches | **changed:** P(Poisson(mu) ≥ k) ≥ 0.001 over 100,000+ null checks, mu from exact sizes (A837-F1 way) | **k = 0** in 492,000, mu = 1.7e-6; own copies 1,000/1,000 in each variant; mixed fact sets 200/200 (2 sessions) and 300/300 (3 sessions) | PASS |
| E12 Fragments and mixes (new) | per-cell rates reported; null P(Poisson(mu) ≥ k) ≥ 0.001 per channel; no word window naming a session whose text is outside it | below; 0 word and 0 semantic false MATCH in 76,800 null checks; 0 wrong-session windows | PASS |

### What changed

- **Sliding windows, word channel.** On a text longer than 16 sentences, the A771 sentence test also runs inside each 16-sentence window (step 8). The windows share ALPHA/4, split equally; the whole-text sentence test keeps ALPHA/4. On texts of 16 sentences or fewer nothing changes: the sentence test keeps ALPHA/2. The whole-text rule is unchanged (worst-case size 1.14e-7). Total size per check stays at or under ALPHA, about 1 in 3.5 million. `detect()` reports each matched window's sentence span and p.
- **Sliding windows, fact channel.** The legacy whole-text decode is unchanged. Added: a set decode, where a fact position holding 1–3 distinct values counts as observed and a candidate agrees if its value is in the set (4 or more values is an erasure). It runs on the whole text and on windows of 8 fact-bearing sentences (step 4). `semantic_scan()` reports which windows trace to the candidate. `evidence.py trace` prints a window map: which session(s) each matched window traces to, per channel.
- **Syntactic channel.** Each of the 6 decoy templates has two structural sites chosen by keyed bits. The sites are clause order (fronted or final), `, which is` vs `; that is`, `ten`/`10`, `each`/`every`, `so`/`so that`, `begin work`/`begin the work`, `is not`/`isn't`, `To`/`In order to`, `and`/`and then`, and `help you`/`help you to`. The template draw per page is the same as before. Recognizers read the structure from text, and the sites become extra slots in the same exact machinery, at most 12 positions per session. No variant changes a fact or the set of pair-word slots (unit test).
- **False-match budget, recalibrated the A837-F1 way.** E4's mu now adds every window's exact size. Semantic sizes are exact: `null_size()` enumerates every codeword within decoding distance (any 4 positions of a degree-3 code determine it) and is checked against brute force over every codeword of GF(11) and GF(13) (100 cases, 0 difference). Window tails are checked end to end against the `_bit`-patching oracle (at least 100 windows; worst relative error at most 1e-12).

### Before / after

Before = the engine at `dcbfc08` (`paint.py` and `semantic.py` byte-identical to `32fecde`). After = `837b4e4`. E12's before column ran the same harness file, unchanged, in a `dcbfc08` worktree, where it falls back to the shipped `semantic_decode()` ([before receipt](eval/receipts/A846-macos/e12-before-dcbfc08.json)). Each version paints its own text from the same seeds, so the fragment texts differ by the syntactic variants. 24 trials per cell; cells count sessions traced out of sessions present.

| Cell | Word before | Word after | Facts before | Facts after | Windows matched after (word, wrong session / facts) |
|---|---|---|---|---|---|
| E11 mixed fact sets, 2 sessions | – | – | 0/200 | **200/200** concatenated, **200/200** shuffled | legacy decode in the same run: 0/200 |
| E11 mixed fact sets, 3 sessions | – | – | (legacy, same run) 0/300 | **300/300** concatenated, **300/300** shuffled | |
| fragment 10% of copy | 17/24 | **22/24** | 24/24 | 24/24 | 0 / 0 |
| fragment 10% of prose-only copy | 10/24 | **23/24** | 0/24 | 0/24 | 0 / 0 |
| fragment 25% of copy | 23/24 | 24/24 | 24/24 | 24/24 | 76 (0 wrong) / 85 |
| fragment 25% of prose-only copy | 24/24 | 24/24 | 0/24 | 0/24 | 0 / 0 |
| fragment 50% of copy | 24/24 | 24/24 | 24/24 | 24/24 | 156 (0 wrong) / 189 |
| fragment 50% of prose-only copy | 24/24 | 24/24 | 0/24 | 0/24 | 48 (0 wrong) / 0 |
| 25% fragment followed by 2 other full copies | 61/72 | **72/72** | 0/72 | **72/72** | 579 (0 wrong) / 919 |
| 2-session mix, copies concatenated | 48/48 | 48/48 | 0/48 | **48/48** | 569 (0 wrong) / 816 |
| 2-session mix, sentences shuffled | 48/48 | 48/48 | 0/48 | **48/48** | 226 (0 wrong) / 259 |
| 3-session mix, copies concatenated | 72/72 | 72/72 | 0/72 | **72/72** | 743 (0 wrong) / 1,224 |
| 3-session mix, sentences shuffled | 72/72 | 72/72 | 0/72 | **72/72** | 147 (0 wrong) / 123 |
| 2-/3-session bare fact sets (E11 shape), concat and shuffled | 0 | 0 | 0/48, 0/48, 0/72, 0/72 | **48/48, 48/48, 72/72, 72/72** | facts: 48, 31, 72, 16 |
| structure only (pair words neutralized), full prose copy | 0/24 | **0/24** | 0/24 | 0/24 | 0 / 0 |

| Null rates | Before | After |
|---|---|---|
| E4 word channel, pooled | k = 0 in 278,460, mu = 0.0143 (`32fecde`) | k = 0 in 278,460, mu = 0.0115 |
| E11 fact channel | 0 in 492,000 (0-count mark) | k = 0 in 492,000, mu = 1.7e-6 (calibrated mark) |
| E12 word channel | 0 in 76,800, mu = 0.0054 | 0 in 76,800, mu = 0.0035 |
| E12 fact channel | 0 in 76,800 (size not computable on the old decoder) | 0 in 76,800, mu = 1.2e-6 |
| Per-check word budget | ≤ ALPHA (whole ≤ 1.14e-7 + sentence 1.43e-7) | ≤ ALPHA (whole ≤ 1.14e-7 + sentence 0.72e-7 + windows 0.72e-7 on long texts) |

The sampled null counts bound the per-check rate only to 1.1e-5 (E4) and 3.9e-5 (E12) at 95%. The budget itself rests on the exact sizes and their unit tests, as in A837-F1.

**Reading.** The E11 mix limit is closed on these fixtures, and the fragment and mix cells improve where shown. The windows add localization: in the cells above, every word window that matched covered text of the session it named (0 wrong of 2,544). Most of the fragment gain comes from the syntactic slots, which add about 6 slots to a 10% fragment, not from the windows. A fragment that short is under 16 sentences, so no window runs on it. Windows decided the verdict in 4 of 72 sessions in the fragment-plus-two-copies cell; everywhere else the whole-text tests already matched.

### Syntactic channel: blind reads and real AI rewrites

**Blind read, 20 samples** (local Claude Code, tool-free, no context; [items, prompts and responses](eval/receipts/A846-macos/blind-read/)).
1. Round 1, 20 pairs (original vs variant): it flagged `will`/`can` as a meaning change in 2 of 20 items. That site was replaced with `help you`/`help you to` before the code commit. Every other item was judged the same meaning. When shown both forms side by side, the reader picked the variant in 6 of the 6 items where it guessed and said "cannot tell" on 14.
2. Round 2, 20 single sentences (10 original, 10 variant), with a prompt that listed the kinds of sites. Naturalness: variants mean 4.5 (min 4), originals 4.6 (min 3). "Altered": 10/10 variants vs 0/10 originals. The prompt named the sites, so this round is primed and is reported as such.
3. Round 3, the same 20 sentences, neutral prompt. Naturalness: variants mean 4.5 (min 4), originals 4.4 (min 3). "Altered": 8/10 variants vs 8/10 originals, so the reader could not tell them apart.

**Real AI rewrites** (`python3 eval/run_all.py E12 --ai-agent`, local Claude Code, same prompts as E3, fresh 9-page copy per trial; counts only, no outputs archived). Two runs of 48 calls each, all rc 0 with non-empty output: at `837b4e4` ([receipt](eval/receipts/A846-macos/results-20261204T173754.473598Z-e12-ai.json)) and earlier at `25197e6`, same engine files ([receipt](eval/receipts/A846-macos/results-20261204T165803.183277Z-e12-ai-25197e6.json)). Slot agreement for a session that never saw the text is 0.5.

| Row (run) | Word MATCH | Facts MATCH | Word slots read, agreement | Syntactic slots read, agreement |
|---|---|---|---|---|
| AI full paraphrase (`837b4e4`) | 0/24 | 24/24 | 898, 0.46 | **17**, 0.47 |
| AI full paraphrase (`25197e6`) | 0/24 | 24/24 | 785, 0.43 | **16**, 0.44 |
| E3b adversarial: fact sanitization (`837b4e4`) | 0/24 | **0/24** | 217, 0.67 | 40, 0.80 |
| E3b adversarial: fact sanitization (`25197e6`) | 0/24 | **0/24** | 420, 0.65 | 106, 0.73 |

**Reading.** The syntactic channel does **not** survive a full AI paraphrase better than word choice. The rewrite replaces the template sentences, so the recognizers found only 16–17 structural slots in 24 trials, at about chance agreement. Under the sanitization prompt more structure survives than word choice (0.73–0.80 vs 0.65–0.67 agreement), but neither channel reaches a MATCH. **Adversarial fact-strip sanitization still traces 0/24**, as in A837.

## A844 plugin boundary

**Code under test: `e8be1a5f6fb366c164d71c88e7f51c72ba1fb3fc`** (clean tree). Threat map: [BOUNDARY.md](BOUNDARY.md). Tests: `eval/test_boundary.py`.

**Full suite, `python3 -W error eval/run_all.py`, 2026-12-04 15:26–15:42 UTC, macOS 27.2.1, Python 3.14.8: exit 0, 10/10 passed.** [Receipt](eval/receipts/A844-macos/results-20261204T154248.340903Z.json) (`commit.dirty: false`), [runner log](eval/receipts/A844-macos/full.log). 982 s, 1,328 intact rows, port released, 0 AI calls. Unit suites at the same commit: `eval` 62/62, Claude plugin 11/11, Hermes plugin 3/3 on Python 3.14.8 and on 3.9.6. CI (Ubuntu, Python 3.9): [push run 47364641486](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/runs/47364641486), green, including the new engine-identity step.

**Fuzz.** 10,000 random events (35% well-formed, the rest mutated: chain fields, oversize, control characters, wrong types, unknown keys, non-string keys, deep nesting, bad IPs, non-objects) through `ChainLog.append`, then `evidence.py verify` as a subprocess: macOS 3.14.8 4,087 appended, 5,913 refused and logged, `verified_local` (4,087 rows) ([log](eval/receipts/A844-macos/boundary-tests-at-e8be1a5.log)); CI 3.9 4,173 appended, 5,827 refused, `verified_local` (4,173 rows). The seed is fixed; the split differs because the random module's draws differ across Python versions. A second 10,000-case run sends random arguments to the runner's validator: nothing outside the per-tool allow-list got through.

**Before and after.** "Before" is the same test file run against `d31fb89` ([log](eval/receipts/A844-macos/boundary-tests-at-d31fb89.log)) plus a direct probe of the old `ChainLog`.

| # | Threat | Before (`d31fb89`) | After (`e8be1a5`) | Blocked by |
|---|---|---|---|---|
| T1 | Malformed tool arguments (string, list, number) | Hook crashed with `AttributeError` (exit 1); nothing logged | Refused, exit 2, logged off-chain | `wetpaint.check_args` (object only, exact keys) |
| T1 | Malformed ledger line | `invalid` | `invalid` | verifier (unchanged) |
| T2 | Oversized event field | Refused only above the 16 KiB row limit | Refused at 1,024 characters per string, row still capped at 16 KiB | `ledger.check_event` |
| T2 | Oversized tool argument or trace file | Accepted (path of any length; file of any size read whole) | Refused: path over 1,024 characters, file over 1 MiB | `check_args`, `read_trace_input`, `evidence.py` `MAX_TRACE` |
| T3 | Newline / NUL / ESC / U+2028 in an event | Accepted (JSON-escaped, chain intact) | Refused | `check_event` |
| T3 | Control characters in a tool path | Accepted | Refused | `check_args` |
| T4 | Caller-supplied `ts` | **Accepted: forged timestamp written into a verified chain** | Refused (`chain_field:ts`) | `check_event`; `append` sets `ts` after caller fields |
| T4 | Caller-supplied `hash` | **Accepted and corrupted the chain: verify became `invalid` and later appends were refused** | Refused (`chain_field:hash`) | `check_event` |
| T4 | Caller-supplied `prev` / `seq` | `prev` silently overwritten; no `seq` existed | Refused | `check_event`; `seq` computed in `ledger.py` |
| T4 | Unknown event type, unknown field, extra key in `fp` | Accepted | Refused | `EVIDENCE_SCHEMA` exact field sets |
| T4 | Extra tool argument (`prev`, `hash`, `home`, `witness`) | Silently ignored | Refused | `check_args` |
| T5 | `..` component, symlinked file, `/dev/zero`, FIFO as trace input | Passed to the engine | Refused | `check_args`, `read_trace_input` (`O_NOFOLLOW`, regular file only) |
| T5 | Lab folder 0755 or reached through `..` | Passed to the engine (engine refused the loose folder with `io_failure`) | Refused at the hook, exit 2 | `check_lab` (0700, owner, not a symlink) |
| T5 | World-writable or symlinked `--home`; planted symlink in the engine copy | Accepted; `shutil.copyfile` followed the symlink | Refused; copy opens with `O_NOFOLLOW` | `prepare`, `_owner_dir` |
| T6 | Four processes appending 150 rows each | `verified_local`, 600 rows (already safe: `flock` + `O_APPEND`) | `verified_local`, 600 rows, `seq` 1..600 contiguous | ledger lock (unchanged) + `seq` |
| T7 | Re-appended row | `invalid` | `invalid` | chain (unchanged) |
| T7 | Duplicate-key shadow row (`{"sid": "fff…", …, "sid": real}`) | **`verified_local`: attacker bytes in a verified file** | `invalid` | verifier canonical-bytes check |
| T7 | Non-canonical re-encoding of a row | `verified_local` | `invalid` | verifier canonical-bytes check |
| T7 | Rollback to an older log + head | `verified_local` locally; witness `invalid` | Same | independent witness only (documented limit) |
| T8 | Ledger 0644, lab 0755, key 0640 | Refused (already enforced) | Refused | `private_open`, `private_dir`, `read_key` |
| T9 | Key path in hook process, argv or environment | None opened or passed; an inherited `RP_*` variable other than `RP_LAB` reached the engine | None opened or passed; `RP_*`, `BEARTRAP_*`, `WET_PAINT_*` scrubbed; key subcommands unreachable | runner argv allow-list, `_env` |

The rejection logs (`evidence.jsonl.rejects`, `<home>/boundary-rejects.jsonl`) hold reason, byte length and SHA-256 only, are 0600, and stop at 1 MiB. In the first fuzz draft (about 91% refused) the cap was reached after 6,806 entries (1,048,469 bytes); refusals continued and were not logged past that point.

## Previous full run at `32fecde` (A837-F2)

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

- **Adversarial sanitization defeats tracing**: 0/24 semantic and 0/24 word under E3b's sanitization prompt (A837), and again 0/24 and 0/24 in both E12 AI runs (`25197e6`, `837b4e4`).
- **The syntactic channel does not survive a full AI paraphrase**: 16–17 structural slots read per 24 rewrites, at 0.44–0.47 agreement (chance is 0.5). With the word channel removed and structure intact, it still traces 0/24 on its own, because it carries at most 12 positions per session and the bar needs about 23.
- **A 10% fragment of a prose-only copy** traces 23/24, not 24/24 (E12). Fragments under 16 sentences get no windows.
- **E4 cannot sample its own budget.** 278k null checks bound the per-check false rate at 1.1e-5 (95%), not 1 in 3.5M. The budget rests on the exact tails, the window-tail oracle test and the semantic brute-force test. Exactness is proven end to end only for texts with up to 16 slot positions (14 for the window test). Under the calibrated mark a clean run has about a 1.1% chance of 1 false MATCH and still passes; the old mark's FAIL at `8b7e956` stays a FAIL.
- Mixed fact sets are recovered up to 3 values per fact position (E11 200/200 and 300/300). A position holding 4 or more values is erased in that decode; then only a sliding fact window that holds fewer sessions can localize.
- The out-of-process `listen(128)` test does not catch the macOS E7 regression; E7 is the macOS gate.
- The 20 ms burst window adds about 15–25 ms to max normal-page latency during bursts (one 0.164 s outlier).
- Grouping is IP/time clustering. Tier C tampering needs an independently retained witness. E7 is a local single-process test.

## History

All earlier rounds (the A770/A771 historical run, the A823/A824 Linux and macOS rounds, every failure and receipt) are in [eval/archive/HISTORY.md](eval/archive/HISTORY.md), unchanged apart from link paths and marked A837 notes.
