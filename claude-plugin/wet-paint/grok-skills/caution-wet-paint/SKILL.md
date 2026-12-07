---
name: caution-wet-paint
description: 'Use when asked to run the fictional Wet Paint demo, trace an approved file, or verify the local evidence log.'
disable-model-invocation: true
---

# Caution: Wet Paint

Use only at the user's request. It is a local fictional demo and corroboration tool, not a send guard or proof of who copied anything.

- Demo: `python3 "${GROK_PLUGIN_ROOT}/scripts/wetpaint.py" demo --home "${GROK_PLUGIN_DATA}"`
- Verify: `python3 "${GROK_PLUGIN_ROOT}/scripts/wetpaint.py" verify --home "${GROK_PLUGIN_DATA}"`
- Trace: run the same script with `trace --home "${GROK_PLUGIN_DATA}" -- <file>` only for an explicit user-selected local file. Pass a literal path as one shell-quoted argument; never interpolate the raw command text. Refuse URLs, missing files, and unclear or unapproved paths. Do not print the file contents.

Report how many candidates were checked and distinguish word `MATCH` from fictional-fact corroboration. A match is not proof of copying, receipt, authorship or identity. Edits can erase marks, and the verifier cannot detect a rewritten log *and* head. Do not send or publish evidence.
