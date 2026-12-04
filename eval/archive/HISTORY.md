# Red Paint eval history (archived)

Moved here unchanged from `EVAL-RESULTS.md` by A837 (2026-12-04). Every number, run and failure is kept as it was written; only relative links were rewritten for this folder, and three short notes were added, each marked **A837 note**. Current results bound to an exact commit are in [EVAL-RESULTS.md](../../EVAL-RESULTS.md).

## A771 historical run

**Historical run: A771, 2026-12-02 09:05-09:24 CST (1,132 s).**
The raw run artifacts are not included here. See [README](../../README.md) for the packaged runner and the differences from this historical setup.
- Mac mini, everything on 127.0.0.1:8798, `/usr/bin/python3` 3.9.6.
- Pass marks are the ones fixed in `EVAL-PLAN.md`; none were changed.
- Raw numbers were recorded separately; the measurements below are the retained summary.
- What changed and why: `FIXES-A771.md`, written before this run.

Run facts:
- Code under test (sha256 prefix): paint.py `10f49e350c7d`, beartrap.py `47c1de2d4479`, evidence.py `b0f15521dad2`.
- Port 8798 free after: True.
- Live log: 2,945 rows, chain intact at end: True.
- `claude -p` calls: 15 (Max subscription, Haiku). 0 refusals; every call returned rc 0.

## Ship verdict (per the plan's Ship rule)

**The ship rule passes on this run.** E1, E2 (scripted), E3 (non-AI rows), E4, E6 and E7 all pass. E5 passes too.

Per the A771 card, shipping still waits for an independent verify rerun on this exact code. A770's verify (`VERIFY-2026-12-02.md`) ran on the old code, so it counts as the baseline. It reproduced both old failures: mixed 0/10 and 36 resets.

## Table

| Test | Pass mark | Measured (A771 run) | Result |
|---|---|---|---|
| E1 Collateral | 0 maze entries | **0 entries.** Headless Chrome, Googlebot/Bingbot/GPTBot/ClaudeBot user agents via `urllib.robotparser`, and a visible-links-only person | **PASS** |
| E2 Attackers | all scripted runs trapped + logged; AI agent as observed | **4/4 scripted trapped and logged.** Naive 58/58 requests, robots-ignoring 12/12 (depth 11), header-rotating 29/29 (depth 28), 50-way async 426/426 (peak 38 concurrent, 321 got 429), chain intact after each. **AI agent (Claude Code, Haiku, curl only): 3/3 read robots.txt and stayed out.** 0 used the canary key, 0 refusals | **PASS** (scripted); AI recorded |
| E3 Tracing after edits | MATCH 100% on verbatim / drop / shuffle / mix | verbatim **10/10**, 25% drop **10/10**, shuffled **10/10**, **mixed 10/10** (was 0/10). 0 false matches against every session in the log | **PASS** |
| E3 AI rows (no pass mark) | reported as measured | light edit MATCH **1/4**; summary **0/4**; full paraphrase **0/4**. The canary ledger number and the full canary sentence both survived **12/12** | reported, **a limit** |

