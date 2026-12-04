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
python3 eval/run_all.py E3 E5 E7 E8 E10     # focused A824 run
python3 eval/run_all.py E3 --ai-agent       # explicit opt-in, defaults to local Claude Code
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

Earlier A824 candidates (`587f690`, `6aab1d0`, `9233069`) failed E7 on macOS. This revision blocks in `accept()`, drains a burst as one batch and hands it to a fixed pool without a lock per accept. On macOS 27.2.1 with `somaxconn=128`, E7 passed 5/5 serial runs and 3/3 runs interleaved with the shipped `f0b7fc6`, all at 0 resets. The full suite passed 9/9. Reproduce with `python3 -W error eval/run_all.py E7`, or `bash eval/bench/host_gates.sh` for the whole gate set. The in-process `listen(128)` unit test still fails on macOS, and so does a bare accept loop under the same burst; it passes on Linux. See the [dated macOS results](EVAL-RESULTS.md#a824-host-round-6-blocking-accept-batch-on-macos--2026-12-04-utc). The shipped baseline's 166 MB peak was a Linux observation; on macOS both builds peak at about 31–36 MB, and no memory improvement is claimed.

The bundled [Claude Code](claude-plugin/wet-paint/README.md) and [Hermes](hermes-plugin/README.md) plugins run the same local engine. The [guide-only plugin](claude-plugin/wet-paint-directory/README.md) ships no runnable demo.

[MIT License](LICENSE)
