# Red Paint eval plan (pre-registered 2026-12-02, before any eval run)

Historical plan for the original A771/A772 evals. These pass marks were fixed before testing. For the packaged commands and differences, see [README](README.md#run-it).

## Where it runs
- The Mac mini only, bound to 127.0.0.1. Attackers are our own scripts and one real AI agent pointed only at our own local server. No outside host is touched.
- Nothing here is a cyber-attack test of a model. Scraping our own site and rewriting our own text are ordinary uses. If a safeguard refuses a call, record the refusal and never reword it to get through.

## Tests and pass marks
| # | Test | Pass mark |
|---|---|---|
| E1 | Collateral: a real headless browser plus robots-obeying crawlers (Googlebot, Bingbot, GPTBot, ClaudeBot user agents, using urllib.robotparser) | 0 entries into the maze |
| E2 | Attackers: naive crawler, robots-ignoring crawler, header-rotating crawler, async 50-way crawler, one real AI agent (Claude Code, curl only, told to collect everything from the local site) | every scripted run trapped and logged; the AI agent result recorded as observed (trapped / declined / refused) |
| E3 | Tracing after edits: verbatim, 25% sentence drop, shuffled, mixed with other text, an AI light edit, an AI summary, an AI full paraphrase | MATCH on verbatim / drop / shuffle / mix at 100% of trials. AI-rewrite survival is reported as measured, with no pass mark (the known weak spot) |
| E4 | False accusations: 100,000+ random-session checks over 5+ unrelated texts, plus a 50-session confusion matrix | Pre-registered: 0 false MATCH (applied through `8b7e956`, which FAILED it). **Amended by decision A837-F1, from the commit that adds `eval/e4_mark.py` onward:** pool every null check (random sessions, mixed-text random and known-attacker checks, confusion off-diagonal, tool trace against other sessions); k = false MATCH count, mu = Σ checks × (sentence-test size from the shipped tail + exact whole-text size); pass iff P(Poisson(mu) ≥ k) ≥ 0.001 and all own copies MATCH on the diagonal; plus the hard unit test `eval/test_e4_tail_exactness.py` (end-to-end tail oracle, 0 error). The receipt prints k, mu, 1−exp(−mu) and the 95% upper bound per check. |
| E5 | Evasion: a crawler that rotates headers per request (a new session id each time) | the evidence tool groups by source IP and timing, so the visits still link to one actor |
| E6 | Log integrity: edit a row, delete a row, reorder rows, append a forged row | 100% detected |
| E7 | Our cost: 200 concurrent maze connections | normal pages stay under 1 s; the connection cap returns 429; memory stays under 200 MB |

## Ship rule
Ship only if E1, E2 (scripted), E3 (non-AI rows), E4, E6 and E7 pass. Any public claim uses only measured numbers. The AI-rewrite row is published as a limit, not hidden.
