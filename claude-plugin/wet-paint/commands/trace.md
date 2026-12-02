---
description: Trace a suspect copy of decoy text back to the session it was served to
argument-hint: <file>
allowed-tools: Bash(python3:*)
---

Trace the file `$ARGUMENTS` against the Caution: Wet Paint log with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" trace "$ARGUMENTS" --home "${CLAUDE_PLUGIN_DATA}"
```

If the user names their own lab folder (one holding `paint.key` and `evidence.jsonl`), add `--lab <folder>`. If no lab exists yet, offer `/axiom-wet-paint:demo` first.

Report each session's `verdict` plainly. A `MATCH` means the text matches the copy served to that session; it does not identify who wrote or republished it. `canary_fact_found: True` means that session's fictional canary fact appears in the text. Heavy editing, summaries or paraphrases can erase the marks, and a short excerpt may not carry enough of them, so `no match` is not proof the text is unrelated.
