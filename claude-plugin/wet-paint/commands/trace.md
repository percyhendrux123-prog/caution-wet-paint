---
description: Compare suspect text with word and fictional fact marks for logged candidates
argument-hint: <file>
allowed-tools: Bash(python3:*)
---

Trace the file `$ARGUMENTS` against the Caution: Wet Paint log with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" trace "$ARGUMENTS" --home "${CLAUDE_PLUGIN_DATA}"
```

If the user names their own lab folder (one holding `paint.key` and `evidence.jsonl`), add `--lab <folder>`. If no lab exists yet, offer `/axiom-wet-paint:demo` first.

State `candidates`, `matching_candidates` and `ambiguous` from the output. `verdict: MATCH` is a word-channel result; `semantic.matched` is a separate fictional-fact result, and `canary_fact_found` is only a single legacy fact. A match corroborates a candidate, not receipt, authorship, copying or identity. If channels point to different candidates, describe the ambiguity instead of choosing one. With zero candidates, say none were eligible. With candidates but no matches, heavy edits or short excerpts can still erase the marks.
