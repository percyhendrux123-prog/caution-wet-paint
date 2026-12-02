# Deploy Axiom Caution: Wet Paint (Claude Code plugin)

Runs [Caution: Wet Paint](https://github.com/percyhendrux123-prog/caution-wet-paint) inside Claude Code: a local demo that marks each served copy of decoy text, a trace that matches a suspect copy to the session it was served to, and a check of the log chain for edits.

## Install

```sh
claude plugin marketplace add percyhendrux123-prog/caution-wet-paint
claude plugin install axiom-wet-paint@deploy-axiom-wet-paint
```

Needs Python 3.9 or later on your PATH as `python3`. No packages, account, model or API key.

## What you get

| Piece | What it does |
| --- | --- |
| `/axiom-wet-paint:demo` | Runs the demo: three scripted local visitors (a crawler that obeys `robots.txt`, a person, a scraper that ignores it), a lightly edited copy of the scraper's pages, a trace and a log check. About 10 to 20 seconds. |
| `/axiom-wet-paint:trace <file>` | Traces a suspect file against the log and reports a verdict per session. |
| `/axiom-wet-paint:verify` | Checks the log's hash chain and its end record. |
| `caution-wet-paint` skill | Lets Claude explain what the project does and its limits, and run the same three steps when you ask. |

`trace` and `verify` take `--lab <folder>` for a lab folder of your own (one holding `paint.key` and `evidence.jsonl`).

## What it touches

- Writes only to the plugin's data folder (`~/.claude/plugins/data/axiom-wet-paint-.../`): a copy of the engine and its `lab/` folder (a random key, the log, the demo's sample texts and an evidence pack draft).
- The demo listens on `127.0.0.1:8797` for a few seconds and talks only to itself.
- Reads a file only when you pass it to `trace`.
- No network calls beyond loopback, no hooks, no background process after a command ends, no telemetry.

The engine in `engine/` is a byte copy of the repository root's `paint.py`, `evidence.py`, `beartrap.py` and `run_demo.py`; a test fails if they drift.

## Limits

A match points to the copy served to a session, not to its author or the visitor's identity. Heavy editing, summaries and paraphrases can erase the marks. The log is tamper-evident in the tested cases, not immutable. `robots.txt` is notice, not access control. Full results and limits: the [repository README](https://github.com/percyhendrux123-prog/caution-wet-paint#readme).

## License

MIT. Not affiliated with or endorsed by Anthropic.
