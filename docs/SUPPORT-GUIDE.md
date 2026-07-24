# Support Guide

## Tiers
- **T1 (self-service):** users read grounded answers with citations; abstentions route to escalation.
- **T2 (support agent):** handle escalations (reserved `support_agent` role); create/close records.
- **T3 (engineering/SRE):** incidents via `runbooks/incident-response.md`.

## Common issues
| Symptom | Likely cause | Action |
|---------|--------------|--------|
| "I don't have that information" | out-of-KB / low grounding (by design) | check content-gap report; expand KB |
| 401 / signed out | token expired | re-authenticate |
| Slow / no stream | provider latency/outage | check provider status (admin); fallback/abstain expected |
| Wrong-language answer | language set gap [OI-1] | confirm content exists in language |

## Escalation
Support Agent → Engineering on-call (SEV) → CISO (security) / DPO (privacy). Every interaction has a
**correlation id** (in logs/audit) — collect it for faster triage.