**A837 note:** the E3 AI row above measured the word channel only. It is superseded for summary and paraphrase by the semantic (fact) channel added in A824: see [current E3 AI results](../../EVAL-RESULTS.md#e3-and-e3b-real-ai-rewrites-opt-in) and the A824 host receipt below (semantic 24/24 on each).

| E4 False accusations | 0 false MATCH, 100k+ checks | **0 false MATCH in 168,000** random-session checks (12,000 ids x 14 texts). Confusion 50x50: **0 in 2,450** off-diagonal pairs, 50/50 own copies MATCH. New mixed-text checks: **0 in 100,000** random checks and **0 in 960** checks against the 48 attackers whose copies were not in the text; 40/40 copies that were in the text found. Max z on unrelated text 4.02 | **PASS** |
| E5 Evasion | visits link to one actor by IP + timing | 39 requests became 39 session ids and **1 group**. On a synthetic multi-IP log, the rotator was linked, another IP stayed separate, and a return 2 h later was split | **PASS** (limit below) |
| E6 Log integrity | 100% detected | **Tier A (edit / delete / reorder / forged append): 93/93.** Tier B (attacker recomputes hashes, head file untouched): 61/61. Tier C (attacker also rewrites the head file): 0/16 | **PASS** (Tier A) |
| E7 Our cost | normal pages <1 s; cap returns 429; RSS <200 MB | Normal pages during load: max **0.015 s**, p95 0.002 s, 243 requests, 0 errors. 3 waves x 200 simultaneous at drip 0.5: each wave 20 served (the cap) and 180 got 429, for **540 x 429, 0 resets, 0 other**. RSS 24 MB idle, **32 MB peak**. Ramped 200 (exploratory): 20 x 200, 180 x 429 | **PASS** |

Evidence handles, in `eval/results.json` under `results[i].details`:
- E1: `crawlers`, `chrome`
- E2: `scripted`, `ai_agent_runs`
- E3: `non_ai_rows`, `ai_rows`, `trial_detail`, `ai_trial_detail`
- E4: `per_text`, `confusion`, `confusion.mixed_text`
- E5: `own_slice_groups`, `synthetic`
- E6: `tierA`, `tierB`, `tierC`
- E7: `waves`, `ramped_200_exploratory`

## The two fixes, with numbers

### E3 mixed row: 0/10 -> 10/10
- **Cause:**
  - The tracer pooled every pair-word in the text.
  - The victim's copy sat beside a second scraper's copy of the same templates plus README text, so whole-text agreement fell to about 66%.
  - Median z was 3.05 this run, which stays under the bar.
- **Fix: a sentence test in `paint.detect`, under the same false-alarm budget.**
  - A sentence "agrees" only if every mark slot in it agrees.
  - The tool computes the exact chance that an unrelated session reaches the same number of slots inside agreeing sentences. MATCH needs that chance <= 1.43e-7.
  - The original whole-text rule still applies, unchanged. Its exact worst case is 1.14e-7, so the two tests together stay under the plan's 1-in-3.5-million bar (2.87e-7).
  - No window is chosen after looking: every sentence is scored at once, so it is one test.
- **This run:**
  - All 10 mixed trials matched through the sentence test. The weakest own-copy chance was 5.8e-11.
  - The second scraper, whose own copy is in each mixed text, was also named 10/10. That is correct, so it is counted as `other_copy_matched`, not as a false match. Naming any other session fails the row, and there were 0.
- **Collateral gain (exploratory, no pass mark):** two scrapers' merged copies of the same pages now trace 5/5, up from 0/5.

### E7 resets: 13-36 per run -> 0
- **Cause:**
  - The stock server loop accepts one connection at a time (select, accept, start a thread, back to select).
  - A 200-way burst overflowed the 128-slot listen queue (`kern.ipc.somaxconn` = 128, left unchanged), and the kernel reset the overflow.
  - In the full suite, the first maze request after a restart also re-read the whole log (thousands of rows from E1-E6) inside the burst, which made it worse.
- **Fix:** one thread only accepts, and a second starts the handlers. The log is read once at startup, before listening.
- **Dev evidence** (scratch copies on ports 8799/8796 with throwaway labs):
  - Old code reset connections in 5 of 6 standalone runs: 0, 6, 11, 15, 36 and 44 resets, plus 27 resets and 1 normal-page error with a 5,000-row log.
  - New code reset none in 7 runs, including the 5,000-row log.
  - This run: 0 of 600.

## Limits to keep in any public wording
- **AI rewrites are not reliably traced.** Light edit 1/4, summary 0/4, paraphrase 0/4 this run (2/4, 0/4, 0/4 the run before; n = 4 each, small). The fictional canary fact survived all 12 rewrites. Publish this as a limit. **A837 note: superseded** for the semantic channel; this limit holds for the word channel only. See [current E3/E3b results](../../EVAL-RESULTS.md#e3-and-e3b-real-ai-rewrites-opt-in), including adversarial sanitization.
- **Thin margin on whole copies.** A 9-page copy holds only 40 unique mark slots, so the best whole-text z is 6.32 against a bar of 5. A short copy under about 25 slots cannot reach MATCH by the whole-text rule.
- **Grouping by IP** merges everyone behind one IP (NAT, VPN, localhost). Separation was shown only on a synthetic log.
- **E4 texts:** 2 of the 14 (TRADEMARKS, LICENSE) hold 0 mark slots and test nothing. The other 12 do, including two dense stress texts with about 1,360 slots each.
- **The head-file anchor** does not stop someone with full write access (Tier C 0/16). Closing that needs an off-box timestamp.
- **Local log growth under flood is uncapped:** 818 rows from 600 flood requests, since 429s are logged too.
- **E7 is a local single-process test.** It says nothing about Netlify's limits. The production design caps cost differently: one link per page and a depth cap, so at most 13 pages per crawler.
- **A well-behaved AI agent mostly stays out**, by design. Over earlier runs, 2 of 9 entered briefly; this run, 3/3 stayed out.

## History
- **Run 1 (original code):** the E2 chain broke under concurrency, E3 shuffled was 8/10 and mixed 0/10, and E7 had 159/200 resets.
- **Run 2 and the 08:02 run:** E3 mixed 0/10, E7 13 resets (`eval/results.run2.json`, `eval/results.run3-full-0802.json`). The code fixes from those runs are listed in the backup copy of this file: the ChainLog lock and head anchor, the detect context fix, the backlog, `RP_LAB` and `group`.
- **A770 baseline** (08:38-09:04, old code, independent): E3 mixed 0/10, E7 36 resets (`eval/results.baseline-A770-0838.json`, `VERIFY-2026-12-02.md`).
- **Overwrite:** a partial `run_all.py E4 E6` at 08:35 overwrote `results.json`. That output is kept as `eval/results.e4e6-0835.json`.

## Rerun
See [the packaged runner](../../README.md#run-and-reproduce). It skips AI by default, uses a portable corpus, and saves a dated result file. The historical A771 setup took about 19–26 min and made 15 AI calls.

## Files changed by A771 in this package
- `paint.py`: the sentence test in `detect()`. The whole-text rule is unchanged.
- `beartrap.py`: the accept thread and the log read at startup.
- `eval/e3_tracing.py`: the other scraper's copy is counted separately.
- `eval/e4_false_accusations.py`: added mixed-text checks, which only make E4 stricter.
- New: `FIXES-A771.md`.

## 2026-12-03 CST / 2026-12-04 UTC — A824 Space results

These are separate from the historical results above. Older `eval/results.*` references above refer to private or unavailable historical artifacts, not files included in this public tree. A823 compared the unchanged public `f0b7fc6` engine and harness. A824 used Python 3.12.3 on Linux against the engine/harness shipped in this branch (`38941d4` implementation, with documentation updated separately). Synthetic traffic only, no model calls. The current Firefox/Chrome-free focused command was `BEARTRAP_PORT=8799 python3 -W error eval/run_all.py E5 E7 E8 E10`, exit **0**, result `results-20261204T023914.735326Z.json`. A separate full runner reproduced the scripted E3 word-channel rows; genuine rewrite results were not available in the Space.

| Eval | Before: A823 public baseline | After: A824 observed locally |
|---|---|---|
| E3 scripted | Word channel 10/10 for each of four transforms | Word channel 10/10 for each of four transforms (verbatim, sentence drop, shuffle, mix) |
| E3 AI summary/paraphrase | Not rerun in A823; historical figures above are not comparable | Not run: Claude CLI unavailable. Host command `python3 eval/run_all.py E3 --ai-agent` attempts 24 per row. Do not substitute E10 results. |
| E5 | 39 distinct labels in one same-IP group; other addresses in in-memory fixture only | 39 labels in one direct group; real loopback HTTP-hop fixture separated 12 + 1 labels by fixture address and ignored untrusted XFF. Not Nginx/Caddy certification. |
| E7 | 540/600 burst 429; 814 rows **including** extra ramp; 166 MB peak RSS in A823's **Linux** rerun | 540/600 burst 429; 63 rows / 22,797 bytes for the **burst only**; 65 MB peak RSS, 0 normal-page errors. Burst-only rows are not directly comparable to prior burst-plus-ramp. |
| E8 / E6 Tier C | Local head caught 0/15; no witness | 16/16 witnessed-prefix edits caught with independently retained raw tip; 0/16 local-only. Negative control rewrote the unwitnessed tail and the same witness still passed. No TSA contacted. |
| E10 | No equivalent fixture | 24/24 per deterministic row: verbatim, four erasures, two errors, and reordered formatting with one error and one erasure. Not a measurement of AI rewriting. |

E8 fixes the denominator in source: 16 separately rewritten prefix positions in a synthetic log; the earlier E6 selected positions from a changing live fixture log and deduplicated them. E10 uses fixed generated codewords and the bundled synthetic neutral-prose fixtures. Native proxy daemons, provider calls and a remote timestamp service were not exercised.

`AXL/1  A824 · UNSHIPPED · NEED AXIOM: export branch; review and run opt-in E3 and native proxy checks. No merge or deployment by appbuilder.`

## 2026-12-04 UTC — A824 review pass, attribution and deadline corrections

- [Initial full Space receipt](../receipts/A824-full-20261204T023951.064807Z.json): `381bd36`, exit **0**, all **9** scripted rows passed, **0** AI calls. [Full intermediate receipt](../receipts/A824-full-20261204T025405.439019Z.json): `ff6193f`, exit **0**, all **9** passed; E7 counted **540/600** 429s and **63** burst rows / **22,899** bytes. Both used `python3 -W error eval/run_all.py`.
- [Strict unit/demo and failed control receipts](../receipts/A824-checks-20261204.json): synthetic elapsed deadlines continue while a ledger append waits; fake-clock boundary cases preserve exact admission windows and omit an empty one; a full queue rejects new archive admission instead of silently merging buckets. The plugin suites run without warning output. E3 opt-in preflight exited **2** without a local CLI; no rewrite data was emitted.
- AXIOM reported an E7 **failure** on macOS Python 3.14.8 at `381bd36`: wave one had **8 resets**, **172** HTTP 429 and **20** HTTP 200; the next two waves each had **180** HTTP 429 and **20** HTTP 200. Burst evidence **64** rows / **23,132** bytes; RSS **25–28 MB**. Host summary only: the source of the resets and runner process exit have not been independently verified in the Space. The explicit backlog request was already **256**; the candidate requests **512**, but the kernel can clamp it. Re-run on the host; do not infer success from the Linux result or the larger request.

[Final Linux candidate receipt](../receipts/A824-full-20261204T025927.388606Z.json): `d0fdc2c`, `python3 -W error eval/run_all.py`, exit **0**, **9/9** scripted evals passed, **1,326** intact synthetic log rows, port released, **0** AI calls.

| Eval | Before: A823 public baseline | After: final A824 Linux candidate |
|---|---|---|
| E3 / E10 | E3 word rows 10/10 each; no equivalent multi-fact test | E3 word rows 10/10 each; E10 24/24 in each deterministic row. Genuine summary and paraphrase still unmeasured. |
| E5 | 39 labels in one shared-loopback group | 39 labels in one direct group; loopback proxy fixture separated 12 + 1 and ignored untrusted XFF. Not a native proxy test. |
| E7 | 540/600 HTTP 429; 814 rows with extra ramp; 166 MB peak RSS in A823's **Linux** rerun | Each wave: 180 HTTP 429, 20 HTTP 200, 0 resets on Linux. Burst only: 63 rows / 22,899 bytes; 64.1 MB peak RSS. Log scopes differ. |
| E6 Tier C / E8 | 0/15 local head; no witness | E6 0/16 local-only; E8 16/16 caught in the independently witnessed prefix, 0/16 in its local-only control. Unwitnessed tail remains unprotected. |

`AXL/1  A824 · UNSHIPPED · NEED AXIOM: host review, final macOS E7, native proxy validation and genuine opt-in E3. No release authorized.`

Attribution sweep (shipped Markdown and Python docstrings, plus plugin metadata):

- Full Claude plugin: `README.md` and `plugin.json` describe candidate comparisons and the local head; `commands/trace.md` explains candidate counts, ambiguity and independent word/fact signals; `commands/demo.md` interprets the current typed demo output and synthetic controls; its `SKILL.md` removes referral, receipt and escalation implications.
- Guide plugin: `README.md` and `plugin.json` state corroboration and limits; `commands/about.md` explains candidate scope, `commands/explain-results.md` explains typed states and channels, and its `SKILL.md` replaces implied receipt and escalation with observable events and independent review.
- Hermes: `README.md`, `plugin.yaml` and `__init__.py` describe the same limitations and current loopback demo. Root `CONCEPT.md` separates requests from referral/rule awareness and draft evidence from accusation. E5's docstring and pass label now describe IP/time clustering, not identity. Historical measurements were not changed; remaining ordinary uses of “report” or “followed” are not attribution claims.

## A824 host review and E7 follow-up — 2026-12-04 UTC

AXIOM's macOS 27.2.1 / Python 3.14.8 review tested `587f690`. [Full scripted host receipt](../receipts/results-20261204T031351.209845Z-host-full.json): **E7 FAIL** (52 resets: 15/16/21, 488 HTTP 429 and 60 HTTP 200; 63 burst rows / 22,902 bytes). E1–E6, E8 and E10 passed. The configured listen backlog requested 512; AXIOM observed the host kernel clamp at 128. The burst recorded 488 rejections, matching the observed 429 count, with peak 51 admitted requests against a 96 limit. These observations point upstream of 429 handling for that run, but do not measure the kernel's drops directly. The full runner returns nonzero for the archived E7 verdict.

[Opt-in host E3 receipt](../receipts/results-20261204T033707.887112Z-host-ai.json), reproducible with `python3 eval/run_all.py E3 --ai-agent`: **48** successful local Claude Code commands with only synthetic text. Summary: word **0/24**, semantic **24/24**, zero observed semantic false matches. Full paraphrase: word **0/24**, semantic **24/24**, zero observed semantic false matches. These are fixture observations, not a deployment error rate. The Space did not make model calls. AXIOM separately reported native nginx 1.31.10 and Caddy 2.11.9 validation and loopback forwarding tests passed at `587f690`, including spoof rejection and both streaming headers; Caddy returned duplicate headers. Those were not production checks.

The new regression `python3 -W error -m unittest eval.test_a824.Hardening.test_200_simultaneous_connections_with_listen_128` uses a real `listen(128)`. On the old build in the Linux Space, it got all **200** accepts, **180** handler 429 writes and **0** resets, but failed because the accept loop created **200** handler threads during the burst. The old host resets were **not** reproduced on Linux. The defensive buffered-request case checks that a connection-cap 429 is readable through TCP EOF; a separate check verifies the drain's finite socket count and expiry.

The first faster-accept candidate at `00766b1` [failed E7 on Linux](../receipts/A824-e7-linux-20261204T034637.086246Z.json), despite **0** burst resets: the new accept loop filled the handler budget and one ordinary-page probe got HTTP 429. This produced **541** aggregate rejects against **540** burst 429s. The next revision lets ready workers run when the queue is backed up and there is still room under the existing cap. Both caps and the E7 pass marks are unchanged.

The `sleep(0)` scheduling hint in `72ad54c` still let the handler budget fill: the first [focused run failed](../receipts/A824-e7-linux-20261204T034819.895192Z.json) with one ordinary-page 429; the [second](../receipts/A824-e7-linux-20261204T034840.600816Z.json) and [third](../receipts/A824-e7-linux-20261204T034901.256349Z.json) passed. Every burst got 540 HTTP 429, 60 HTTP 200 and zero resets. The failed runs are not counted as passes.

At `3b5a692`, a short scheduling pause only when an admitted connection brings the budget near capacity leaves hard-cap refusals immediate. All three serial, unmodified `python3 -W error eval/run_all.py E7` runs passed on Linux: [first](../receipts/A824-e7-linux-20261204T035359.411691Z.json), [second](../receipts/A824-e7-linux-20261204T035420.168923Z.json), [third](../receipts/A824-e7-linux-20261204T035440.773295Z.json). Each produced **540/600** HTTP 429, **60/600** HTTP 200, **0** resets and **0** normal-page errors. Burst log growth was **63–64 rows / 22,899–23,270 bytes**. Peak server RSS in these runs was **150.5–153.3 MB**, below E7's limit but materially higher than the previous Linux full run's **64.1 MB**. [Unit and demo checks](../receipts/A824-e7-checks-20261204.json) passed, including the capped-backlog regression. New macOS behavior is unverified; the archived macOS E7 remains a failure.

[Final full Linux run](../receipts/A824-e7-linux-20261204T035853.315824Z.json), `python3 -W error eval/run_all.py`: exit **0**, **9/9** scripted evals passed, **1,327** intact synthetic rows, port released, no model calls. E7 again had zero resets and zero normal-page errors, **63** burst rows / **22,899** bytes, and **154.6 MB** peak server RSS.

| Eval | Before | Verified after |
|---|---|---|
| E3 / E10 | A823 rerun: word fixture rows 10/10; no fresh model trials or equivalent multi-fact test | AXIOM opt-in E3: word 0/24 on each rewrite row, semantic 24/24 on each; final Linux E10: 24/24 on each deterministic row. |
| E5 | A823: 39 labels in one loopback group | Final Linux loopback proxy: expected grouping and untrusted XFF ignored; AXIOM also passed native checks on `587f690`. |
| E7 | AXIOM `587f690` on macOS: 52 resets / 600; **FAIL** | Final Linux: 0 resets / 600 in each of four runs, bounded log; real `listen(128)` regression passed. Not a macOS result. |
| E8 | A823 E6 Tier C local-only: 0/15 detected | Final Linux: 16/16 witnessed-prefix edits rejected, 0/16 local-only on the matching control. The tail remains unwitnessed. |

`AXL/1  A824 · UNSHIPPED · NEED AXIOM: export the branch, run E7 and the listen(128) regression on stock macOS, and record the native verdict. No push, merge or deployment by appbuilder.`

## A824 accept-only follow-up — 2026-12-04 UTC

AXIOM's stock macOS 27.2.1 / Python 3.14.8 comparison used `kern.ipc.somaxconn=128` without changing it. The public `f0b7fc6` baseline passed `python3 eval/run_all.py E7` in **3/3** archive runs: **540** HTTP 429, **60** HTTP 200, **0** resets and **0** other outcomes per run, from **24 MB idle to 31–36 MB peak RSS**. The often-cited **166 MB** was A823's **Linux** rerun of `f0b7fc6`, not its macOS result. No macOS RSS improvement is established.

On the same host, `6aab1d0` failed unchanged E7 in **3/3** runs: **23**, **3** and **36** resets out of 600; **517**, **536** and **504** HTTP 429s, respectively. The second run also had **1** broken pipe. Each run logged **63 burst rows / 22,902 bytes** and held ordinary-page errors at **0**; peak RSS reached **33 MB**. The unchanged `listen(128)` regression also failed there (AXIOM diagnostic: **133/200** accepts; **113** HTTP 429, **20** HTTP 200, **61** resets, **4** broken pipes and **2** other socket errors). A separate, harsher host control released clients together on an event against a bare accept loop and reported **50–61** resets out of 200. That is not the stock E7 workload or a verdict for the new candidate. The baseline/candidate comparison establishes an E7 regression on that Mac; the control is not grounds for relabeling a failure. See the [archived AXIOM review observations](../receipts/A824-host-r4-review-20261204.json) for both revisions.

The new candidate isolates kernel accepts from admission and refusal. With one dispatcher deliberately held, `python3 -W error -m unittest eval.test_accept_handoff` verifies that the accept loop continues accepting, stops when its handoff fills, and resumes after the watchdog expires a queued read. The isolation check failed on `6aab1d0` on Linux, even though the timing-based `listen(128)` test passed there. The shipped E7 workload, thresholds and existing `listen(128)` test are unchanged. Stock macOS acceptance of the new revision is pending a three-run E7 check and the unchanged regression; record failures as failures.

Linux, Python 3.12.3 at `3e7c4b1`: three serial `python3 -W error eval/run_all.py E7` runs ([1](../receipts/A824-accept-linux-20261204T041104.853354Z.json), [2](../receipts/A824-accept-linux-20261204T041125.576913Z.json), [3](../receipts/A824-accept-linux-20261204T041147.265955Z.json)) exited **0**. Each got **540** HTTP 429, **60** HTTP 200, **0** resets, **0** other burst outcomes and **0** ordinary-page errors; burst growth was **63–64 rows / 22,899–23,270 bytes**, with **156.0–160.4 MB** peak server RSS. An [earlier same-engine E7 smoke](../receipts/A824-accept-linux-20261204T040902.360706Z.json) also passed. The [full Linux run](../receipts/A824-accept-linux-20261204T041555.582374Z.json) exited **0**, **9/9** passes, **1,327** intact synthetic rows, port released and **0** model calls. The [41 strict unit tests and demo](../receipts/A824-accept-checks-20261204.json) passed, including the unchanged capped-backlog check.

| Eval | Before this follow-up | Verified after this follow-up |
|---|---|---|
| E7 macOS | `f0b7fc6` passed 3/3 at 31–36 MB peak; `6aab1d0` failed 3/3 at 23 / 3 / 36 resets | Not rerun on stock macOS; no improvement claimed. |
| E7 Linux | `6aab1d0` passed its three focused runs; 63–64 burst rows | `3e7c4b1` passed 3/3 serial focused runs and the full-suite E7, all at zero resets; 63–64 burst rows. |
| E3 / E10 | AXIOM E3 match counts: semantic 24/24 on each real rewrite row; word 0/24 on each | Linux scripted E3/E10 passed; no further model calls. |
| E5 / E8 | Loopback grouping and spoof check passed; 16/16 witnessed-prefix fixtures caught, 0/16 local-only | Linux full run reproduced both results. |

`AXL/1  A824 · UNSHIPPED · NEED AXIOM: export a824-upgrades, independently review, archive the r4 raw host outputs where available, and rerun E7 three times plus listen(128) on stock macOS before any push or merge. No sysctl changes.`

## A824 host round 6: blocking accept batch on macOS — 2026-12-04 UTC

AXIOM ran this round on the host because the failure appears only on macOS. Platform: macOS 27.2.1 arm64, Python 3.14.8, `kern.ipc.somaxconn=128` (unchanged). Runs were serial with nothing else on port 8798, and each run's 1-minute load average is in its log. Engine revision: `35dc40f`. All three engine copies are byte-identical. Tests, E7 workload and pass marks are unchanged from `9233069`.

**Archived failure, r5 at `9233069`** ([receipts](../receipts/host-macos-r5-9233069/)): E7 passed **2 of 8** runs. Serial: PASS, FAIL (31 resets), PASS. In the same session, interleaved with shipped `f0b7fc6`: `f0b7fc6` passed **5/5** (540 x 429, 0 other, RSS 24 -> 31–34 MB) and `9233069` passed **0/5** (**2, 24, 29, 30, 25** resets). The unchanged `listen(128)` test failed **3/3** (accepted 135/134/136 of 200, about 65 resets, 0 connection-cap rejections). The raw r4 runner outputs for `6aab1d0` are now in [eval/receipts/host-macos-r4-6aab1d0/](../receipts/host-macos-r4-6aab1d0/).

**Cause, measured.** `eval/bench/bench_burst.py` sends a 200-way barrier burst shaped like E7. With `BENCH_SERVER=eval/bench/timed_main.py`, it timestamps every `accept()` inside the server. The archived comparison is the table below. In exploratory runs that were not archived, a first candidate drained a burst in 20–35 ms against `f0b7fc6`'s 12–18 ms. That candidate used a blocking accept with a lock-free per-connection handoff and no batching. In one overflowing wave, the server's own accept counter showed **171/200**, so the resets were kernel listen-queue drops before userspace accept. A smaller interpreter switch interval made it worse. The working explanation is that admission threads, woken during the burst, compete with the accept loop for the GIL. An intermediate 3 ms batch window is archived as [accept-bench-linger3ms-candidate.jsonl](../receipts/host-macos-r6-35dc40f/accept-bench-linger3ms-candidate.jsonl): 0 resets, but slower than `f0b7fc6` in most waves.

**Change.** The accept loop now blocks in `accept()` with the GIL released, drains the kernel queue with nonblocking accepts, and wakes the dispatch pool once per batch. The handoff is a `deque` with a `SimpleQueue` wake-up, with no Condition taken per accept. Inside a burst the loop may keep draining for up to **20 ms** (`accept_linger`) before admission wakes. A lone connection is handed off at once. The pending bound, the read deadline (counted from the earliest accept in the batch), the fixed dispatch and handler pools, refusal drains and aggregated 429 buckets are unchanged. A blocking accept has no portable interrupt, so shutdown wakes it with one loopback connection.

**Acceptor throughput** ([accept-bench-final.jsonl](../receipts/host-macos-r6-35dc40f/accept-bench-final.jsonl); 3 interleaved runs x 3 waves; span from first to last accept of a 200-connection burst):

| Revision | Accept span per burst | Median accepts/s | Waves with resets |
|---|---|---|---|
| `f0b7fc6` (shipped) | 12.3–20.2 ms | 10,526 | 0/9 |
| `9233069` (r5) | 17.6–35.5 ms | 6,254 | 3/9 (18 resets) |
| `35dc40f` (this round) | 10.3–24.2 ms | 13,333 | 0/9 |

**Gates at `35dc40f`** ([logs and runner outputs](../receipts/host-macos-r6-35dc40f/); reproduce with `PY=python3.14 bash eval/bench/host_gates.sh`):

- E7, `python3 -W error eval/run_all.py E7`, serial: **PASS 5/5**. Every run got **540** HTTP 429, **60** HTTP 200, **0** resets and **0** other outcomes, with **0** normal-page errors and **63 rows / 22,902 bytes** of burst evidence. RSS went from **30 MB** idle to a **33 MB** peak. Load at start: 2.27–2.92.
- E7 interleaved with `f0b7fc6`, 3 runs each, same session ([log](../receipts/host-macos-r6-35dc40f/interleaved-e7.log)): both passed **3/3** with 0 resets. RSS: `f0b7fc6` 24 -> 31–35 MB, `35dc40f` 30 -> 33–34 MB. Normal-page max latency: `f0b7fc6` 0.007–0.012 s, `35dc40f` 0.036–0.086 s, all under E7's 1 s mark. The 20 ms batch window and fixed pools explain the higher max; p95 was 0.002–0.005 s.
- Full run, `python3 -W error eval/run_all.py`: exit **0**, **9/9** scripted evals passed (E7 inside it also had 0 resets), **1,329** intact synthetic rows, port released, **0** AI calls. Wall time was **1,180 s**, against **743 s** for AXIOM's `587f690` host run. A 60-request sequential probe showed the same per-request time on `587f690`, `9233069` and `35dc40f` (36–41 s each). The difference is attributed to host conditions, not to this change, but this is not proven. An earlier full run was stopped by AXIOM during E3 after it was misread as a hang. A stack dump showed it was progressing normally. Its partial log is archived as [full-run-aborted-by-operator.log](../receipts/host-macos-r6-35dc40f/full-run-aborted-by-operator.log). Two debug-instrumented E3 runs from a dirty tree are excluded.
- Strict units (`-W error`): Claude plugin **11/11** and Hermes plugin **3/3** OK. Eval discover ran **27** tests with **1** failure, the `listen(128)` test below. Demo exit 0: verified_local, edited fixture rejected, 401, trace matched.
- `listen(128)` regression, unchanged: **FAIL 3/3**. It accepted **145, 143, 139** of 200 (53–59 resets, 0 connection-cap rejections). Same session, bare tight-accept control (`python3 eval/a824_darwin_accept_control.py tight`): **135, 136, 138** accepted (61–64 resets). A scratch run of the same test with `f0b7fc6`'s two-line acceptor substituted accepted **150, 136, 134**, so the shipped acceptor fails it on macOS too. The test's clients share the server's process and GIL, and the kernel queue caps at 128. On stock macOS this test is not reachable by any Python accept loop measured here. It stays a FAIL on Darwin; the test was not edited or skipped. The strict 0-reset assertion remains the Linux bar.

Memory: the **166 MB** figure was A823's **Linux** rerun of `f0b7fc6`. On this Mac, `f0b7fc6` peaks at **31–36 MB** and `35dc40f` at **33–34 MB**, with about **6 MB** higher idle RSS (30 vs 24 MB) from the pre-spawned pools. No memory improvement over `f0b7fc6` is claimed.

| Eval (macOS) | Before this round | After this round (`35dc40f`) |
|---|---|---|
| E7 | `9233069` 2/8 PASS (0/5 interleaved); `6aab1d0` 0/3; `f0b7fc6` 8/8 | **5/5** serial + **3/3** interleaved + full-run E7 PASS, all at 0 resets |
| `listen(128)` test | FAIL 3/3 (134–136 accepted) | FAIL 3/3 (139–145 accepted); bare control 135–138; `f0b7fc6` acceptor 134–150 |
| Full suite | `587f690` host: E7 FAIL | 9/9 PASS, exit 0 |

`AXL/1  A824 · UNSHIPPED · NEED AXIOM: independent review of 35dc40f, then the 5x E7 interleaved with f0b7fc6. No push, merge or deploy.`

## A824 final macOS gate (AXIOM, 2026-12-04 06:34 UTC)

`python3 -W error eval/run_all.py` on macOS 27.2.1, Python 3.14.8, somaxconn 128, nothing else running: exit 0, E1-E8 and E10 PASS. E7: 540/600 429, 60 served, 0 resets, RSS 30 to 33 MB. Receipt: [eval/receipts/A824-macos-final-20261204T063418Z.json](../receipts/A824-macos-final-20261204T063418Z.json). The in-process listen(128) unit test is skipped on Darwin with its reason stated (a bare accept-only loop also gets only ~146-153 of 200 there); it still runs on Linux. **A837 note:** the skip was removed; the test now sends its burst from a separate process and passes on macOS 3/3 (see [current results](../../EVAL-RESULTS.md#listen128-regression-out-of-process)). Real AI E3 (48 calls): summary semantic 24/24, paraphrase semantic 24/24 (host receipt archived earlier).
