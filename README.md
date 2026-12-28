# Caution: Wet Paint

Posted warning. Marked fictional copies. A locally hash-linked record that checks against a separately retained tip.

This is a **local demonstration**, not a hosted security control or an attribution system. The archive posts a crawl rule and has a hidden `nofollow` link, but a request does not establish which link was used, awareness of robots rules, or who made it. Word choices and fictional facts can corroborate a candidate with a completed server write; they do not prove receipt, copying, identity or ownership. The fictional token grants no access.

## Run and reproduce

On a POSIX machine with Python 3.9 or later, run `python3 run_demo.py`. It uses an owned ephemeral loopback port, writes a fresh private synthetic lab and prints its path. No package, account or model is needed. `python3 evidence.py verify` checks the latest demo. `RP_LAB=/path/to/lab` selects a different private lab. `trace FILE` reports word, semantic and claim channels, the candidate population, ambiguity and a window map (which session each matched sliding window traces to). `pack SESSION` writes a local draft from one locked snapshot, separating the observed request, response status, server write and known token origin. Do not file or publish a draft without independent human review.

```sh
python3 -m unittest discover -s eval
python3 -m unittest discover -s claude-plugin/tests
python3 -m unittest discover -s hermes-plugin/tests
python3 eval/run_all.py                     # full scripted suite; Chrome/Chromium for E1, ps for E7
python3 eval/run_all.py E3 E5 E7 E8 E10 E11 E12 # focused run
python3 eval/run_all.py E12 --ai-agent     # opt-in: does structure survive real rewrites (48 calls)
python3 eval/run_all.py E3 --ai-agent       # explicit opt-in, defaults to local Claude Code
python3 eval/run_all.py E3 --ai-agent --ai-rows sanitize,unwatermark   # E3b adversarial rows only
```

Use `--ai-agent 'COMMAND ARGS'` to select a trusted tool-disabled command that reads synthetic text on stdin. The opt-in can contact a provider and use subscription quota. Do not supply a visitor log, user data, or credentials. Command failures and empty responses are separate observations, not valid model rewrites; the deterministic results are not a substitute. No AI calls run by default. E1's bot user agents are simulations, not real provider crawlers. See [dated eval results](EVAL-RESULTS.md), [synthetic run receipts](eval/receipts/README.md) and [the historical plan](EVAL-PLAN.md) for the original benchmark.

The fact decoder looks for dates, quantities, IDs and orderings; Reed–Solomon distance permits some errors or omissions, not arbitrary rewriting. Repeated or selected evidence and scanning many candidates affect interpretation. The word-channel null bound is per fixed text and unrelated session under model assumptions; E4 and E10 are not fleet-wide error estimates. IP/time groups and pseudonymous header labels can merge different visitors or split one visitor. Private lab files can retain source IPs; this isn't anonymous telemetry. There is no outbound telemetry.

## Verify and retain a witness

`verify` emits JSON. `verified_local` (exit 0) means the chain agrees with its mutable local head; someone able to rewrite both can defeat that check. `no_anchor` (2), `incomplete` (3), `invalid` (4), and `io_failure` (5) are not positive verdicts. An unverified pack contains no reproduced observations. Cooperative local readers and writers serialize through an advisory lock; this is not transactional power-loss recovery. On an inconsistent startup preserve the old lab and start a new one; do not silently rebuild the head. Existing files must be owner-only before use.

### Automated witness (opt-in)

`python3 evidence.py witness` checkpoints the current tip and witnesses it. It is **off** until `<lab>/witness.json` (owner-only, 0600) says `"enabled": true`; without that file it prints `{"state": "disabled"}` and contacts nothing. Examples: [`deploy/witness/`](deploy/witness/). Two backends, either or both:

