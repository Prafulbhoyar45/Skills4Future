# Architecture Scorecard — Final Certification Review

**Date:** 2026-07-24 · **Board:** independent Enterprise Architecture Review Board ·
**Supersedes:** the RC1 scorecard of 2026-07-23 (superseded content retained in git history).
**Method:** every claim re-verified by execution; nothing accepted on assertion. No code,
configuration, schema or data was modified during this audit.

Scores 0–10, each with evidence and verification class (**EXEC** executed now · **TEST** suite ·
**INSP** inspection · **NOT VERIFIED**).

| # | Dimension | Score | Class | Evidence |
|---|-----------|:-----:|-------|----------|
| 1 | **Architecture** | **8.5** | EXEC/INSP | Ports-and-adapters holds: `EmbeddingProvider`/`LLMProvider` ports, config-driven factory, DI at the composition root. Adding OpenAI cost one adapter + one allow-list entry — proven by selecting it with configuration alone. Deductions: `_EMBEDDING_DIM` binds the ORM column at import time; exactly one live embedding space. |
| 2 | **Reliability** | **6.0** | EXEC | Grounded-or-abstain held through a two-provider outage: no fabricated answers, no invented citations. Rollback executed live (v3→v1→v3; v1 retains 204 vectors). **Deductions:** two KB versions can be active simultaneously with non-deterministic resolution (F-01); no circuit breaker (~3.8 s/request under outage); platform currently answers nothing (F-03). |
| 3 | **Security** | **8.0** | EXEC/INSP | Real key only in git-ignored `server/.env`; no tracked file contains it; `.env.example` placeholders only. `_unhandled_handler` leaks nothing (logs type, returns generic envelope). JWT production secret fail-fast. Deductions: DB credential ungated in production (M-11); space mismatch surfaces as 500 rather than 503. |
| 4 | **Maintainability** | **8.0** | EXEC | 226 tests, ruff clean at CI scope (`ruff check .`), mypy **113** vs a 115 baseline — debt reduced, not suppressed. Small single-purpose modules. Deduction: 71.65% coverage against a 70% gate is thin, and the newest safety-critical module is at 44%. |
| 5 | **Operational Readiness** | **6.5** | EXEC | Readiness exposes six independent dependency states and correctly returned `is_ready=False` during the live outage; preflight exits non-zero on user impact; runbooks are executable. Deductions: zero load evidence (F-04); 1.75 s cold readiness latency from network probes; E2E absent from CI. |
| 6 | **Governance** | **8.5** | EXEC | Embedding space recorded per KB version; SQL-backfilled and Python-computed `space_id` agree exactly (`e5f577f324510cd7`); credential profiles enforced where the embedder is constructed, not only in scripts; mock embedders refused (10 tests). Deduction: the "exactly one active version" invariant is procedural, not schema-enforced (F-01). |
| 7 | **Testing** | **6.0** | EXEC | Good breadth: 13 boot-validation, 23 space, 10 mock-guard, 6 procurement. **Deductions:** the per-query enforcement path has **zero** tests (`space_guard.py` 44%; `check()` lines 87–114 uncovered); migration tests skipped in CI; E2E never runs automatically; no load tests. |
| 8 | **Documentation** | **8.5** | INSP | ADR-015 carries context, decision, consequences, alternatives with rejection rationale, and compliance. Earlier reports carry visible corrections rather than silent edits. Deduction: multiple documents state "Embedding Space Governance complete" when half of it is untested (F-02). |
| 9 | **Future Evolution** | **8.0** | EXEC/INSP | Contract v1 (1536/cosine) reduces vendor swap to one adapter; multi-space evolution documents the eight required changes and correctly identifies that `VectorStore` routing would break the retrieval freeze. Deduction: providers outside 1536 require a storage change — a real constraint, honestly stated. |
| 10 | **Production Risk** | **5.5** | EXEC | *(Higher = lower risk.)* Cannot serve a query today; no concurrency evidence at the stated scale; the safety guard's rejection path has never executed; migrations unverified in CI. Offset by proven KB immutability (md5 `0ce486f5f5d6f288e7ff2da4be463898`, 335 rows), proven rollback, and no fabricated answers under failure. |

## Weighted view

| Band | Dimensions | Mean |
|------|-----------|-----:|
| Design & governance | Architecture, Governance, Future Evolution, Documentation | **8.4** |
| Execution assurance | Reliability, Testing, Operational Readiness, Production Risk | **6.0** |
| Security | Security | **8.0** |

**Overall: 7.35 / 10**

## The finding behind the split

**The design is enterprise-grade; the evidence that it works under production conditions is not.**
Nearly every deduction is an unexecuted verification rather than a structural flaw — with one
exception, F-01, where the central guarantee of ADR-015 is enforced by procedure rather than by the
schema. That one is a genuine gap, and it is small: a unique partial index and an `ORDER BY`.

## Score movement on remediation

| Action | Dimension | → |
|--------|-----------|---|
| Unique index + deterministic ordering (F-01) | Reliability · Governance | 7.5 · 9.5 |
| Test the guard's rejection path (F-02) | Testing | 7.5 |
| Restore embedding capability (F-03) | Production Risk | 7.0 |
| Load test at target concurrency (F-04) | Operational Readiness · Production Risk | 8.0 · 8.0 |
| DB + E2E tests in CI (F-05, F-06) | Testing | 8.5 |

All five would place the platform near **8.7 / 10**.
