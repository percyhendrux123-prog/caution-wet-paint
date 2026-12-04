# Red Paint guardrails

This working prototype uses synthetic visitors and fictional decoy text on a loopback service. For the demo, the measurements, and the limits, see [README](README.md).

## Lines we keep

1. Everything runs on our ground. We never scan, probe, contact or run code on a visitor’s system.
2. We never give the visitor’s AI instructions. The maze is plain decoy prose, not a prompt-injection counterattack.
3. The archive is disallowed in `robots.txt` and has a hidden `nofollow` link. A request does not establish how it got there or whether the requester knew the rule.
4. Canary facts are fictional. We never say anything false about a real person or business, and we never poison shared data.
5. The local service has depth, concurrency, deadline and storage limits. Loopback tests are not a hosting capacity guarantee.
6. A pack is a local draft, not an accusation. Separate observed requests, response status, server writes and known token origins. No external use without independent human review.
7. Claims stay within what we measured.