- **RFC 3161 TSA.** The query is built in-process from **only** `SHA-256(tip.bin)` plus a random nonce; that query is the whole request body. The receipt is recorded only after `openssl ts -verify` passes twice against the pinned CA (`ca_file` plus its `ca_sha256`): once against the query (imprint and nonce) and once against `tip.bin`. A receipt that fails is moved to `witness/rejected/` and never counted. Pinned roots ship in [`deploy/tsa/`](deploy/tsa/) for FreeTSA (`https://freetsa.org/tsr`) and DigiCert (`http://timestamp.digicert.com`); both are free and need no account. The FreeTSA root was fetched over HTTPS from freetsa.org (trust on first use); the DigiCert root is DigiCert Trusted Root G4. Set `"openssl"` in the config (or `WETPAINT_OPENSSL`) to an OpenSSL 3 binary for DigiCert: macOS's LibreSSL 3.3.6 `/usr/bin/openssl` could not build the DigiCert chain and the run correctly refused the receipt (`receipt_rejected`); OpenSSL 3.6.5 verified the same kind of receipt. FreeTSA receipts verified under both.
- **Append-only git remote.** Each run appends the 32-byte tip as one hex line to `tips.txt` in a dedicated clone and pushes without force. Chosen over a transparency log (Sigstore Rekor) because append-only is enforced by the remote you already control (`receive.denyNonFastForwards` and `receive.denyDeletes` on a bare repo, or a protected branch that blocks force pushes and deletion), it needs no signing key or new account, nothing becomes permanently public, and it can be tested offline. The writer must have push rights only, not admin rights on that remote. Commits use a fixed `wet-paint witness` identity.

Each verified witness lands in `<lab>/witness/<rows>-<tip prefix>/` with `checkpoint.json`, `tip.bin`, `tip.tsq` and `tip.tsr`; `witness/state.json` and `history.jsonl` record it. A rerun with an unchanged tip sends nothing (`already_witnessed`). Before witnessing a new tip the run checks that the last recorded tip, and with git the last remote tip, is still a prefix of the chain. If not (a rollback or rewrite), it refuses with `prefix_broken` and sends nothing, so a rewritten chain is never laundered into a fresh witness. `evidence.py witness-verify <folder>` re-checks a stored receipt offline against the pinned CA and then the chain against its tip.

**Unwitnessed-tail alert.** `alert.rows` and `alert.seconds` set thresholds on the number of rows after the last witness and the age of the oldest of them. Every `witness` run, and `evidence.py witness-status` (no network), evaluates them. Each condition alerts once when it becomes true and re-arms when it clears; a growing tail does not repeat it. A chain that stops verifying (`chain_check`) and a refused rollback (`prefix_broken`) alert the same way. Alerts append to `witness/alerts.jsonl`; an optional `alert.command` argv (no shell) receives the alert JSON on stdin. Alerts are evaluated only when a run happens, so the schedule interval is the alert latency.

**Scheduling.** [`deploy/witness/crontab.example`](deploy/witness/crontab.example) and [`com.wetpaint.witness.plist.example`](deploy/witness/com.wetpaint.witness.plist.example) run it every 15 minutes. Nothing is installed automatically. Run `evidence.py witness` once by hand first so `witness/` exists for the log path. The plugin engines do not ship the witness client, and no plugin hook can reach `witness`, `witness-status` or `witness-verify`.

What the tests show (`eval/test_witness.py`, offline against a local `openssl ts -reply` TSA and a local bare repo): disabled sends nothing; the request body is exactly the stored query and contains `SHA-256(tip)`, not the tip or any row hash; receipts signed by another CA, garbage, a reply to a different query and a CA file that fails its pin are all rejected and not recorded; a TSA outage is `tsa_unreachable`; the row alert fires once across six growing-tail runs and again only after a witness re-arms it; the age alert fires once; a rollback of log and head is refused and alerted once, and with git it is caught even after local witness state is deleted; the remote refuses a force push and a branch delete. One live test (`CWP_NETWORK=1`) gets a FreeTSA receipt and verifies it against the pinned root.

Limits: a TSA receipt proves the tip existed by the TSA's time; receipts kept only in the lab can be deleted with it, so keep the git backend or copy receipts off the machine if rollback detection matters. Witnessing protects the prefix up to the last witnessed tip, not rows written since. Exit codes: 0 witnessed, already witnessed, disabled or status; 3 busy or chain not verified; 4 invalid config, rejected receipt or broken prefix; 5 TSA unreachable, git failure or I/O failure.

### Manual fallback

```sh
umask 077
python3 evidence.py init-checkpoint-key
python3 evidence.py checkpoint --local checkpoint.json --tip-out tip.bin
# Transfer ONLY tip.bin (32 raw bytes) to independent trusted retention.
# Bring back the independently retained tip, not a copy pulled from the source lab.
python3 evidence.py verify --witness /private/path/retained-tip.bin
python3 evidence.py verify --resume checkpoint.json
```

