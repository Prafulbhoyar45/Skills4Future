# Embedding Space Contract v2 — Self-Hosted

**Date:** 2026-07-24 · **Status:** Active · **ADR-016** · Supersedes Contract v1 as the serving
contract; v1 remains valid and rollback-capable.

## The contract

```
provider       ollama            (self-hosted; no cloud embedding API)
model          bge-m3
dimension      1024              DETECTED FROM THE MODEL, not configured
metric         cosine            pgvector `vector_cosine_ops`
normalization  L2
schema version 1
space_id       75f69d0ad7c0368c
storage        embeddings.vector_1024
index          ix_embeddings_vector_1024_hnsw (m=16, ef_construction=64)
```

The `space_id` was produced by the **same governed process** as Contract v1 — a SHA-256 over
`provider:model:dimension:metric:normalization:schema`, first 16 hex chars. No new mechanism was
introduced.

| | Contract v1 | Contract v2 |
|---|---|---|
| Provider | gemini (cloud) | **ollama (self-hosted)** |
| Model | gemini-embedding-001 | bge-m3 |
| Dimension | 1536 | **1024** |
| space_id | `e5f577f324510cd7` | `75f69d0ad7c0368c` |
| Storage | `embeddings.vector` | `embeddings.vector_1024` |
| Quota ceiling | **1,000 requests/day** | **none** — bounded by deployed hardware |
| KB version | v3 | **v4 (active)** |

## Dimension detection, not configuration

The requirement was explicit: detect the dimension from the model. The adapter probes once and
caches the observed width:

```
detected dimension: 1024 (from the model, not configuration)
ai.embedding.dimension_detected  provider=ollama model=bge-m3 dimension=1024
```

Every subsequent response is checked against the detected width, so a model swap that silently
changes dimension is **rejected** rather than written into the vector column. The configured value
seeds the adapter only before the first call, because the ORM needs a width at import time.

## Why per-space storage was unavoidable

pgvector fixes a width per column *and* per ANN index. Contract v1 is 1536; Contract v2 is 1024.
Rollback v4 → v3 → v4 is a governance requirement, and a rollback that required re-embedding would
not be a rollback. Both spaces therefore had to be storable at once.

This is exactly the evolution `VECTOR_SPACE_GOVERNANCE.md` documented in advance as Option B
(“second column + its own index”). It was implemented as specified — not improvised.

```sql
ALTER TABLE embeddings ADD COLUMN vector_1024 vector(1024);
CREATE INDEX ix_embeddings_vector_1024_hnsw ON embeddings
  USING hnsw (vector_1024 vector_cosine_ops) WITH (m=16, ef_construction=64);

-- A row belongs to exactly ONE space — enforced, not assumed:
ALTER TABLE embeddings ADD CONSTRAINT ck_embeddings_exactly_one_vector_space
  CHECK ((vector IS NOT NULL)::int + (vector_1024 IS NOT NULL)::int = 1);
```

Retrieval selects the column from the query vector's width via `vector_column_for()`, which raises
for any unsupported width rather than guessing. Ranking, the pre-filter and the operator class are
unchanged — only the column differs.

## Governance preserved, not bypassed

| Mechanism | How it was used |
|-----------|-----------------|
| KB versioning | v4 is a new immutable version; v3 was never mutated |
| Embedding Space IDs | v4 records provider/model/dimension/metric/normalization/space_id |
| Runtime Guard | refuses a query whose runtime space ≠ active KB space — demonstrated live |
| Boot Validation | refuses startup on provider, space, dimension or metric mismatch |
| Rollback | v4 → v3 → v4 executed, 9/9 checks passed |
| Provider Abstraction | `OllamaEmbeddingAdapter` implements the existing `EmbeddingProvider` port |
| Readiness | `_probe_ollama_models` verifies the model is actually pulled |
| Migration Framework | Alembic revision `6290a431c4ac`, reversible with a data-safety guard |

Two governance rules were **extended**, not weakened:

* `SUPPORTED_EMBEDDING_PROVIDERS` gained `ollama`.
* A new `KEYED_EMBEDDING_PROVIDERS` set records which providers authenticate by API key. Self-hosted
  providers have no credential to validate — requiring one would have made a correct configuration
  fail startup.

## Defect found and fixed during migration

An unsupported runtime dimension (e.g. 768) was caught by the generic exception handler and recorded
as **“check skipped”** rather than fatal — so a mis-set dimension would have passed startup and
failed later with an obscure error. Now fatal:

```
REFUSED: No vector storage for 768-dimensional embeddings.
         Supported widths: [1024, 1536]. Adding one requires a column plus its own ANN index.
```

## Adding a third space

1. Add the width to `VECTOR_COLUMNS` with its column name.
2. Migration: add the column + its HNSW index; extend the one-space CHECK constraint.
3. Build a new KB version in that space.

No change to LangGraph, chunking, prompting, the API layer or the frontend.
