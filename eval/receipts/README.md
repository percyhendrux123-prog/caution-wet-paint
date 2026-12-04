# Synthetic eval receipts

These are dated observations, not acceptance of a hosted service. Reproduce from the repository root with the command in each receipt. A full receipt records the tested engine and harness revisions, SHA-256 of engine/harness inputs and bundled fixtures, runtime, process exit, and the full scripted result (including skipped rows). The fixture mix is synthetic: bundled prose, this Python runtime's pydoc, and generated localhost traffic. No raw logs, keys, provider outputs, home paths or machine names are included. Fixed synthetic IPs in the E5 fixtures are not client addresses.

- `A824-full-*`: full run summaries. Older E5 wording that equated a group with an actor was editorially corrected during archival; measurements are unchanged and the original summary hash is retained. The earlier focused receipt is preserved as historical; its E5 pass label is superseded by the candidate's clustering-only wording.
- `A824-checks-20261204.json`: local unit/demo executions, failed regression controls and the unsuccessful AI opt-in preflight. A missing executable is not a model result.

Create a new dated receipt for a new run, even on failure. A fresh runner prints its exclusive results path. If it exits before writing a result (for example, missing optional CLI), record the command, observed exit and diagnostic, not fabricated rows. Before checking in a receipt, review it for absolute paths, hostnames, keys, raw traffic and provider output. Keep native validation and genuinely opted-in model results distinct from Linux scripted results.
