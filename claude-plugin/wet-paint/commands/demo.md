---
description: "Run the Caution: Wet Paint demo locally: fake visitors, a marked copy, a trace and a log check"
allowed-tools: Bash(python3:*)
---

Run the Caution: Wet Paint demo on this machine with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" demo --home "${CLAUDE_PLUGIN_DATA}"
```

It serves fictional pages to synthetic fixtures on a temporary loopback port, then stops the server. Nothing is sent beyond loopback.

Then explain the output in plain English, line by line:
- `chain: verified_local`: the fixture's hash chain agrees with its local head.
- `edited fixture rejected: True`: the verifier rejected the altered log fixture.
- `polite bot or person entered maze: False`: neither synthetic control had an archive request observed.
- `fake token returned 401`: the token granted no access.
- `trace fixture matched`: the expected candidate passed the word-channel check. A trace result is corroboration, not receipt or identity; use `trace` for candidate counts, ambiguity and separate word and semantic results.

End with the lab folder path it printed, and say the user can run `/axiom-wet-paint:trace <file>` or `/axiom-wet-paint:verify` next.
