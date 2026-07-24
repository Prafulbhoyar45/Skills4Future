# RC2 Production Certification

**Date:** 2026-07-24 · Every figure below is execution output from this remediation run. No result is fabricated; unresolved items are stated as unresolved.

# VERDICT: ⚠️ **READY WITH CONDITIONS**

Both **CRITICAL deployment blockers are cleared** and every remediation ships with automated
verification. Two conditions remain — one runtime security gap that is deliberately not activated,
and one knowledge-base data condition that needs a maintenance window. Neither prevents deployment;
both must be tracked and closed.

## Gate status

| Gate | RC1 | **RC2** | Evidence |
|------|:---:|:-------:|----------|
| Source control + rollback | ❌ | ✅ **PASS** | commit `f2f7e74`, 944 files, tag `v1.0.0-rc2`, 0 secrets staged |
| Reproducible schema | ❌ | ✅ **PASS** | clean DB → 34 tables + HNSW; 5 tests |
| Test suite green | ❌ | ✅ **PASS** | backend 134/0; frontend 13/0 |
| Coverage gate (70%) | ❌ 41.57% | ✅ **PASS** 70.19% | pytest-cov |
| Secret hygiene | ❌ | ✅ **PASS** | production fail-fast validator, 6 tests |
| Prompt-injection defence | ❌ | ⚠️ **CONDITIONAL** | configurable layer + 20 tests, **not enforced at runtime** |
| Retrieval quality | ❌ regression | ⚠️ **CONDITIONAL** | prevention shipped; **pre-existing duplicates still indexed** (67.5% / 86.8%) |
| Citation integrity | ✅ | ✅ **PASS** | grounded answers carry 6 citations; abstentions carry none |
| Grounded-or-abstain | ✅ | ✅ **PASS** | re-verified live after all changes |
| Vector store | ✅ | ✅ **PASS** | HNSW, 46–47 ms ANN |
| Architecture integrity | ✅ | ✅ **PASS** | no public API, schema, pipeline, LangGraph, embedding or prompt change |
| Deployment artifacts | ✅ | ✅ **PASS** | Dockerfiles + compose (4 services) |

**10 of 12 gates PASS; 2 CONDITIONAL; 0 FAIL.**

## Conditions to close before full certification

| # | Condition | Severity | Action |
|---|-----------|:--------:|--------|
| 1 | **Injection detectors are not invoked in the chat path.** Indirect prompt injection via ingested documents is unmitigated at runtime. | High | Authorise wiring the (already tested, configurable) detector into the request path, with a behavioural regression run. |
| 2 | **Duplicate documents remain in the live index**, so the retrieval regression persists (accuracy@1 67.5% vs the 78.1% pre-PDF baseline). Purging is blocked by `citations` foreign keys. | High | Republish a de-duplicated KB version with the now-active guard and flip `is_active` in a maintenance window. Immutable versioning makes this reversible. |

## Why not PRODUCTION READY
A measured, unresolved retrieval regression and an unenforced injection defence are material to a
production RAG service. Certifying otherwise would overstate the evidence.

## Why not NOT READY
Both RC1 CRITICAL blockers are objectively cleared: the platform is now version-controlled,
release-tagged, and its schema is provably reproducible on a clean environment. All test gates pass.
The residual items are a scheduled data operation and an authorisation decision — not defects that
block deployment or rollback.

## Certified in this release
Version control and release governance · reproducible database schema · production secret hygiene ·
configurable injection validation layer · duplicate-ingestion prevention · quarantine of the
mislabelled document with continued image-only exclusion (no OCR) · green test suites above the
coverage gate · unchanged public APIs, architecture, retrieval pipeline and prompts.
