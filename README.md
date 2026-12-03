# Caution: Wet Paint

Posted warning. Marked copies. A record nobody can quietly edit.

[![Red Paint evals](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/workflows/evals.yml/badge.svg)](https://github.com/percyhendrux123-prog/caution-wet-paint/actions/workflows/evals.yml)

- **What it does:** posts a crawl rule, serves any visitor that ignores it a decoy copy marked for that session, and keeps a hash-linked log that shows if anyone edits it.
- **Why it matters:** if the decoy text turns up somewhere else, you can show which served copy it came from and that your log wasn't changed afterward.
- **Run it:** `python3 run_demo.py` (Python 3.9+, standard library, no account or model).
- **Tests:** CI runs the plugin tests, the demo and the push evals on every push, plus a daily scheduled run. Ships as a plugin for both Claude Code and Hermes.

Caution: Wet Paint is a local prototype for tracing copies of decoy text. The demo posts a crawl rule in `robots.txt`. A visitor that follows the hidden link into the decoy archive receives a copy marked for that session by word choices and a fictional canary fact. The demo can also recognize a fake token if it is sent back to the local endpoint; the token grants no access.

The log links each entry to the previous one and keeps a separate record of the expected end. A verifier detects changes to the log if that record is intact. A trace points to the **copy served to a session**, not to a person. An evidence pack is a local draft, not a report sent anywhere.

## Run it

From a clean checkout, with Python 3.9 or later:

```sh
python3 run_demo.py
```

The demo uses loopback port 8797 and puts disposable outputs in `lab/`. No Python packages, account or model are needed. To run the evals, install Chrome or Chromium for E1 (set `RP_CHROME` if it is not found automatically). E7 uses the system `ps` command for memory sampling. Do not run two demos or two evals in the same checkout at once.

```sh
python3 eval/run_all.py --reduced-e4 E1 E3 E4 E6  # push checks; E4 is a smoke sample
python3 eval/run_all.py E2 E7                    # scheduled checks
python3 eval/run_all.py                          # full scripted suite, including full E4
```

Evals use loopback port 8798 by default and their own disposable `eval/lab/`. Each completed run writes a new `eval/results-<UTC timestamp>.json`; prior results are not overwritten. Test failures return a nonzero exit code. The demo's and evals' local logs, keys and results are not part of the repository.

AI observations in E2 and E3 are skipped by default, including in CI. To opt in, supply a trusted text-only command that reads the prompt from stdin, prints its response to stdout, and has its tools disabled. For example, if you already use Claude Code:

```sh
python3 eval/run_all.py --ai-agent 'claude -p --tools "" --strict-mcp-config --no-session-persistence' E2 E3
```

E2 asks for a reading of a fictional `robots.txt` without browser or command tools; that answer is not a measure of what an agent would actually fetch. E3 measures rewrites of synthetic text with the decoy token removed. Neither AI row decides whether a test passes. The command may contact its model provider and use paid quota; no such commands run unless you opt in.

## Plugins

The same engine runs inside Claude Code and Hermes. Both plugins run everything locally, write only to their own data folder and add no network calls beyond the demo's loopback server.

Claude Code ([plugin README](claude-plugin/wet-paint/README.md)): adds `/axiom-wet-paint:demo`, `/axiom-wet-paint:trace <file>` and `/axiom-wet-paint:verify`, plus a skill.

```sh
claude plugin marketplace add percyhendrux123-prog/caution-wet-paint
claude plugin install axiom-wet-paint@deploy-axiom-wet-paint
```

Claude Code, guide edition ([plugin README](claude-plugin/wet-paint-directory/README.md)): a read-only `axiom-wet-paint-guide` plugin with no code and no pre-approved tools. It explains the project, reads results you already have and points back here for the runnable demo.

Hermes ([plugin README](hermes-plugin/README.md)): adds the `wet_paint_demo`, `wet_paint_trace` and `wet_paint_verify` tools.

```sh
hermes plugins install percyhendrux123-prog/caution-wet-paint/hermes-plugin --enable
```

## Seven lines we keep

1. Everything runs on our ground. We do not scan, probe, contact or run code on a visitor’s system.
2. The maze contains decoy prose, not instructions for a visitor’s AI. No prompt-injection counterattacks.
3. The archive is disallowed in `robots.txt`; its entry link is hidden and `nofollow`. Browsers following visible links and crawlers that honor the rule should stay out.
4. Canary facts are fictional. They make no false claim about a real person or business and do not poison shared data.
5. We limit our own cost with a depth cap, a cap on simultaneous maze responses, and a slow drip that sleeps between chunks.
6. An evidence pack goes to a hosting abuse desk or IC3 only if a person decides. No public naming, retaliation or pursuit.
7. Claims stay within what we measured.

## What the original evals found

These are **historical** A771 results and the independent A772 rerun, not readings from this checkout or CI. The packaged runner uses a different neutral-text corpus and a text-only optional E2 observation. See [the original plan](EVAL-PLAN.md), [the failed baseline](VERIFY-2026-12-02.md), [the fixes](FIXES-A771.md), [the results](EVAL-RESULTS.md) and [the independent rerun](VERIFY-A772-2026-12-02.md).

| Check | What was observed |
| --- | --- |
| E1 – collateral | 0 maze entries in each run for the tested browser, robots-obeying crawlers and visible-links simulation. |
| E2 – scripted crawlers | 4/4 scenarios entered and their maze requests were logged in each run. In the separate historical AI observation, one agent fetched one maze page before stopping on the rerun. |
| E3 – trace after edits | 10/10 per row in each run: verbatim, sentence drop, shuffle and mixed copies. The failed baseline was 0/10 for mixed copies. |
| E3 – AI rewrites | Over both runs: 1/8 light edits, 0/8 summaries and 0/8 paraphrases traced. The fictional canary number survived 24/24 and its full sentence 23/24. |
| E4 – false matches | 0/168,000 random unrelated-text matches and 0/2,450 off-diagonal matches each run. Also 0/100,000 random and 0/960 known-session false matches on mixed text each run. |
| E5 – grouping | 39 requests became 39 session IDs but one IP-and-time group. Separation between visitors was shown only on synthetic logs. |
| E6 – log integrity | Each run detected 93/93 direct log edits and 61/61 changes with the end record left intact. It detected 0/16 when the log and end record could both be rewritten. |
| E7 – local burst | 540 requests got `429` and 60 were served in each 600-request burst test, with no resets (36 in the failed baseline). Normal pages stayed under one second. |

## Limits

- Heavy editing, summarization or paraphrasing can erase the marks. A short excerpt may not contain enough marks to trace; the whole-text rule needs at least 25 distinct mark positions.
- A match points to a marked copy, not its author, the identity of the visitor, or who owns the text. This project does not provide an independently timestamped ownership receipt.
- Header changes can split one visitor into several sessions. Grouping by IP can also merge different people behind the same NAT or VPN.
- If someone can rewrite the log **and** its end record, the local verifier does not catch that rewrite. The log is tamper-evident in the tested cases, not immutable.
- `robots.txt` is notice, not access control. The archive remains reachable. The local burst test is not a promise about a hosted service, and rejected requests still add log rows.

[MIT License](LICENSE)
