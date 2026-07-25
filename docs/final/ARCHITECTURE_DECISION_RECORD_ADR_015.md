# ADR-015 — The Embedding Space is the Platform Contract

**Status:** Accepted · **Date:** 2026-07-24 · **Supersedes:** the working assumption that the
platform depends on Gemini.

## Context

Two incidents on 2026-07-24 were initially read as "the platform depends on Gemini." Execution
evidence shows that reading was wrong, and the correction matters because it changes what has to be
governed.

Measured facts:

```
embeddings.vector          vector(1536)
ix_embeddings_vector_hnsw  hnsw (vector vector_cosine_ops) WITH (m=16, ef_construction=64)

 version_number | is_active |     embed_model_version     | dims | count
              1 | f         | gemini:gemini-embedding-001 | 1536 |   204
              3 | t         | gemini:gemini-embedding-001 | 1536 |   131
```

Two KB versions, 335 vectors, **one table and one index**. Versions already coexist; retrieval
scopes by `kb_version_id`. The vendor is incidental. What the platform actually depends on is a
single **comparable vector geometry**.

The dangerous property of that dependency is that violating it produces **no symptom**. A wrong
credential raises; a wrong *geometry* does not. pgvector returns an ordering, the grounding gate
scores it, the reranker ranks it, citations resolve to real documents — and the assistant answers
confidently from chunks chosen by a meaningless distance. Nothing downstream can detect it.

Before this ADR, a KB version recorded `version_number`, `is_active`, `notes` — and nothing about
how its vectors were produced.

## Decision

**Make the embedding space a first-class, governed entity; govern spaces, not providers.**

1. An **embedding space** is `provider · model · dimension · metric · normalization · schema_version`,
   identified by `space_id = sha256(...)[:16]`. Anything altering geometry changes the id.
2. Every KB version **records** its space (eight columns, ADR-015 migration `bee1511f3dc8`).
3. Compatibility is **exact identity** — never similarity, never a subset rule.
4. Violations are **refused**, never degraded, at three layers: startup, readiness, per-query.
5. **1536 / cosine is Platform Embedding Contract v1.** Providers inside it cost one adapter;
   providers outside it require a storage change and an explicit ADR.

## Consequences

### Positive

* **Provider replacement is configuration + KB versioning, not software redesign.** Demonstrated:
  setting `S4F_AI_EMBEDDING_PROVIDER=openai` builds the adapter and computes space
  `3eb8dc66fbf404de` with no code change — and startup then *correctly refuses* because active KB v3
  occupies `e5f577f324510cd7`.
* **The undetectable failure becomes impossible to reach.** A cross-space configuration cannot start,
  cannot report ready, and cannot serve a query.
* **Zero-downtime migration and instant rollback are structural**, because same-dimension versions
  share one index — a property already proven by v1 and v3.
* **Bulk workloads can no longer consume the serving quota** — enforced at the point the embedder is
  constructed, so every caller is covered.

### Negative / accepted costs

* **1536 becomes a real constraint.** Voyage (2048/1024/512/256) and bge-m3 (1024) are excluded
  without a storage change. Accepted: measured cost to migrate the corpus is **<$0.01** with any
  1536-capable vendor, so the contract buys far more than it costs.
* **One extra query per 30 s** for the runtime guard (TTL-cached; zero in steady state).
* **A KB version with vectors from more than one model is unusable.** Deliberate — summarising a
  mixed version into one space would licence the exact comparison this ADR forbids.
* `schema_version` participates in the id, so bumping it invalidates every existing space. Intended:
  it should be a conscious, breaking act.

## Alternatives considered

| Alternative | Rejected because |
|-------------|------------------|
| Govern **providers** rather than spaces | A provider check passes while dimension, metric or normalization differ — the mismatch still occurs |
| Compare `embed_model_version` strings (previous behaviour) | Captures provider and model only; blind to metric, normalization and encoding changes |
| Allow multiple live spaces now | Needs per-space columns/tables and multi-space retrieval; unjustified with one space in use — documented as future evolution instead |
| Detect mismatch at query time only | Too late: the process has already served traffic. Startup refusal is the cheapest correct point |
| Warn instead of refuse | There is no safe degraded behaviour; the alternative to refusing is confident wrongness |

## Implementation

| Component | File |
|-----------|------|
| `EmbeddingSpace`, `DistanceMetric`, `space_id` | `app/ai/embeddings/space.py` |
| Reads recorded / derived / physical space | `app/ai/embeddings/space_repository.py` |
| Per-query guard (TTL-cached) | `app/ai/embeddings/space_guard.py` |
| Bulk-workload credential enforcement | `app/ai/embeddings/workload_governance.py` |
| Startup validation | `app/core/boot_validation.py` |
| Readiness component | `app/health/providers.py` |
| Schema + backfill | `migrations/versions/20260724_1900_bee1511f3dc8_*.py` |
| OpenAI adapter (implemented, **not** active) | `app/ai/providers/adapters.py` |

**Verification:** 226 tests pass (was 196), ruff clean at CI scope, mypy 113 (below the 115
baseline), 8/8 validation checks confirm KB v3, retrieval, citations, LangGraph, APIs, frontend,
vector search and rollback are unchanged.

The backfilled `space_id` computed in SQL matches the Python-computed value exactly
(`e5f577f324510cd7`), so the two implementations cannot drift apart silently.

## Compliance with the freeze

Unchanged: LangGraph topology, retrieval, chunking, prompting, the API layer, the frontend, and
every stored vector. Verified: `git status` shows **0 files changed** under `client/` or
`server/app/api/`, and the embeddings table md5 is byte-identical before and after
(`0ce486f5f5d6f288e7ff2da4be463898`, 335 rows).
