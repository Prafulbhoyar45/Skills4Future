# Production Publication Report — Knowledge Base v1.0

**Phase:** 3.3 Production Knowledge Lifecycle (Operate)
**Source:** https://skills4future.in/ (connector `website:skills4future.in`, v3.1.0)
**Date:** 2026-07-22
**Status:** **CONTENT FINALIZED — VECTOR PUBLISH PENDING** (see §5)

---

## 1. Executive summary

Phase 3.3 operated the *existing* platform against the real public Skills4Future website. A live
crawl produced **16 validated knowledge documents** (22,133 words, 155,413 chars, 100% English),
all normalized to clean Markdown with **zero HTML leakage** and **byte-for-byte deterministic**
output across two independent crawls. Phase 3.1 outputs were verified end-to-end and are consumed
cleanly by the Phase 3.2 loader's `manifest_reader` (16 entries, 0 rejects).

Operating the platform surfaced — and, with explicit authorization, fixed — a real production defect
in the Phase 3.1 extractor (**S4F-EXTRACT-01**) that would otherwise have yielded **zero** documents
from the live site. This is the headline operational finding of the phase.

The register→approve→chunk→embed→index→publish half of the lifecycle **requires a live
PostgreSQL+pgvector and a configured embedding provider**, neither of which exists in this
environment (the DB dependency stack — `sqlalchemy`/`psycopg`/`pgvector` — is not installed). Those
stages are delivered as a **reproducible runbook** ([RUNBOOK.md](RUNBOOK.md)) with report scaffolding;
their metrics are **not fabricated** here.

## 2. What was executed (real results)

| Step | Description | Result |
|------|-------------|--------|
| 1 | Live crawl of skills4future.in (robots-respecting, domain-scoped, auth/PII excluded) | ✅ 22 fetched |
| 2 | Phase 3.1 outputs (manifests, markdown, metadata, checksums, dedup, validation) | ✅ 16 valid, 0 problems |
| 6 | Operational: dedup, incremental, checkpoint, immutable-version semantics | ✅ (see Ops report) |
| 7 | Determinism (repeat crawl) | ✅ 16/16 identical checksums |
| 8 (crawl half) | Crawl telemetry | ✅ captured |
| 9 | Knowledge quality audit | ✅ (see Quality report) |

## 3. Publication counts (measured where possible)

| Metric | Value | Source |
|--------|-------|--------|
| Documents fetched | 22 | statistics.json |
| Documents validated / saved | **16** | statistics.json, validate |
| Documents rejected (thin/form pages) | 5 | errors.json |
| Near-duplicates detected | 1 (`/internship5`) | warnings.json |
| Retries | 0 | statistics.json |
| Total words | 22,133 | measured |
| Total chars (normalized) | 155,413 | measured |
| Languages | en × 16 | metadata |
| Content-root checksum | `ebdd833cbbbcb7f4…` | derived from per-doc checksums |
| **Chunks / Embeddings / Vectors** | **190 (PROJECTED)** | projected at chunk_size=1000/overlap=150; **actuals pending embed run** |
| Published KB version `is_active` | **PENDING** | requires loader publish stage |
| Orphan chunks / orphan vectors | **PENDING** (verify stage) | requires DB |

> Chunk/embedding/vector/orphan counts are **projections or pending**, explicitly *not* presented as
> measured. Step 4's zero-orphan confirmation is produced by `VerificationLoader.verify()` against the
> live DB — see RUNBOOK §4.

## 4. Document inventory (16)

All 16 documents, checksums, and per-doc projected chunk counts are enumerated in
[KB-v1.0-manifest.json](KB-v1.0-manifest.json). Highlights: homepage, about-program, FAQs (814w),
contact, program-partners, gallery, capstone-project-stories, faculty-development-program (704w), and
9 internship/batch pages (1,931–2,762w each).

## 5. Why vector publish is PENDING (honest constraint)

The loader stages import the persistence layer, which begins with `from sqlalchemy import MetaData`.
In this environment:

```
$ python -m app.ingestion.cli register --output .ingestion-store
ModuleNotFoundError: No module named 'sqlalchemy'
```

This is the same offline constraint documented in every prior phase (2.2 onward). Producing KB v1.0's
vectors and the published, `is_active` version requires an environment with the DB stack installed, a
reachable PostgreSQL+pgvector, and a configured embedding provider (`S4F_AI_EMBEDDING_PROVIDER/MODEL`,
`S4F_DB_EMBEDDING_DIMENSION`). Execute [RUNBOOK.md](RUNBOOK.md) there to finalize publication and
populate the PENDING rows above — no code changes required.

## 6. Defect surfaced & fixed — S4F-EXTRACT-01

See [OPERATIONAL-VALIDATION-REPORT.md §Defect](OPERATIONAL-VALIDATION-REPORT.md). Two parser bugs
(over-broad substring boilerplate match; skip-depth leak on HTML void elements) reduced every real
page to 0 content blocks. Fixed under explicit authorization as a surgical, behavior-preserving
Phase 3.1 hotfix (whole-token matching + void-tag handling). `arch_check` remains green; clean-markup
regression verified.

## 7. Sign-off

Content lifecycle (crawl → normalize → verify → quality-audit → determinism): **PASS**.
Vector lifecycle (embed → index → publish → retrieval-eval): **PENDING EXECUTION** in a DB+provider
environment via the runbook. No architecture, connector, chunker, embedding, retriever, API, or
frontend code was added or redesigned.
