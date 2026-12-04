---
name: caution-wet-paint
description: "Use when the user asks about Caution: Wet Paint, tracing copied decoy text, marked copies, canary facts, or checking a tamper-evident log. Explains what it does, what its results mean and its limits, and points to the repository for the runnable local demo."
---

# Caution: Wet Paint (guide)

Caution: Wet Paint is a local demo that marks fictional archive responses with word choices and fictional facts. The archive posts a crawl rule and has a hidden `nofollow` link. An archive request does not establish referral, rule awareness or receipt. The ledger is hash-linked and checked against a separate local head by default.

This plugin is the read-only guide. It ships no code and runs nothing. It explains the project and helps read results the user already has.

## Running the demo

The runnable demo, the trace and the log check live in the GitHub repository: https://github.com/percyhendrux123-prog/caution-wet-paint. Point the user to the repository README for setup and the full local demo:

- Run it: https://github.com/percyhendrux123-prog/caution-wet-paint#run-and-reproduce
- Plugins with the runnable commands: https://github.com/percyhendrux123-prog/caution-wet-paint#proxy-and-plugins

Do not write install or download commands from memory; link to those sections instead. Everything in the full demo runs on the user's own machine and needs Python 3.9 or later.

## Reading results the user shares

If the user pastes output from the full demo or names a file holding it, read it and explain it in plain English:

- `verified_local`: the checked hash chain agrees with the local head. `no_anchor`, `incomplete`, `invalid` and `io_failure` are not positive local verdicts.
- A trace `MATCH` is the word channel. `semantic.matched` is the separate fictional-fact channel; `canary_fact_found` is a single legacy fact. State the eligible and matching candidate counts and whether several candidates matched either channel.
- No candidate match is not proof the text is unrelated; edits can erase marks.

## How to talk about results

- A trace can corroborate a candidate with a completed server write, not prove copying, receipt, authorship, ownership or identity.
- Heavy editing, summarizing or paraphrasing can erase the marks. A short excerpt may not contain enough marks to trace.
- The log is tamper-evident in the tested cases, not immutable: if someone can rewrite the log and its end record, the local verifier does not catch it.
- `robots.txt` is notice, not access control.
- An evidence pack is a local draft, not an accusation. Separate the observed request, response status, server write and known token origin. Do not send or publish it; external use requires independent human review.

## Lines the project keeps

The demo runs on the owner's own machine. It never scans, probes, contacts or runs code on a visitor's system. The decoy archive holds decoy prose, not instructions for a visitor's AI. Canary facts are fictional. Claims stay within what was measured; see https://github.com/percyhendrux123-prog/caution-wet-paint/blob/main/EVAL-RESULTS.md.
