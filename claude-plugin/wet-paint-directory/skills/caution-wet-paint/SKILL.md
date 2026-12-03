---
name: caution-wet-paint
description: "Use when the user asks about Caution: Wet Paint, tracing copied decoy text, marked copies, canary facts, or checking a tamper-evident log. Explains what it does, what its results mean and its limits, and points to the repository for the runnable local demo."
---

# Caution: Wet Paint (guide)

Caution: Wet Paint is a local prototype for tracing copies of decoy text. A site posts a crawl rule in `robots.txt`. A visitor that follows the hidden, `nofollow` link into the disallowed decoy archive receives a copy marked for that session by word choices and a fictional canary fact. The log links each entry to the previous one and keeps a separate record of the expected end.

This plugin is the read-only guide. It ships no code and runs nothing. It explains the project and helps read results the user already has.

## Running the demo

The runnable demo, the trace and the log check live in the GitHub repository: https://github.com/percyhendrux123-prog/caution-wet-paint. Point the user to the repository README for setup and the full local demo:

- Run it: https://github.com/percyhendrux123-prog/caution-wet-paint#run-it
- Plugins with the runnable commands: https://github.com/percyhendrux123-prog/caution-wet-paint#plugins

Do not write install or download commands from memory; link to those sections instead. Everything in the full demo runs on the user's own machine and needs Python 3.9 or later.

## Reading results the user shares

If the user pastes output from the full demo or names a file holding it, read it and explain it in plain English:

- `chain: (True, N)`: the log's hash chain checked out over N rows.
- `(False, k)` from a log check: a change was detected at or near row k.
- A trace `MATCH`: the text matches the copy served to that session. It points to a copy, not to a person.
- `canary_fact_found: True`: that session's fictional canary fact appears in the text.
- `no match`: no session matched. It is not proof the text is unrelated, because edits can erase the marks.

## How to talk about results

- A trace points to the copy served to a session, not to a person, its author or who owns the text.
- Heavy editing, summarizing or paraphrasing can erase the marks. A short excerpt may not contain enough marks to trace.
- The log is tamper-evident in the tested cases, not immutable: if someone can rewrite the log and its end record, the local verifier does not catch it.
- `robots.txt` is notice, not access control.
- An evidence pack is a local draft. It goes to a hosting abuse desk or IC3 only if a person decides. No public naming, retaliation or pursuit.

## Lines the project keeps

Everything runs on the owner's own machine. It never scans, probes, contacts or runs code on a visitor's system. The decoy archive holds decoy prose, not instructions for a visitor's AI. Canary facts are fictional. Claims stay within what was measured; the repository README lists the measured results and limits: https://github.com/percyhendrux123-prog/caution-wet-paint#what-the-original-evals-found
