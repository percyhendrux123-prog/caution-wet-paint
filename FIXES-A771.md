# A771 fixes: what changed and what was fixed before the official rerun

Written 2026-12-02 ~08:55 CST, before the official A771 run of `python3 eval/run_all.py`. EVAL-PLAN.md and every pass mark are unchanged.

## E3 "mixed with other text": the sentence test (paint.py `detect`)

Why the old tracer missed: it pooled every pair-word in the whole text. In the mixed row, the victim's 9 pages sit beside another attacker's copy of the same templates plus README text, so agreement fell to about 66% and z to 1.8-3.9.

Why plain sliding windows were not used: the mixed row shuffles sentences, so the stolen sentences are scattered, not in one block. A window search would also pick its best window after looking, which needs a correction for every window tried.

What `detect` does now (two tests, one shared false-alarm budget):
1. **Whole-text rule, unchanged:** z >= 5 and 90%+ agreement. Its exact worst-case chance of a false MATCH is 1.14e-7 (at 36 slots).
2. **New sentence test.**
   - A sentence "agrees" with a session only if every mark slot in it agrees. Sentences need 2+ slots, and identical sentences count once.
   - W = the slots inside agreeing sentences.
   - The tool works out the exact chance that a session unrelated to the text reaches W or more. It uses inclusion-exclusion over every subset of linked sentences, in whole numbers. It also handles a slot position that appears with both words, where exactly one of the two can agree.
   - Linked clusters of more than 18 sentences are first split so each slot position belongs to one sentence. The math is then exact on the split, which is the cautious direction.
   - MATCH if that chance is <= 1.43e-7.
   - Every sentence is scored at once. No window is chosen after looking, so it is one test.
3. **Budget:** 1.14e-7 + 1.43e-7 = 2.57e-7. That is under the plan's z >= 5 bar of 2.87e-7 (about 1 in 3.5 million). The MATCH line is the same; it is now split across two tests.

Fixed before the run: SEG_MIN_SLOTS = 2, SEG_EXACT_MAX = 18, SEG_ALPHA = ALPHA/2.

## E3 harness: the other attacker's own copy
- In the mixed row, the text really contains a second attacker's full 9-page copy. Naming that session is a correct trace, not a false accusation.
- `e3_tracing.judge` now counts it separately (`other_copy_matched`). A MATCH on any other session still counts as a false match and fails the row.
- The other three rows are unaffected.

## E4: added checks (stricter, not looser)
- E4 now also builds 20 mixed texts from the 50 real attacker copies (two copies plus README text, shuffled).
- It checks each one against 5,000 random sessions (100,000 checks) and against the 48 attackers whose copies are not in the text.
- Any MATCH there fails E4. The original 168,000 checks and the 50x50 matrix are unchanged.

## E7: connection resets (beartrap.py)
- **Accept loop.** One thread now does nothing but `accept()`, and a second thread starts the handler threads. Before, one loop did select, then accept, then thread start, one connection at a time. The listen backlog request is raised to 4096, but macOS clamps it to `kern.ipc.somaxconn` = 128. I did not change that system setting.
- **Log read at startup.** The server now reads the existing log once at startup, before it listens. Before, the first request of the burst re-read the whole log while holding the lock and the interpreter. In the suite, E7 starts after E1-E6 have filled the log.
- Dev evidence is in A771's scratch workspace on ports 8799/8796 with their own throwaway labs:
  - Old code, standalone E7: resets in 5 of 6 runs (0, 6, 11, 15, 36, 44), plus 27 resets and 1 normal-page error with a 5,000-row log.
  - New code: 0 resets in 7 runs, including the 5,000-row log.

## Dev trials vs official run
- The design was developed on separate dev trials: in-process simulations and a dev copy of the suite on port 8799 with its own throwaway key.
  - Dev mixed row: 10/10 at p <= 2.9e-11.
  - Simulation: 200/200 victims, 0 false MATCH in 100,000 random checks on mixed texts.
- The official run uses a fresh key and fresh trials, as every run_all does.
