# Caution: Wet Paint for Hermes

A Hermes plugin that runs [Caution: Wet Paint](https://github.com/percyhendrux123-prog/caution-wet-paint): a local demo with marked fictional text, a trace that compares word and fact marks against logged candidates, and a check against the local ledger head.

## Install

```sh
hermes plugins install percyhendrux123-prog/caution-wet-paint/hermes-plugin --enable
```

Then start a new session and ask Hermes to run the Wet Paint demo. Needs Python 3.9 or later; no packages, account, model key or network service.

## Tools (toolset `wet_paint`)

| Tool | What it does |
| --- | --- |
| `wet_paint_demo` | Runs synthetic loopback traffic, traces a marked fixture and checks the local log. |
| `wet_paint_trace` | Reports candidate counts, ambiguity and separate word and fictional-fact results (`path`, optional `lab`). |
| `wet_paint_verify` | Checks the log's hash chain and end record (optional `lab`). |

`lab` points at a lab folder of your own (one holding `paint.key` and `evidence.jsonl`). It must be an owner-only (0700) folder; anything else is refused. Trace files must be regular UTF-8 files up to 1 MiB.

## Disclosures

- **Writes:** only to the plugin's data folder (`<HERMES_HOME>/plugin-data/wet-paint/`): a copy of the engine and its `lab/` folder (a random key, the log, the demo's sample texts and an evidence pack draft).
- **Reads:** the bundled engine, a file only when you pass its path to `wet_paint_trace`, and a lab folder only when you name one.
- **Processes:** each tool runs the bundled Python engine as a child process (no shell) and waits for it. The demo's server uses a temporary loopback port and stops before returning.
- **None of:** hooks, network calls beyond loopback, credentials, background threads after a call returns, telemetry, Hermes children.

The bundled engine files are byte copies of the repository root versions; a test fails if they drift.

## Limits

A match corroborates a candidate; it does not prove a referral, receipt, copying, authorship or identity. Multiple candidates may match, and heavy editing can erase the marks. The local verifier trusts the local head. `robots.txt` is notice, not access control. Full results and limits: the [repository README](https://github.com/percyhendrux123-prog/caution-wet-paint#readme).

## Tests

```sh
python3 -m unittest discover -s hermes-plugin/tests
```

MIT License.
