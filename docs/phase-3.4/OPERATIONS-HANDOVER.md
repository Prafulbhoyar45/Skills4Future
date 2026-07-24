# Operations Handover — Production AI Platform v1.0

Handover from delivery to the operating team. Everything needed to run, monitor, and evolve the
platform.

## 1. System in one paragraph
A grounded-or-abstain, citation-required RAG assistant over the Skills4Future knowledge base. FastAPI
thin API + AI Runtime (LangGraph, provider-abstracted) retrieve from immutable, role-scoped knowledge
versions stored in PostgreSQL+pgvector. Knowledge is ingested by a connector-based CLI
(crawl→register→approve→embed→index→verify→publish). Frontend (Next.js) contains zero AI.

## 2. Operating documents
| Need | Doc |
|------|-----|
| Provision & deploy | [Deployment Guide](DEPLOYMENT-GUIDE.md) |
| Run the pipeline / publish | [Production Runbook](PRODUCTION-RUNBOOK.md) |
| Day-2 ops | [Operations Manual](OPERATIONS-MANUAL.md) |
| Monitoring | [Monitoring Guide](MONITORING-GUIDE.md) |
| Incidents | [Incident Response Guide](INCIDENT-RESPONSE-GUIDE.md) |
| Backup / DR | [Backup & Restore Guide](BACKUP-RESTORE-GUIDE.md) |
| Security | [Security Guide](SECURITY-GUIDE.md) |
| Knowledge lifecycle | [Knowledge Operations Guide](KNOWLEDGE-OPERATIONS-GUIDE.md) |
| Cutover | [Go-Live Checklist](GO-LIVE-CHECKLIST.md) |

## 3. Key facts & handles
- **CLI:** `python -m app.ingestion.cli {crawl,register,approve,embed,index,verify,publish,resume,validate,stats,clean}`
- **Config:** all env prefixed `S4F_`; production template `deploy/.env.production.example`; secrets in vault.
- **KB v1.0:** 16 documents from skills4future.in; manifest at `docs/phase-3.3/KB-v1.0-manifest.json`; ~190 projected chunks/vectors (dim 1536).
- **Gates:** `evaluation/harness/release_gate.py` (thresholds `gate-v1`, ratify OI-3).
- **Arch guard:** `scripts/arch_check.py` — run in CI; must stay green.

## 4. Known items / open governance
- **S4F-EXTRACT-01** — parser hotfix applied (whole-token boilerplate + void-tag skip). Keep the clean-markup regression + arch_check in CI.
- **KB-DUP-01** — internship batch pages redundant; tune near-dup threshold when convenient.
- **Golden rebind** — author `golden-s4f-v1` bound to real KB v1.0 doc_ids before trusting Step 6 metrics.
- **Governance** — OI-3 thresholds, OI-8 embedding dim, minors/privacy + provider DPAs (from RC1) must be closed.

## 5. Escalation
On-call SRE (serving/infra), Knowledge Ops (pipeline/content), Responsible-AI owner (grounding/abstention).
Sev matrix in [Incident Response Guide](INCIDENT-RESPONSE-GUIDE.md).

## 6. First-week actions for the operating team
1. Provision infra + publish KB v1.0 (runbook) in staging, then prod.
2. Stand up dashboards/alerts; run DR drills.
3. Author + run `golden-s4f-v1`; record gate results.
4. Enable + validate rate-limit and CSRF; complete the security validation table.
5. Complete the Go-Live Checklist; record GO/NO-GO.
