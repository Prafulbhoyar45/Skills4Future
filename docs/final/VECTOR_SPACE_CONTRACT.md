# Platform Embedding Contract v1

**Date:** 2026-07-24 · **Status:** Ratified (ADR-015) · Answers TASK 6.

## The contract

> **Platform Embedding Contract v1 — every vector stored in, and every query issued against, the
> Skills4Future knowledge base occupies a 1536-dimensional, L2-normalized, cosine-similarity vector
> space.**

```
dimension      1536
metric         cosine  (pgvector `vector_cosine_ops`, operator `<=>`)
normalization  L2 (unit norm)
storage        embeddings.vector  vector(1536)
index          ix_embeddings_vector_hnsw  hnsw (m=16, ef_construction=64)
schema version 1
```

Verified against the live database, not asserted:

```
format_type → vector(1536)
indexdef    → CREATE INDEX ix_embeddings_vector_hnsw ON public.embeddings
              USING hnsw (vector vector_cosine_ops) WITH (m='16', ef_construction='64')
```

## Should `vector(1536)` become the contract? — Yes

### It already is one, de facto

`vector(1536)` and a single HNSW index mean exactly one comparable geometry can be live. That was
true before this ADR; it was simply unwritten, which is why nothing prevented activating a KB the
runtime could not legally query.

### Naming it converts a hidden constraint into a governed one

| | Before | After |
|---|--------|-------|
| Where the constraint lived | implicit in DDL | declared, recorded per KB version |
| Violation detected | never (no symptom) | refused at startup, readiness and per query |
| Provider swap | risky, undefined | configuration + KB rebuild |
| Cost of a new vendor | unknown | one adapter (~40 lines) |

### The exclusions are affordable — measured

| Excluded | Native dims | Cost of inclusion |
|----------|------------|-------------------|
| Voyage `voyage-3.5` | 2048/1024/512/256 — no 1536 | per-space storage + index |
| `bge-m3` (local) | 1024 fixed | per-space storage + index |

Against that, migrating the whole corpus to any 1536-capable vendor costs **$0.00057** (28,639
tokens) and about a minute of wall clock. The contract excludes two options and makes the rest
nearly free to adopt — a good trade at this corpus size.

### Compatible providers

| Provider / model | 1536 | Note |
|------------------|:----:|------|
| Gemini `gemini-embedding-001` | ✅ | current; Matryoshka at 1536 |
| OpenAI `text-embedding-3-small` | ✅ | **native** 1536 — adapter implemented, not active |
| OpenAI `text-embedding-3-large` | ✅ | via `dimensions=1536` |
| Cohere `embed-v4.0` | ✅ | 1536 supported |

## Implications

### Engineering

* Adding a vendor = one `EmbeddingProvider` adapter + one allow-list entry. Proven: the OpenAI
  adapter is in place and selectable by configuration alone.
* Every adapter **must** assert its output width. The OpenAI adapter sends `dimensions` explicitly
  and raises if the response disagrees, rather than trusting a model default.
* No adapter may be reachable by silent fallback.

### Operations

* A KB version and the runtime must share a `space_id`, or the service refuses to start.
* Same-dimension versions coexist in one index → zero-downtime cutover, rollback by flag.
* Rollback across dimensions is **not** a flag flip; it is a migration.

### Procurement

* Vendor selection is constrained to 1536-capable providers unless an ADR supersedes this one.
* Cost, latency and quota policy differentiate vendors; dimension is a gate, not a preference.

## Changing the contract

A dimension change is a **breaking platform change**, not a configuration tweak. It requires:

1. A new ADR superseding this one, with the retrieval-quality evidence that justifies it.
2. A storage design for multiple live spaces (see `EMBEDDING_SPACE_GOVERNANCE.md` §Evolution).
3. A migration plan in which v3 and the new version **cannot** share an index — so rollback stops
   being instant and needs its own procedure.

## Contract version history

| Version | Date | Space | Rationale |
|---------|------|-------|-----------|
| **v1** | 2026-07-24 | 1536 / cosine / L2 | Ratifies the geometry already in production; enables vendor independence at the cost of one adapter |
