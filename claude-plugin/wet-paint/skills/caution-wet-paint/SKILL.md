---
name: caution-wet-paint
description: "Use when the user asks about Caution: Wet Paint, tracing copied decoy text, marked copies, canary facts, or checking a tamper-evident log. Explains what it does and its limits, and runs the local demo, trace or log check."
---

# Caution: Wet Paint

Caution: Wet Paint is a local prototype for tracing copies of decoy text. A site posts a crawl rule in `robots.txt`. A visitor that follows the hidden, `nofollow` link into the disallowed decoy archive receives a copy marked for that session by word choices and a fictional canary fact. The log links each entry to the previous one and keeps a separate record of the expected end.

## Run it (all local)

- Demo: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" demo --home "${CLAUDE_PLUGIN_DATA}"`
- Trace a suspect file: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" trace <file> --home "${CLAUDE_PLUGIN_DATA}"`
- Check the log chain: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" verify --home "${CLAUDE_PLUGIN_DATA}"`

Add `--lab <folder>` to trace or verify against a lab folder of the user's own (one holding `paint.key` and `evidence.jsonl`). The same steps are the `/axiom-wet-paint:demo`, `/axiom-wet-paint:trace` and `/axiom-wet-paint:verify` commands.

## How to talk about results

- A trace points to the copy served to a session, not to a person, its author or who owns the text.
- Heavy editing, summarizing or paraphrasing can erase the marks. A short excerpt may not contain enough marks to trace.
- The log is tamper-evident in the tested cases, not immutable: if someone can rewrite the log and its end record, the local verifier does not catch it.
- `robots.txt` is notice, not access control.
- An evidence pack is a local draft. It goes to a hosting abuse desk or IC3 only if a person decides. No public naming, retaliation or pursuit.

## Lines the project keeps

Everything runs on the owner's own machine. It never scans, probes, contacts or runs code on a visitor's system. The decoy archive holds decoy prose, not instructions for a visitor's AI. Canary facts are fictional. Claims stay within what was measured; the repository's README lists the measured results and limits.
