# Deploy Axiom Caution: Wet Paint (Claude Code plugin)

Runs [Caution: Wet Paint](https://github.com/percyhendrux123-prog/caution-wet-paint) inside Claude Code: a local demo with marked fictional text, a trace that compares word and fact marks against logged candidates, and a check against the local ledger head.

## Install

```sh
claude plugin marketplace add percyhendrux123-prog/caution-wet-paint
claude plugin install axiom-wet-paint@deploy-axiom-wet-paint
```

Needs Python 3.9 or later on your PATH as `python3`. No packages, account, model or API key.

## What you get

| Piece | What it does |
| --- | --- |
| `/axiom-wet-paint:demo` | Runs synthetic loopback traffic, traces a marked fixture and checks the local log. |
| `/axiom-wet-paint:trace <file>` | Reports candidate counts, ambiguity and separate word and fictional-fact results. |
| `/axiom-wet-paint:verify` | Checks the log's hash chain and its end record. |
| `caution-wet-paint` skill | Lets Claude explain what the project does and its limits, and run the same three steps when you ask. |

`trace` and `verify` take `--lab <folder>` for a lab folder of your own (one holding `paint.key` and `evidence.jsonl`). It must be an owner-only (0700) folder; anything else is refused. Trace files must be regular UTF-8 files up to 1 MiB.

## What it touches

- Writes only to the plugin's data folder (`~/.claude/plugins/data/axiom-wet-paint-.../`): a copy of the engine and its `lab/` folder (a random key, the log, the demo's sample texts and an evidence pack draft).
- The demo uses a temporary loopback port and talks only to itself.
- Reads a file only when you pass it to `trace`.
- No network calls beyond loopback, no hooks, no background process after a command ends, no telemetry.

The bundled engine files are byte copies of the repository root versions; a test fails if they drift.

## Limits

A match corroborates a candidate; it does not prove a referral, receipt, copying, authorship or identity. Multiple candidates may match, and heavy editing can erase the marks. The local verifier trusts the local head. `robots.txt` is notice, not access control. Full results and limits: the [repository README](https://github.com/percyhendrux123-prog/caution-wet-paint#readme).

## License

MIT. Not affiliated with or endorsed by Anthropic.
