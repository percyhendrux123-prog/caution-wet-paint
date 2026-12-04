---
description: "Check the Caution: Wet Paint log chain for edits"
allowed-tools: Bash(python3:*)
---

Check the Caution: Wet Paint log chain with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" verify --home "${CLAUDE_PLUGIN_DATA}"
```

If the user names their own lab folder, add `--lab <folder>`. If no lab exists yet, offer `/axiom-wet-paint:demo` first.

Only `verified_local` (exit 0) means the chain agrees with its local head. Report `no_anchor`, `incomplete`, `invalid` and `io_failure` as unverified. Someone able to rewrite both files can defeat the local check; the optional independent tip protects only its witnessed prefix.
