# Deploy Axiom Caution: Wet Paint, guide edition (Claude Code plugin)

A read-only guide to [Caution: Wet Paint](https://github.com/percyhendrux123-prog/caution-wet-paint) for Claude Code. It explains what the project does, how to read its results and where its limits are. It ships only Markdown, JSON and an image: no code, no hooks, no servers and no pre-approved tools.

## Install

```
/plugin install axiom-wet-paint-guide --marketplace percyhendrux123-prog/caution-wet-paint
```

For the runnable demo, the trace and the log check, use the full plugin or a clean checkout instead; both are described in the repository README:

- [Run it](https://github.com/percyhendrux123-prog/caution-wet-paint#run-and-reproduce)
- [Plugins](https://github.com/percyhendrux123-prog/caution-wet-paint#proxy-and-plugins)

## What you get

| Piece | What it does |
| --- | --- |
| `caution-wet-paint` skill | Lets Claude explain what the project does and its limits, and read results you already have. |
| `/axiom-wet-paint-guide:about` | A plain-English overview, with a link to the runnable demo. |
| `/axiom-wet-paint-guide:explain-results [file]` | Explains demo, trace or log-check output that you paste or name. |

## What it touches

- Runs nothing. Claude reads a file only when you name it for `explain-results`, under your normal permission prompts.
- No network calls, no hooks, no background process, no telemetry.

## Limits

A match corroborates a candidate; it does not prove a referral, receipt, copying, authorship or identity. Word and semantic results can differ, and multiple candidates may match. Heavy editing can erase marks. The local verifier trusts the local head. `robots.txt` is notice, not access control. Full results and limits: the [repository README](https://github.com/percyhendrux123-prog/caution-wet-paint#readme).

## License

MIT. Not affiliated with or endorsed by Anthropic.