`verified_witnessed_prefix` identifies the prefix ending at the independently retained tip. It does not protect later rows or prove completeness, truth or time. The HMAC-signed checkpoint and its separate signing key stay local. `verified_tail` authenticates the supplied checkpoint and checks the boundary and suffix without rescanning earlier bytes; it explicitly says nothing about earlier bytes remaining unchanged. Use full witness verification to recheck those bytes. A signing key exposed to the log writer's adversary is not an independent trust root.

Manual RFC 3161 with OpenSSL: `openssl ts -query -data tip.bin -sha256 -cert -out tip.tsq`, submit `tip.tsq` to the TSA yourself, keep the reply as `tip.tsr`, then `openssl ts -verify -queryfile tip.tsq -in tip.tsr -CAfile tsa-ca.pem` and `openssl ts -verify -data tip.bin -in tip.tsr -CAfile tsa-ca.pem`.

## Proxy and plugins

[Loopback proxy examples and operating limits](deploy/README.md) describe trusted CIDRs, streaming headers, deadlines, storage quota, rotation and rejection buckets. E5's synthetic HTTP hop is not a native-daemon test. E7 fails on connection resets; a passing run does not guarantee the same result on another OS or establish hosting capacity. The backend does not scan or contact a visitor and the decoy contains no instructions for the visitor's AI.

Earlier candidates (`587f690`, `6aab1d0`, `9233069`) failed E7 on macOS. The current accept loop (engine unchanged since `ba74f77`) blocks in `accept()`, drains a burst as one batch and hands it to a fixed pool without a lock per accept. On macOS 27.2.1 with `somaxconn=128` it passes E7 at 0 resets; the [current results](EVAL-RESULTS.md) are bound to the commit they ran on. The `listen(128)` regression sends its 200-connection burst from a separate process (`eval/burst_client.py`), so it measures the kernel queue and the accept loop rather than GIL contention inside the test. It has no platform skip and passed 3/3 on this Mac under Python 3.14 and 3/3 under 3.9. It also passed with the older `6aab1d0` and `9233069` acceptors that failed E7 here, so it is a floor check; E7 remains the macOS gate. Reproduce with `python3 -W error eval/run_all.py E7`, or `bash eval/bench/host_gates.sh` for the whole gate set. The shipped baseline's 166 MB peak was a Linux observation; on macOS both builds peak at about 31–36 MB, and no memory improvement is claimed.

**Latency cost of the burst window.** While a burst is arriving, the loop keeps draining for up to 20 ms (`accept_linger`) before waking admission; a lone connection is handed off at once. In an interleaved A/B on this Mac (6 E7 runs each), the ordinary-page **max** during E7 bursts was 0.022–0.164 s against 0.005–0.019 s for `f0b7fc6`; **p95** stayed at 0.002–0.007 s against 0.002–0.003 s. All runs were far under E7's 1 s mark. A 5 ms window and no window each reset connections in 1 of 3 runs, so 20 ms stays. The full-suite wall-time gap (743 s vs 1,180 s) did not reproduce: interleaved, the current engine took 814–1,137 s and `f0b7fc6` 884–1,432 s. See [the A/B](EVAL-RESULTS.md#latency-and-wall-time-ab-f0b7fc6-vs-ba74f77).

## Plugin boundary

Plugin hooks take text from a model, so the runner and the ledger treat every caller value as untrusted ([threat map](BOUNDARY.md)). Tool arguments must match an exact allow-list per tool (`trace`: `path`, optional `lab`; `verify`: optional `lab`; `demo`: none), as strings of at most 1,024 characters with no control characters and no `..` component. A trace file must be a regular, non-symlinked UTF-8 file of at most 1 MiB; the runner reads it once and hands the engine a private copy. A named lab must be an owner-only (0700) folder. `ChainLog.append` accepts only the four event types the server writes, with exact fields, types and sizes; `ts`, `seq`, `prev` and `hash` are set inside `ledger.py` and a caller that supplies one is refused. The verifier accepts only canonical row bytes and a contiguous `seq`. Nothing is coerced: a refusal returns exit 2 (runner) or `SchemaError`, and is logged outside the chain (`<home>/boundary-rejects.jsonl`, `evidence.jsonl.rejects`) as reason, length and SHA-256, never the value. The runner never opens or forwards a key path, and no hook can reach `checkpoint`, `init-checkpoint-key`, `--witness` or `--resume`.

