# Phase 3.4 — Production Deployment & Go-Live Package

Final operational phase. Deploy the completed platform and publish **KB v1.0 (ACTIVE)**. No
architecture/schema/retriever/LangGraph/frontend/API/embedding/connector/business-logic changes.

> **Honest status.** This authoring environment has no DB stack, cloud infra, or provider keys
> (verified: `register` halts at `import sqlalchemy`). Infra provisioning, embed/publish, retrieval
> metrics, and performance numbers are delivered as **reproducible procedures with record-on-execution
> placeholders — no fabricated values**. Measured facts (crawl, quality, determinism, arch_check) are
> labeled as such. KB v1.0 content is real and verified (Phase 3.3); its *activation* is pending the
> runbook in a provisioned environment.

## Operations documentation (Step 12)
- [Deployment Guide](DEPLOYMENT-GUIDE.md) — Steps 1–2 (infra + deps)
- [Production Runbook](PRODUCTION-RUNBOOK.md) — Steps 3–6 (pipeline, publish, verify, eval)
- [Operations Manual](OPERATIONS-MANUAL.md)
- [Monitoring Guide](MONITORING-GUIDE.md) — Step 7
- [Incident Response Guide](INCIDENT-RESPONSE-GUIDE.md)
- [Backup & Restore Guide](BACKUP-RESTORE-GUIDE.md) — Step 10 (DR)
- [Security Guide](SECURITY-GUIDE.md) — Step 8
- [Go-Live Checklist](GO-LIVE-CHECKLIST.md)
- [Knowledge Operations Guide](KNOWLEDGE-OPERATIONS-GUIDE.md) — Step 9

## Sign-off (Step 13)
- [Production Readiness Report](PRODUCTION-READINESS-REPORT.md) — **CONDITIONAL GO**
- [Go-Live Report](GO-LIVE-REPORT.md) — ready to execute
- [KB v1.0 Release Notes](../phase-3.3/KB-v1.0-RELEASE-NOTES.md)
- [Operations Handover](OPERATIONS-HANDOVER.md)
- [Architecture Compliance Report](ARCHITECTURE-COMPLIANCE-REPORT.md) — **PASSED**
- [Project Completion Report](PROJECT-COMPLETION-REPORT.md)

## Config
- [deploy/.env.production.example](../../deploy/.env.production.example) — production env template (secrets vault-referenced)

## Phase 3.3 inputs (real, measured)
[KB v1.0 manifest](../phase-3.3/KB-v1.0-manifest.json) · [Publication](../phase-3.3/PRODUCTION-PUBLICATION-REPORT.md) ·
[Operational](../phase-3.3/OPERATIONAL-VALIDATION-REPORT.md) · [Quality](../phase-3.3/KNOWLEDGE-QUALITY-REPORT.md) ·
[Retrieval Eval](../phase-3.3/RETRIEVAL-EVALUATION-REPORT.md) · [Runbook](../phase-3.3/RUNBOOK.md)
