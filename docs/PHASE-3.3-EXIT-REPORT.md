# Phase 3.3 — Exit Report

**Phase:** 3.3 Live Knowledge Population & Operational Validation
**Date:** 2026-07-22 · **Status:** ✅ COMPLETE (content lifecycle) · vector publish & retrieval eval **PENDING EXECUTION** (DB+provider env)

## 1. Objective
Operate the existing platform against the real public Skills4Future website and produce Knowledge
Base v1.0 — no new features, only operate.

## 2. Executed (real results)
| Step | Result |
|------|--------|
| 1 Live crawl | 22 pages fetched from skills4future.in (robots-respecting, domain-scoped, ~13.5s) |
| 2 Phase 3.1 outputs | **16 valid documents**, 0 validation problems; 16/16 checksums independently verified; Phase 3.2 `manifest_reader` consumes store with 0 rejects |
| 6 Operational | dedup (1 near-dup removed), incremental (to_process=0 when unchanged; correct new/changed/deleted), checkpoint round-trip |
| 7 Determinism | **16/16 identical checksums** across two independent crawls |
| 8 (crawl) | telemetry captured (fetched/validated/invalid/duplicates/retries/duration) |
| 9 Quality audit | 0 HTML leakage, titles/headings/tables/lists preserved, language=en, metadata correct |

## 3. Headline finding — defect surfaced & fixed (S4F-EXTRACT-01)
Operating the connector against the real site exposed a production-blocking defect that synthetic
fixtures could not: the first crawl produced **0 documents**. Two parser bugs — substring boilerplate
matching (`ad` inside `animate__animated`) and skip-depth leakage on HTML void elements — reduced
every page to 0 content blocks. Fixed under explicit user authorization as a surgical,
behavior-preserving Phase 3.1 hotfix (whole-token matching + void-tag handling). `arch_check` green;
clean-markup regression passes. Post-fix: 16 documents.

## 4. Not executed here (honest constraint — no fabricated metrics)
Steps 3–5 and the embed/publish half of Step 8 require a DB stack + PostgreSQL/pgvector + embedding &
LLM providers, absent in this environment (`register` halts at `import sqlalchemy`). Delivered as a
reproducible [RUNBOOK](phase-3.3/RUNBOOK.md) + report scaffolding; Step 5 additionally requires a
KB-v1.0-bound golden set (existing golden uses placeholder doc-ids).

## 5. Deliverables
[KB-v1.0-manifest.json](phase-3.3/KB-v1.0-manifest.json) · [Production Publication Report](phase-3.3/PRODUCTION-PUBLICATION-REPORT.md) ·
[Operational Validation Report](phase-3.3/OPERATIONAL-VALIDATION-REPORT.md) · [Knowledge Quality Report](phase-3.3/KNOWLEDGE-QUALITY-REPORT.md) ·
[Retrieval Evaluation Report](phase-3.3/RETRIEVAL-EVALUATION-REPORT.md) · [Runbook](phase-3.3/RUNBOOK.md) · [KB v1.0 Release Notes](phase-3.3/KB-v1.0-RELEASE-NOTES.md).

## 6. Verdict
Content lifecycle: **PASS**. KB v1.0 content is finalized, verified, deterministic, and ready to
vectorize/publish via the runbook. Invariants preserved; arch_check green.
