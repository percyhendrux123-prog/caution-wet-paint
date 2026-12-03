---
description: "Check the Caution: Wet Paint log chain for edits"
allowed-tools: Bash(python3:*)
---

Check the Caution: Wet Paint log chain with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" verify --home "${CLAUDE_PLUGIN_DATA}"
```

If the user names their own lab folder, add `--lab <folder>`. If no lab exists yet, offer `/axiom-wet-paint:demo` first.

`(True, N)` means the chain of N rows checked out and its end matches the separate end record. `(False, k)` means a change was detected at or near row k. Say the limit plainly: if someone can rewrite both the log and its end record, this local check does not catch it. The log is tamper-evident in the tested cases, not immutable.
