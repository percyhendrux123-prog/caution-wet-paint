# Red Paint guardrails

This working prototype uses synthetic visitors and fictional decoy text on a loopback service. For the demo, the measurements, and the limits, see [README](README.md).

## Lines we keep

1. Everything runs on our ground. We never scan, probe, contact or run code on a visitor’s system.
2. We never give the visitor’s AI instructions. The maze is plain decoy prose, not a prompt-injection counterattack.
3. The archive is disallowed in `robots.txt` and the entry link is hidden and `nofollow`. A visitor who ignores the notice can still enter.
4. Canary facts are fictional. We never say anything false about a real person or business, and we never poison shared data.
5. Our own cost is capped: depth limit, connection limit, and a slow drip that sleeps between chunks.
6. A pack goes to a hosting abuse desk or IC3 only when a person decides. No public naming, retaliation or pursuit.
7. Claims stay within what we measured.
