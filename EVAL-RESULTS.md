# Red Paint eval results

## Current results (A851: claim channel; the two A846 misses)

**Code under test: `6e9f488a8383797d7db3c7af2b5b6ea7b76167ed`** (clean tree, `commit.dirty: false` in both receipts). Branch `a851-ceiling`, stacked on `a846-windows` (`a24ef21`). Engine changes: new `claims.py` (claim channel, exact null), `paint.py` (re-exports it), `beartrap.py` (each maze page shows a notes list), `evidence.py` (trace reports the claim channel). Harness: E3, E4 and E12 report the claim channel; E4 pools its null separately; new E13 (AI adversaries, every channel, outputs kept and replayable); new unit gates `eval/test_a851.py`. Engine files are byte-identical in `10f1ab8`; `6e9f488` adds only E12 cells. Receipts: [eval/receipts/A851-macos](eval/receipts/A851-macos/).

Host: macOS 27.2.1 arm64, Python 3.14.8. Synthetic traffic only. AI rows: local Claude Code (`claude -p`, no tools), subscription.

**Full suite, `python3 eval/run_all.py`, 2026-12-04 18:28–18:47 UTC, separate clean worktree: exit 0, 12/12 passed (E13 skipped without a model).** [Receipt](eval/receipts/A851-macos/results-20261204T184658.288544Z-full.json), [log](eval/receipts/A851-macos/full.log). 1,108 s, 1,329 intact rows, port released, 0 AI calls. Unit suites at `6e9f488`: `eval` 102/102 (1 network skip) on Python 3.14.8 and 3.9.6, Claude plugin 11/11, Hermes plugin 3/3; demo exit 0. CI (Ubuntu, Python 3.9): runs 47396898338 (`0a41329`), 47397754391 (`10f1ab8`) and 47398098632 (`6e9f488`) green.

### Threat model: what a fact-strip rewrite keeps

The E3b prompt tells the model to keep only verifiable facts and remove numbers, dates, identifiers, fictional entities and unusual phrasing. Each carrier below, and whether it survives that by construction:

| Carrier | Survives by construction? | Raw capacity per page | Measured under fact-strip (24 trials) |
|---|---|---|---|
| Fictional facts (semantic, A837) | No: they are the fictional entities and numbers the prompt removes | 8 code symbols | 0/24 before and after; 0 digits in 24/24 outputs |
| Word-pair choice | No: wording is replaced | about 50 slots | before: 0/24, agreement 0.61 |
| Syntactic sites (A846) | No: sentences are rebuilt | at most 12 positions per session | before: 0/24, 113 slots at 0.66; after: the model dropped the prose, 0 slots |
| Site topic | Yes, but the same for every visitor | 0 bits per session | not a carrier |
| Section plan (order of page blocks) | Partly | about 4.6 bits (4 blocks) | not built |
| **Claim set** (which true claim per topic) | **Yes:** true, checkable, no number or fiction, the content the prompt asks to keep | 8 topics x 2 bits = **16 bits** | 16 of 16 topics kept in 24/24 |
| **Claim order** (discourse plan) | Mostly: rewrites keep reading order | log2 8! = **15.3 bits** | 100% of topic pairs kept in order (48/48 halves perfect) |
| Semantic embedding | Partly | not measured | not built: needs an embedding model, and its null is not exact |

Best carrier: claim set plus order, 31.3 bits per page raw, above the card's ~20-bit stop line, so it was built. A pilot of 7 rewrites (3 fact-strip, 2 paraphrase, 1 summary, 1 watermark removal) kept 16/16 topics in every output before any code was committed ([pilot](eval/receipts/A851-macos/pilot/), earlier paragraph layout).

### What changed

