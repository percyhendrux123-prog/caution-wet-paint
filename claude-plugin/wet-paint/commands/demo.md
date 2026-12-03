---
description: "Run the Caution: Wet Paint demo locally: fake visitors, a marked copy, a trace and a log check"
allowed-tools: Bash(python3:*)
---

Run the Caution: Wet Paint demo on this machine with the Bash tool:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wetpaint.py" demo --home "${CLAUDE_PLUGIN_DATA}"
```

It serves fake pages on 127.0.0.1:8797 to three scripted local visitors (a crawler that reads `robots.txt` and stays out, a person, and a scraper that ignores the rule), then stops the server. It takes about 10 to 20 seconds. Nothing is sent anywhere.

Then explain the output in plain English, line by line:
- `chain: (True, N)`: the log's hash chain checked out over N rows.
- `trace suspect.txt`: which served session the edited copy matches. A `MATCH` points to the copy served to that session, not to a person.
- `trace unrelated.txt`: unrelated text should read `no match`.
- `polite bot or person entered maze: False`: the crawler and the person stayed out.
- `tampered copy verify: (False, k)`: one edited row in a copy of the log was detected.

End with the lab folder path it printed, and say the user can run `/axiom-wet-paint:trace <file>` or `/axiom-wet-paint:verify` next.
