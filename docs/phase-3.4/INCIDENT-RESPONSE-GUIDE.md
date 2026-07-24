# Incident Response Guide

## Severity
| Sev | Definition | Response |
|-----|-----------|----------|
| **1** | Serving down, data loss, or systematic wrong-grounding/hallucination in production | Page on-call + Responsible-AI owner immediately |
| **2** | Degraded (latency SLO breach, provider outage w/ fallback, pipeline blocked) | On-call within 30m |
| **3** | Minor (single bad answer, non-blocking warning) | Next business day; log finding |

## First response (all Sev-1/2)
1. Acknowledge; open incident channel; assign IC.
2. Capture: request_id(s), traces, KB version, recent deploys/publishes (audit log).
3. Stabilize before root-cause.

## Playbooks
- **Serving down (5xx):** check `/health/ready`, DB reachability, pool exhaustion. Roll back last app Deployment if it correlates. Redis down → rate-limit/cache degraded, not fatal.
- **Wrong grounding / hallucination:** this violates the prime invariant. Immediately consider **knowledge rollback** to the prior KB version (flag flip, [BACKUP-RESTORE](BACKUP-RESTORE-GUIDE.md)). Pull the offending request_id → retrieved chunks + citations to locate cause (bad chunk, stale version, threshold). Re-run the eval gate before re-activating.
- **Provider outage:** confirm fallback provider engaged (`S4F_AI_FALLBACK_PROVIDERS`); check quota/keys; abstention is the safe default if all providers fail.
- **Pipeline failure:** inspect job logs; resume from checkpoint; a blocked `publish` gate is *correct* behavior (unapproved/missing embeddings/verification failure) — fix the cause, don't bypass the gate.
- **DB incident:** failover to replica / PITR restore ([BACKUP-RESTORE](BACKUP-RESTORE-GUIDE.md)); vectors rebuildable from chunks via re-embed if needed.

## Post-incident
Blameless review within 48h: timeline, root cause, corrective actions, and whether an
architecture/quality-gate follow-up is warranted (e.g., a new S4F-* defect ticket like S4F-EXTRACT-01).