The bundled [Claude Code](claude-plugin/wet-paint/README.md) and [Hermes](hermes-plugin/README.md) plugins run the same local engine. The [guide-only plugin](claude-plugin/wet-paint-directory/README.md) ships no runnable demo.

## Known limits

Measured, not projected; details and receipts are in [EVAL-RESULTS](EVAL-RESULTS.md#known-limits-current).

- **Adversarial fact-strip rewrites now trace, with a measured ceiling.** Real AI rewrites, 24 per cell (E13): fact sanitization went from **0/24 to 24/24**, and a two-pass paraphrase-then-sanitize went from 0/24 to 24/24. Both trace on the new claim channel alone: which true claims each page makes, and in what order. Summary, full paraphrase and "remove any watermark" trace 24/24 on claims. The ceiling (E12, claims only): keeping 8 of 16 claims and shuffling them traces 0/24, and so does keeping 4 of 16 in order. Removing the notes lists, or swapping in other true claims, removes the carrier by construction. The claim channel is weak on mixed copies (2-session shuffled 3/48); the word and fact channels trace those.
- **The syntactic channel still does not survive a full AI paraphrase on its own**: 19–45 slots per 24 rewrites at 0.60–0.63 agreement (chance 0.5), and at most 12 positions per session. Paraphrased copies trace through claims (24/24) and facts (24/24) instead.
- **The claim notes cost readability and fragment reach.** In a blind read the notes lists scored 2.5/5 keyed vs 2.3/5 hand-ordered, and both were judged mechanical. All 64 claims were checked true. The longer page lowers word-channel tracing of a 10% fragment from 426/480 to 414/480 (any channel 480/480).
- **Mixed copies.** A text mixing two or three sessions' fact sets now traces to each session (E11: 200/200 and 300/300; it was 0/200 before). A fact position holding 4 or more values is still erased in the whole-text decode; then only a sliding fact window can localize.
- **Fragments.** A 10% contiguous fragment of a 9-page copy traced 19/24 on the word channel, 23/24 on facts, 22/24 on claims and 24/24 on any channel (E12). With the fact and claim sentences removed it traced 18/24; an earlier run measured 23/24 on the same code path, and a 480-trial side run measured 422–430/480. 25% and 50% fragments traced 24/24 (E12, synthetic fixtures).
- **Null rates.** E4: 0 false word MATCH in 278,460 pooled null checks (mu = 0.0097, sliding windows included), and 0 false claim MATCH in 326,460 (mu = 0.043). E11: 0 false fact matches in 492,000 (mu = 1.7e-6). E12: 0, 0 and 0 in 100,800 per channel. E13 (real AI rewrites): 0 in 24,000 per channel. These counts bound the per-check rate only to about 1e-5. The 1-in-3.5M budget rests on exact sizes and their unit tests . E4 failed once at `8b7e956` under its old 0-per-run mark; that FAIL stands.
- **The plugin boundary does not stop a rollback.** Restoring an older log and head together still verifies locally; only an independent witness catches it (T7). With the automated witness enabled, the next run refuses it as `prefix_broken` and alerts. Refusal logs stop at 1 MiB; in a fuzz run that was 6,806 entries, and later refusals went unlogged.
- **10,000 fuzzed appends** left a chain that `evidence.py verify` accepts (`verified_local`, 4,087 rows on macOS, 4,173 on CI) with every refusal logged below the cap.
- All of these are fixture measurements, not fleet error rates.
- **A crash or a full disk in the middle of a write ends that log.** The check says `incomplete` or `invalid`, never `verified`, and no more rows are taken. Keep the old lab and start a new one.
- **At its size quota the log stops, and later requests leave no row.** Watch its size and rotate it before then ([how](deploy/README.md)).
- **Anyone who can write as your user can rebuild the log and its head together,** and the local check passes. Only a tip kept elsewhere shows it.
- POSIX only (`fcntl`, file modes). There is no Windows support.

## Roadmap (parked, not in this revision)

- Containerized nginx/Caddy integration tests in CI. Today they are a manual host check.

## Security and license

Report a security problem privately: [SECURITY.md](SECURITY.md). Changes: [CHANGELOG.md](CHANGELOG.md). [MIT License](LICENSE).
