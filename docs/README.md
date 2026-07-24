# Documentation Index

Central documentation for the Skills4Future AI Chat Agent.

## Status

**Phase 3.4 — Production Deployment & Go-Live** ✅ package complete →
[Phase 3.4 Package](phase-3.4/README.md) · [Production Readiness](phase-3.4/PRODUCTION-READINESS-REPORT.md)
(**CONDITIONAL GO**) · [Architecture Compliance](phase-3.4/ARCHITECTURE-COMPLIANCE-REPORT.md) (**PASSED**) ·
[Project Completion](phase-3.4/PROJECT-COMPLETION-REPORT.md). Full ops package (9 guides) + sign-off set +
production config template. Infra/publish/eval/perf delivered as reproducible runbooks with
record-on-execution placeholders — **no fabricated metrics**.

**Phase 3.3 — Live Knowledge Population & Operational Validation** ✅ content complete →
[Exit Report](PHASE-3.3-EXIT-REPORT.md) · [KB v1.0 manifest](phase-3.3/KB-v1.0-manifest.json). Real
crawl of skills4future.in → **KB v1.0: 16 documents**, verified, deterministic (16/16 identical
checksums), quality-audited (0 HTML leakage). Surfaced + fixed a real extractor defect
(**S4F-EXTRACT-01**, authorized hotfix). Vector publish/retrieval-eval pending DB+provider (runbook).

**Phase 3.2 — Enterprise Knowledge Registration, Embedding & Vector Indexing** ✅ complete →
[Exit Report](PHASE-3.2-EXIT-REPORT.md) · [Loader Guide](ingestion/loader/README.md). A thin loader
that consumes Phase 3.1 output and drives the FROZEN services (register→approve→chunk→embed→vector→
verify→publish) — **no duplicate implementations, no existing module modified**; gated publish flips
only `is_active` so the unchanged AI Runtime serves new knowledge. Offline core 6/6; arch-check green.

**Phase 3.1 — Enterprise Knowledge Ingestion Framework** ✅ complete →
[Exit Report](PHASE-3.1-EXIT-REPORT.md) · [Ingestion Guide](ingestion/README.md). A generic,
connector-based subsystem producing normalized knowledge (Markdown + metadata + manifests) for the
existing Knowledge Platform to embed later — **no AI/embeddings**; verified offline; arch-check green.

**Phase 2.9 — Release Readiness & Production Sign-off** ✅ complete (RC1) →
[Production Readiness Report](PHASE-2.9-EXIT-REPORT.md) · [RC1 package](../release/RC1/) ·
[Governance Decision Log](governance/DECISION-LOG.md) · [Compliance](compliance/) · [Handover](handover/README.md).

**Recommendation: CONDITIONAL GO** — engineering-complete & architecturally verified (offline gates
7/7 PASS); Full production GO conditional on closing governance/data blockers (minors/privacy,
provider DPAs, thresholds OI-3, embedding OI-8) + the networked validation run.

Prior phases:
- **2.8 Evaluation & Hardening** — [Exit Report](PHASE-2.8-EXIT-REPORT.md) · [Release artifacts](release/).
- **2.7 Frontend** — [Exit Report](PHASE-2.7-EXIT-REPORT.md) · [Guide](frontend/README.md).
- **2.6 API Layer** — [Exit Report](PHASE-2.6-EXIT-REPORT.md) · [Guide](api/README.md).
- **Phase 2.5 — AI Layer** — [Exit Report](PHASE-2.5-EXIT-REPORT.md) · [AI Guide](ai/README.md).
- **Phase 2.4 — Knowledge** — [Exit Report](PHASE-2.4-EXIT-REPORT.md) · [Knowledge Guide](knowledge/README.md).
- **Phase 2.3 — Backend** — [Exit Report](PHASE-2.3-EXIT-REPORT.md) · [Backend Guide](backend/README.md).
- **Phase 2.2 — Database** — [Exit Report](PHASE-2.2-EXIT-REPORT.md) · [Database Guide](database/README.md).
- **Phase 2.1 — Foundation** — [Exit Report](PHASE-2.1-EXIT-REPORT.md) · [Readiness Checklist](REPOSITORY-READINESS-CHECKLIST.md).

## Guides

| Doc | Purpose |
|-----|---------|
| [Developer Guide](developer-guide.md) | Day-to-day workflow, commands, conventions |
| [Environment Guide](environment-guide.md) | Prerequisites & local environment setup |
| [Repository Guide](repository-guide.md) | What every folder is and where things live |
| [Coding Standards](coding-standards.md) | Naming, formatting, structure (LLD §16/§17) |
| [Branch Strategy](branch-strategy.md) | Branching, merge, versioning, protection |
| [Dependency Policy](dependency-policy.md) | Pinning, updates, license, security |
| [Secrets Management](secrets-management.md) | Secret handling (SIDA §5) |

## Architecture (frozen v1.0)

The eight approved documents are the **source of truth** and live under
[docs/architecture/](architecture/README.md). Architecture is **frozen** — changes
require an ACR (ARB §18).

## Decisions & Runbooks

- [Architecture Decision Records](adr/README.md) — implementation-level decisions.
- [Runbooks](runbooks/README.md) — operational procedures (structure established now).

## Roadmap (ARB §13)

```
Foundation (2.1 ✅) → Database (2.2 ✅) → Backend (2.3 ✅) → Knowledge (2.4 ✅)
  → AI Layer (2.5 ✅) → API (2.6 ✅) → Frontend (2.7 ✅) → Eval & Hardening (2.8 ✅)
  → Release Readiness / RC1 (2.9 ✅ ← COMPLETE) → [Governance closure] → Pilot → Production
```
All nine implementation phases complete. Remaining path to production is governance/data closure,
not engineering.
