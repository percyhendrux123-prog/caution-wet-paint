# Caution: Wet Paint for Hermes

A Hermes plugin that runs [Caution: Wet Paint](https://github.com/percyhendrux123-prog/caution-wet-paint) as three tools: a local demo that marks each served copy of decoy text, a trace that matches a suspect copy to the session it was served to, and a check of the log chain for edits.

## Install

```sh
hermes plugins install percyhendrux123-prog/caution-wet-paint/hermes-plugin --enable
```

Then start a new session and ask Hermes to run the Wet Paint demo. Needs Python 3.9 or later; no packages, account, model key or network service.

## Tools (toolset `wet_paint`)

| Tool | What it does |
| --- | --- |
| `wet_paint_demo` | Runs the demo: scripted local visitors (a crawler that obeys `robots.txt`, a person, a scraper that ignores it), a lightly edited copy of the scraper's pages, a trace and a log check. About 10 to 20 seconds. |
| `wet_paint_trace` | Traces a suspect text file against the log (`path`, optional `lab`). |
| `wet_paint_verify` | Checks the log's hash chain and end record (optional `lab`). |

`lab` points at a lab folder of your own (one holding `paint.key` and `evidence.jsonl`).

## Disclosures

- **Writes:** only to the plugin's data folder (`<HERMES_HOME>/plugin-data/wet-paint/`): a copy of the engine and its `lab/` folder (a random key, the log, the demo's sample texts and an evidence pack draft).
- **Reads:** the bundled engine, a file only when you pass its path to `wet_paint_trace`, and a lab folder only when you name one.
- **Processes:** each tool runs the bundled Python engine as a child process (no shell) and waits for it, with a 180-second limit. The demo's child starts a local server on `127.0.0.1:8797` and stops it before returning.
- **None of:** hooks, network calls beyond loopback, credentials, background threads after a call returns, telemetry, Hermes children.

The engine in `engine/` is a byte copy of the repository root's `paint.py`, `evidence.py`, `beartrap.py` and `run_demo.py`; a test fails if they drift.

## Limits

A match points to the copy served to a session, not to its author or the visitor's identity. Heavy editing, summaries and paraphrases can erase the marks. The log is tamper-evident in the tested cases, not immutable. `robots.txt` is notice, not access control. Full results and limits: the [repository README](https://github.com/percyhendrux123-prog/caution-wet-paint#readme).

## Tests

```sh
python3 -m unittest discover -s hermes-plugin/tests
```

MIT License.