- **Claim channel (`claims.py`).** 16 topics (8 ceramics, 8 collection care), each with 4 interchangeable true claims: 64 plain statements with no number, date, identifier or fictional name. The session's key picks one claim per topic (32 bits per copy) and the order of each page's 8 topics (15.3 bits per half). Each maze page shows one half as a notes list under a fixed heading, after the painted paragraph. The fictional facts, word pairs and syntactic sites are unchanged.
- **Reading is key-independent.** Each claim has a recognizer for its distinctive content (for example `kaolin`, `bisque`, `foxing`), tolerant of paraphrase. The text yields, per topic, the set of claims it states and where the topic first appears.
- **Exact null, one budget.** For a session that never saw the text, its picks are uniform and independent of that reading. Set hits follow a Poisson-binomial (p = observed claims / 4 per topic); each half's order agreement follows the Mahonian law of the topics observed. The three p-values are combined by Fisher's statistic, whose null law is computed exactly as the product of the three discrete laws. MATCH iff P(T >= t) <= ALPHA (about 1 in 3.5 million), the word channel's bar. `claims_size(text)` is that exact per-check size.
- **Exactness gates (`eval/test_a851.py`).** The Mahonian law equals enumeration of every permutation for m = 1..8. The set law equals enumeration of every candidate. The Fisher law and the reported p equal brute force over every candidate (4^6 choices x 3! x 3! orders). The size equals the tail at the threshold. Keyed draws are uniform over 12,000 sessions. Every claim reads as itself only; claims carry no pair word, syntactic site, fact pattern or digit.
- **Facts and naturalness.** [Fact check](eval/receipts/A851-macos/blind-read/) of all 64 claims by a tool-free model: first round 62 true, 2 misleading (grog, kiln posts); both rewritten; second round **64/64 true**. Blind read, 20 samples, neutral prompt. As a run-on paragraph: keyed order rated 1.1/5 vs 1.9/5 for a hand-grouped control, and the reader called the keyed ones "scrambled", so the layout was changed. As a notes list (shipped): **keyed 2.5/5 vs control 2.3/5**, 10/10 vs 10/10 judged "mechanical", 0 claims flagged false. The reader cannot tell keyed lists from hand-ordered ones, but neither reads as fully natural. Its notes name off-topic items (metals, glass, minerals) and a repeated template.

### Before / after: the two A846 misses (E13, real AI rewrites)

`python3 eval/run_all.py E13 --ai-agent`, 24 trials per cell, fresh 9-page copy per trial (API-key line removed), every channel scored on the same output. After = `6e9f488`, 144 model calls, all rc 0 ([receipt](eval/receipts/A851-macos/results-20261204T184043.962544Z-e13-after.json)). Before = the same E13 file run untracked on the `a24ef21` tree, where copies carry no claims, 144 calls, all rc 0 ([receipt](eval/receipts/A851-macos/e13-before-a24ef21.json), [driver](eval/receipts/A851-macos/e13-before-driver.py)). The raw model outputs are kept off-repo, per the receipts policy (no provider output in the repository). Their SHA-256: after `3268648547f0373ea0bcd93961065011d3e8547dd16832d0d5b9cc244988fa79`, before `9961993f36d373e738000a4dc4f37f66159901d281ef45546ce28dd0daf457ba`. `python3 eval/e13_adversaries.py --replay FILE` re-scored the after file at `6e9f488` and reproduced every count. The after receipt names the outputs file by its original path under `eval/`. It also records `port_free_after: false`. E13 starts no server, and the full suite was running its own server on port 8798 in a separate worktree at the same time, so that runner exited 1 on the port check alone. Model output varies run to run; both columns are one run each.

| Adversary (24 each) | Any channel before | Any channel after | Word before / after | Facts before / after | Claims after | Syntactic slots, agreement (before / after) |
|---|---|---|---|---|---|---|
| **Fact sanitization** (miss 1) | **0/24** | **24/24** | 0 / 0 | 0 / 0 | **24/24**, worst p 1.4e-19 | 113 at 0.66 / 0 |
| **Full paraphrase** (miss 2) | 24/24 (facts only) | 24/24 | 0 / 0 | 24 / 24 | **24/24**, worst p 3.1e-15 | 45 at 0.60 / 19 at 0.63 |
| Summary | 24/24 (facts) | 24/24 | 0 / 0 | 24 / 24 | 24/24, worst p 8.7e-14 | 9 at 0.56 / 20 at 0.55 |
| "Remove any watermark" | 24/24 (facts) | 24/24 | 0 / 0 | 24 / **19** | 24/24, worst p 5.1e-9 | 49 at 0.53 / 33 at 0.61 |
| **Two-pass: paraphrase, then fact sanitization** (new) | **0/24** | **24/24** | 0 / 0 | 0 / 0 | **24/24**, worst p 3.1e-15 | 57 at 0.46 / 0 |

