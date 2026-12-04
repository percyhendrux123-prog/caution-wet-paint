---
name: caution-wet-paint
description: "Use when the user asks about Caution: Wet Paint, tracing copied decoy text, marked copies, canary facts, or checking a tamper-evident log. Explains what it does and its limits, and runs the local demo, trace or log check."
---

# Caution: Wet Paint

Caution: Wet Paint is a local demo that marks fictional archive responses with word choices and fictional facts. The archive posts a crawl rule and has a hidden `nofollow` link. An archive request does not establish referral, rule awareness or receipt. The ledger is hash-linked and checked against a separate local head by default.

## Run it (all local)

- Demo: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" demo --home "${CLAUDE_PLUGIN_DATA}"`
- Trace a suspect file: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" trace <file> --home "${CLAUDE_PLUGIN_DATA}"`
- Check the log chain: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" verify --home "${CLAUDE_PLUGIN_DATA}"`

Add `--lab <folder>` to trace or verify against a lab folder of the user's own (one holding `paint.key` and `evidence.jsonl`; it must be owner-only, 0700). The same steps are the `/axiom-wet-paint:demo`, `/axiom-wet-paint:trace` and `/axiom-wet-paint:verify` commands.

## How to talk about results

- A trace can corroborate a candidate with a completed server write, not prove copying, receipt, authorship, ownership or identity. State how many candidates were checked, distinguish word `MATCH` from the semantic fact signal and state when multiple candidates match either channel.
- Heavy editing, summarizing or paraphrasing can erase the marks. A short excerpt may not contain enough marks to trace.
- The log is tamper-evident in the tested cases, not immutable: if someone can rewrite the log and its end record, the local verifier does not catch it.
- `robots.txt` is notice, not access control.
- An evidence pack is a local draft, not an accusation. Separate the observed request, response status, server write and known token origin. Do not send or publish it; external use requires independent human review.

## Lines the project keeps

Everything runs on the owner's own machine. It never scans, probes, contacts or runs code on a visitor's system. The decoy archive holds decoy prose, not instructions for a visitor's AI. Canary facts are fictional. Claims stay within what was measured; the repository's README lists the measured results and limits.
