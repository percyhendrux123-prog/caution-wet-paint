# Plugin boundary (A844)

Goal: input that reaches the engine through an LLM-facing plugin hook cannot corrupt or forge the hash chain.

## Paths from a hook to the ledger

| Hook | Caller input | Runner action | Ledger effect |
|---|---|---|---|
| Hermes `wet_paint_demo`, Claude `/demo` | none | `run_demo.py` in `<home>/engine` | **writes**: `beartrap.Server.record` -> `ChainLog.append` (fields built by the server from loopback HTTP requests) |
| Hermes `wet_paint_trace`, Claude `/trace` | `path`, optional `lab` | `evidence.py trace <copy>` with `RP_LAB=<lab>` | reads ledger and `paint.key`; no write |
| Hermes `wet_paint_verify`, Claude `/verify` | optional `lab` | `evidence.py verify` with `RP_LAB=<lab>` | reads ledger and head; no write |
| any hook | `--home` (Claude command text only; Hermes fixes it) | copies the engine into `<home>/engine` | none directly; a hostile home could swap the engine |

Not reachable from any hook: `evidence.py pack`, `checkpoint`, `init-checkpoint-key`, `verify --witness/--resume`. The runner builds argv from a fixed allow-list, so a hook cannot reach the checkpoint signing key.

## Threats

| # | Threat | Where it enters |
|---|---|---|
| T1 | Malformed JSON / wrong argument types | Hermes tool args; ledger lines on read |
| T2 | Oversized fields or files | tool args, trace file, ledger events |
| T3 | Control characters or newlines in fields | tool args (paths), ledger events |
| T4 | Field injection mimicking chain fields (`prev`, `hash`, `seq`, `ts`) or unknown fields | tool args; events passed to `ChainLog.append` |
| T5 | Path traversal / symlink / special file in a file argument | `path`, `lab`, `--home` |
| T6 | Concurrent writers | two processes appending to one ledger |
| T7 | Replay (re-appending a valid row; duplicate keys; non-canonical re-encoding) | ledger file on disk |
| T8 | Loose permissions (ledger, key, lab dir, work dir) | filesystem |
| T9 | Hook learns or passes a signing-key path | runner argv and environment |

The before/after table (blocked by what, with test names) is in the A844 receipt section of [EVAL-RESULTS.md](EVAL-RESULTS.md#a844-plugin-boundary).