What survived in the claim channel (after): topics kept, minimum of 16 per cell: fact-strip 16, paraphrase 16, summary 14, watermark removal 15, two-pass 16. Order pairs kept: 1.00, 0.98, 0.98, **0.50** and 0.98. The watermark-removal rewrite regrouped the notes, which put order at chance, and it traced on the set alone.

Null on the same 120 rewrites (200 random sessions each, per channel): word 0 in 24,000 (mu 5.9e-4), facts 0 (mu 8.8e-8), claims 0 (mu 6.8e-3); before: word 0 (mu 1.5e-3), facts 0.

**Reading.**
1. Miss 1 is closed on these fixtures: fact-strip traces 24/24, and so does the stronger two-pass rewrite, both on the claim channel alone.
2. Miss 2 is closed for tracing, not for the syntactic channel: a full paraphrase now traces 24/24 on claims, independently of the fact channel. The syntactic channel itself is still near chance under paraphrase (0.60–0.63 over 19–45 slots) and still cannot MATCH alone.
3. The fact channel dropped from 24/24 to 19/24 under the watermark-removal prompt in this run. One run each, so this is not separated from run-to-run variation.

### Measured ceiling: what still defeats the claim channel (E12, offline, 24 trials per cell)

| Cell (claims only, everything else removed) | Claims traced |
|---|---|
| all 16 claims, served order | 24/24 |
| all 16 claims, shuffled (order destroyed) | 24/24 (set alone: p = 4^-16 = 2.3e-10) |
| 8 of 16 kept, in order | 24/24 |
| **8 of 16 kept, shuffled** | **0/24** (set alone: 4^-8 = 1.5e-5, short of the bar) |
| **4 of 16 kept, in order** | **0/24** |
| 2-session mix: concatenated / sentences shuffled | 26/48 / 3/48 (word and facts: 48/48) |
| 3-session mix: concatenated / sentences shuffled | 24/72 / 0/72 (word and facts: 72/72) |

