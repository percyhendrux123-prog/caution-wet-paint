# Caution: Wet Paint

Posted warning. Marked fictional copies. A locally hash-linked record that checks against a separately retained tip.

This is a **local demonstration**, not a hosted security control or an attribution system. The archive posts a crawl rule and has a hidden `nofollow` link, but a request does not establish which link was used, awareness of robots rules, or who made it. Word choices and fictional facts can corroborate a candidate with a completed server write; they do not prove receipt, copying, identity or ownership. The fictional token grants no access.

## Run and reproduce

On a POSIX machine with Python 3.9 or later, run `python3 run_demo.py`. It uses an owned ephemeral loopback port, writes a fresh private synthetic lab and prints its path. No package, account or model is needed. `python3 evidence.py verify` checks the latest demo. `RP_LAB=/path/to/lab` selects a different private lab. `trace FILE` reports word and semantic channels, the candidate population and ambiguity. `pack SESSION` writes a local draft from one locked snapshot, separating the observed request, response status, server write and known token origin. Do not file or publish a draft without independent human review.

```sh
python3 -m unittest discover -s eval
python3 -m unittest discover -s claude-plugin/tests
python3 -m unittest discover -s hermes-plugin/tests
python3 eval/run_all.py                     # full scripted suite; Chrome/Chromium for E1, ps for E7
python3 eval/run_all.py E3 E5 E7 E8 E10 E11 # focused run
python3 eval/run_all.py E3 --ai-agent       # explicit opt-in, defaults to local Claude Code
python3 eval/run_all.py E3 --ai-agent --ai-rows sanitize,unwatermark   # E3b adversarial rows only
```

Use `--ai-agent 'COMMAND ARGS'` to select a trusted tool-disabled command that reads synthetic text on stdin. The opt-in can contact a provider and use subscription quota. Do not supply a visitor log, user data, or credentials. Command failures and empty responses are separate observations, not valid model rewrites; the deterministic results are not a substitute. No AI calls run by default. E1's bot user agents are simulations, not real provider crawlers. See [dated eval results](EVAL-RESULTS.md), [synthetic run receipts](eval/receipts/README.md) and [the historical plan](EVAL-PLAN.md) for the original benchmark.

The fact decoder looks for dates, quantities, IDs and orderings; Reed–Solomon distance permits some errors or omissions, not arbitrary rewriting. Repeated or selected evidence and scanning many candidates affect interpretation. The word-channel null bound is per fixed text and unrelated session under model assumptions; E4 and E10 are not fleet-wide error estimates. IP/time groups and pseudonymous header labels can merge different visitors or split one visitor. Private lab files can retain source IPs; this isn't anonymous telemetry. There is no outbound telemetry.

## Verify and retain a witness

`verify` emits JSON. `verified_local` (exit 0) means the chain agrees with its mutable local head; someone able to rewrite both can defeat that check. `no_anchor` (2), `incomplete` (3), `invalid` (4), and `io_failure` (5) are not positive verdicts. An unverified pack contains no reproduced observations. Cooperative local readers and writers serialize through an advisory lock; this is not transactional power-loss recovery. On an inconsistent startup preserve the old lab and start a new one; do not silently rebuild the head. Existing files must be owner-only before use.

Opt-in export (example assumes a fresh demo lab and fresh output paths):

```sh
umask 077
python3 evidence.py init-checkpoint-key
python3 evidence.py checkpoint --local checkpoint.json --tip-out tip.bin
# Manually transfer ONLY tip.bin (32 raw bytes) to independent trusted retention.
# Bring back the independently retained tip, not a copy pulled from the source lab.
python3 evidence.py verify --witness /private/path/retained-tip.bin
python3 evidence.py verify --resume checkpoint.json
```

`verified_witnessed_prefix` identifies the prefix ending at the independently retained tip. It does not protect later rows or prove completeness, truth or time. The HMAC-signed checkpoint and its separate signing key stay local. `verified_tail` authenticates the supplied checkpoint and checks the boundary and suffix without rescanning earlier bytes; it explicitly says nothing about earlier bytes remaining unchanged. Use full witness verification to recheck those bytes. A signing key exposed to the log writer's adversary is not an independent trust root.

Optional **RFC 3161** using a trusted TSA and OpenSSL (not required by the engine): `openssl ts -query -data tip.bin -sha256 -cert -out tip.tsq`. This makes a query from the digest of **only** the tip. Manually submit that query to your approved TSA, retain its receipt as `tip.tsr`, then verify offline with `openssl ts -verify -queryfile tip.tsq -in tip.tsr -CAfile tsa-ca.pem` and `openssl ts -verify -data tip.bin -in tip.tsr -CAfile tsa-ca.pem`. Use the independently verified tip with `--witness`. The engine never submits a query or trusts a receipt on its own.

## Proxy and plugins

[Loopback proxy examples and operating limits](deploy/README.md) describe trusted CIDRs, streaming headers, deadlines, storage quota, rotation and rejection buckets. E5's synthetic HTTP hop is not a native-daemon test. E7 fails on connection resets; a passing run does not guarantee the same result on another OS or establish hosting capacity. The backend does not scan or contact a visitor and the decoy contains no instructions for the visitor's AI.