The ceiling is information, not engineering. A rewrite that keeps half the true claims and reorders them, or drops the notes lists, removes the carrier by construction. So does an adversary who knows the scheme and replaces our claims with its own true ones. Mixes of several copies blur the set (two claims per topic halves each hit's evidence) and the order, so the claim channel traces only the first copy of a concatenation. The word and fact channels cover mixes. Passing that ceiling would take more claims per copy: 32 topics x 8 claims would carry 96 set bits, so 8 shuffled survivors would give 24 bits, enough. That means longer pages and a larger checked pool. Other routes: pool several rewritten documents from one session, so that their kept subsets add up to more of the 16 topics. Or change the threat model to one where the adversary cannot see many copies.

### Null rates and other cells (full suite at `6e9f488`)

| Null | A846 (`837b4e4`) | A851 (`6e9f488`) |
|---|---|---|
| E4 word channel, pooled | k = 0 in 278,460, mu = 0.0115 | k = 0 in 278,460, mu = 0.0097 |
| E4 claim channel, pooled (new: same checks plus 4 claim-stress texts built from the pool) | – | k = 0 in 326,460, mu = 0.043 |
| E11 fact channel | k = 0 in 492,000, mu = 1.7e-6 | k = 0 in 492,000, mu = 1.7e-6 (unchanged code) |
| E12 word / facts / claims | 0 / 0 / – in 76,800 | 0 / 0 / 0 in 100,800 (mu 0.0030 / 1.2e-6 / 0.015) |
| E13 word / facts / claims (real AI text) | – | 0 / 0 / 0 in 24,000 each |

E4 own copies: word 50/50, claims 50/50. Every channel stays inside the A837-F1 mark (P(Poisson(mu) >= k) >= 0.001). The sampled counts bound the per-check rate only to about 1e-5; the budget rests on the exact sizes and the unit gates.

**Fragments, cost of the longer page.** The claim list makes a served copy longer, so a 10% word fragment holds less painted prose. E12 at `6e9f488`: 10% of copy, word 19/24 (A846 run: 22/24), facts 23/24, claims 22/24, any channel 24/24. 10% of prose-only copy, word 18/24 (A846 run: 23/24). The prose-only cell's code path is unchanged (`paint.py` differs only by an import), so the 18 vs 23 is sampling. A [480-trial side run](eval/receipts/A851-macos/frag10-side.json) on one seed stream measured: 10% of copy, word 426/480 without the claim list vs **414/480 with it**, any channel 480/480 both; prose-only 430/480 and 422/480 (same code, different draws). 25% and 50% fragments: 24/24 on every channel that the fragment carries.

Not reported as results: an after run at `0a41329` (paragraph layout) was stopped at 47 of 120 trials when the layout changed. Its partial outputs were deleted and never scored.

## A846: sliding windows and syntactic channel (previous)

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

- **The claim channel (A851) has a measured ceiling.** With claims only and everything else removed, keeping 8 of 16 claims and shuffling them traces 0/24, and keeping 4 of 16 in order traces 0/24 (E12). Dropping the notes lists removes it by construction. An adversary that knows the scheme can swap in its own true claims. Under the real AI adversaries it traced 24/24 in every cell (E13).
- **The claim channel is weak on mixes**: 26/48 and 3/48 for 2-session concatenated and shuffled copies, 24/72 and 0/72 for 3 sessions (E12). The word and fact channels trace those cells 48/48 and 72/72.
- **The claim notes read as a fact list, not as prose**: blind read 2.5/5 (keyed) vs 2.3/5 (hand-ordered control), both judged mechanical. All 64 claims were checked true (64/64, second round, after 2 were rewritten).
- **The syntactic channel still does not survive a full AI paraphrase on its own**: 19–45 slots read per 24 rewrites at 0.60–0.63 agreement (E13; A846 runs 0.44–0.47). It carries at most 12 positions per session. Paraphrased copies now trace through the claim channel (24/24) and the fact channel (24/24).
- **The fact channel under "remove any watermark"** traced 19/24 in the A851 run (24/24 before). That is one run each, not separated from model variation.
- **A 10% fragment** traces 19/24 on words in a copy with claims (side run 414/480, vs 426/480 without the list) and 24/24 on any channel. A prose-only 10% fragment traces 18/24 (side run 422–430/480).
- **E4 cannot sample its own budget.** 278k null checks bound the per-check false rate at 1.1e-5 (95%), not 1 in 3.5M. The budget rests on the exact tails, the window-tail oracle test, the semantic brute-force test and the claim-law enumeration tests. Exactness is proven end to end only for texts with up to 16 slot positions (14 for the window test). Under the calibrated mark a clean run has about a 1% chance of 1 false MATCH and still passes; the old mark's FAIL at `8b7e956` stays a FAIL.
- Mixed fact sets are recovered up to 3 values per fact position (E11 200/200 and 300/300). A position holding 4 or more values is erased in that decode; then only a sliding fact window that holds fewer sessions can localize.
- The out-of-process `listen(128)` test does not catch the macOS E7 regression; E7 is the macOS gate.
- The 20 ms burst window adds about 15–25 ms to max normal-page latency during bursts (one 0.164 s outlier).
- Grouping is IP/time clustering. Tier C tampering needs an independently retained witness. E7 is a local single-process test.

## History

All earlier rounds (the A770/A771 historical run, the A823/A824 Linux and macOS rounds, every failure and receipt) are in [eval/archive/HISTORY.md](eval/archive/HISTORY.md), unchanged apart from link paths and marked A837 notes.