Earlier A824 candidates (`587f690`, `6aab1d0`, `9233069`) failed E7 on macOS. The current accept loop (engine unchanged since `ba74f77`) blocks in `accept()`, drains a burst as one batch and hands it to a fixed pool without a lock per accept. On macOS 27.2.1 with `somaxconn=128` it passes E7 at 0 resets; the [current results](EVAL-RESULTS.md) are bound to the commit they ran on. The `listen(128)` regression sends its 200-connection burst from a separate process (`eval/burst_client.py`), so it measures the kernel queue and the accept loop rather than GIL contention inside the test. It has no platform skip and passed 3/3 on this Mac under Python 3.14 and 3/3 under 3.9. It also passed with the older `6aab1d0` and `9233069` acceptors that failed E7 here, so it is a floor check; E7 remains the macOS gate. Reproduce with `python3 -W error eval/run_all.py E7`, or `bash eval/bench/host_gates.sh` for the whole gate set. The shipped baseline's 166 MB peak was a Linux observation; on macOS both builds peak at about 31–36 MB, and no memory improvement is claimed.

**Latency cost of the burst window.** While a burst is arriving, the loop keeps draining for up to 20 ms (`accept_linger`) before waking admission; a lone connection is handed off at once. In an interleaved A/B on this Mac (6 E7 runs each), the ordinary-page **max** during E7 bursts was 0.022–0.164 s against 0.005–0.019 s for `f0b7fc6`; **p95** stayed at 0.002–0.007 s against 0.002–0.003 s. All runs were far under E7's 1 s mark. A 5 ms window and no window each reset connections in 1 of 3 runs, so 20 ms stays. The full-suite wall-time gap (743 s vs 1,180 s) did not reproduce: interleaved, the current engine took 814–1,137 s and `f0b7fc6` 884–1,432 s. See [the A/B](EVAL-RESULTS.md#latency-and-wall-time-ab-f0b7fc6-vs-ba74f77).

## Plugin boundary

Plugin hooks take text from a model, so the runner and the ledger treat every caller value as untrusted ([threat map](BOUNDARY.md)). Tool arguments must match an exact allow-list per tool (`trace`: `path`, optional `lab`; `verify`: optional `lab`; `demo`: none), as strings of at most 1,024 characters with no control characters and no `..` component. A trace file must be a regular, non-symlinked UTF-8 file of at most 1 MiB; the runner reads it once and hands the engine a private copy. A named lab must be an owner-only (0700) folder. `ChainLog.append` accepts only the four event types the server writes, with exact fields, types and sizes; `ts`, `seq`, `prev` and `hash` are set inside `ledger.py` and a caller that supplies one is refused. The verifier accepts only canonical row bytes and a contiguous `seq`. Nothing is coerced: a refusal returns exit 2 (runner) or `SchemaError`, and is logged outside the chain (`<home>/boundary-rejects.jsonl`, `evidence.jsonl.rejects`) as reason, length and SHA-256, never the value. The runner never opens or forwards a key path, and no hook can reach `checkpoint`, `init-checkpoint-key`, `--witness` or `--resume`.

The bundled [Claude Code](claude-plugin/wet-paint/README.md) and [Hermes](hermes-plugin/README.md) plugins run the same local engine. The [guide-only plugin](claude-plugin/wet-paint-directory/README.md) ships no runnable demo.

## Limits

Measured, not projected; details and receipts are in [EVAL-RESULTS](EVAL-RESULTS.md#known-limits-current).

- **An adversarial rewrite defeats tracing.** When local Claude Code was told to keep only verifiable facts and strip numbers, dates, IDs and fictional entities, the semantic channel traced **0/24** and the word channel 0/24. Summary, paraphrase and a generic "remove any watermark" rewrite traced 24/24 on the semantic channel.
- **A text mixing two sessions' full fact sets** traces to neither session on the semantic channel (E11, 0/200).
- **E4 failed once** at `8b7e956`: 1 false word-channel MATCH in 100,000 mixed-text checks, under a 0-per-run mark that fails about 1–2% of clean runs. From `32fecde` E4 uses a calibrated count mark plus an end-to-end tail-exactness test (decision A837-F1); that run passed with 0 false MATCH in 278,460 null checks (0.014 expected). 278k checks bound the per-check rate at 1.1e-5, not 1 in 3.5M; the budget rests on the exactness test.
- **The plugin boundary does not stop a rollback.** Restoring an older log and head together still verifies locally; only an independent witness catches it (A844, T7). Refusal logs stop at 1 MiB; in a fuzz run that was 6,806 entries, and later refusals went unlogged.
- **10,000 fuzzed appends** (A844) left a chain that `evidence.py verify` accepts (`verified_local`, 4,087 rows on macOS, 4,173 on CI) with every refusal logged below the cap.
- The semantic channel had 0 false matches in 492,000 checks of unrelated texts and other sessions' copies (E11). That is a fixture measurement, not a fleet error rate.

## Roadmap (parked, not in this revision)

- Automated witness shipping: a built-in RFC 3161 client or a remote append-only store, with an alert when the unwitnessed tail grows. Today the witness is manual (above).
- Containerized nginx/Caddy integration tests in CI. Today they are a manual host check.

[MIT License](LICENSE)
