# Embedding Space Governance

**Date:** 2026-07-24 · Implemented and verified. Covers TASK 1 (abstraction) and TASK 5 (multi-space
evolution).

## TASK 1 — The abstraction

`app/ai/embeddings/space.py`

```python
EmbeddingSpace(provider, model, dimension, metric, normalization, schema_version)
space_id = sha256("provider:model:dimension:metric:normalization:schema")[:16]
```

Every component that changes geometry is inside the hash, so **equality of `space_id` is a
sufficient compatibility test** — there is no partial or "close enough" case to reason about.

Current production space:

```
gemini:gemini-embedding-001@1536/cosine/l2#1  [e5f577f324510cd7]
```

### What each KB version now records

Migration `bee1511f3dc8`, applied — additive and nullable, so it deployed without touching a vector:

| Column | v3 value |
|--------|----------|
| `embedding_provider` | `gemini` |
| `embedding_model` | `gemini-embedding-001` |
| `embedding_dimension` | `1536` |
| `distance_metric` | `cosine` |
| `normalization` | `l2` |
| `embedding_schema_version` | `1` |
| `embedding_space_id` | `e5f577f324510cd7` |
| `embedding_created_at` | first embedding timestamp |

Backfilled from the vectors each version already held:

```
 version_number | is_active | embedding_provider |   embedding_model    | dims | space_id
              1 | f         | gemini             | gemini-embedding-001 | 1536 | e5f577f324510cd7
              2 | f         |                    |                      |      |
              3 | t         | gemini             | gemini-embedding-001 | 1536 | e5f577f324510cd7
```

Two details worth noting:

* **v2 stayed NULL** — it holds no embeddings, and the backfill refuses to guess. A version whose
  space cannot be determined is treated as unusable, not as compatible.
* **The SQL-computed id matches Python exactly** (`e5f577f324510cd7`). The migration computes the
  hash with `sha256()` in Postgres using the identical payload, so the two implementations cannot
  drift apart unnoticed.

**KB v3 was not modified.** The `embeddings` table md5 is byte-identical before and after:
`0ce486f5f5d6f288e7ff2da4be463898`, 335 rows.

### Three sources of truth

`space_repository.py` reads the space from three independent places, and startup checks all three:

| Source | Question answered |
|--------|-------------------|
| **Recorded** — ADR-015 columns | what the version claims |
| **Derived** — from its embedding rows | what its vectors actually are |
| **Physical** — column type + index opclass | what the storage can hold |

A version predating the columns is still governed (derived), never exempt. A disagreement between
any two is a defect.

## TASK 5 — Multi-space evolution (documented, deliberately NOT implemented)

Target scenario: `v3 @1536 · v4 @1536 · v5 @3072 · v6 @1024`.

### Why it is not implemented now

One column and one index permit exactly one live geometry. Nothing in production needs a second one,
and speculative machinery for multi-space retrieval would add routing, index selection and
per-space capacity management to a frozen, working system for no present benefit.

### Exactly what would have to change

| # | Change | Detail | Effort |
|---|--------|--------|--------|
| 1 | **Storage per space** | `vector(1536)` cannot hold 3072 or 1024. Either a column per space or a table per space (`embeddings_<space_id>`) | Medium — DDL + model |
| 2 | **Index per space** | HNSW is built per column with a fixed opclass; each space needs its own | Low — DDL |
| 3 | **Routing in `VectorStore`** | Select storage by the active version's `space_id` — **this alone breaks the retrieval freeze** | Medium |
| 4 | **Drop the import-time dimension** | `_EMBEDDING_DIM = get_settings()...` binds the ORM column at import; must become per-space | Medium |
| 5 | **Per-space embedder resolution** | Runtime must build the embedder for the *active version's* space, not from global config | Low |
| 6 | **Capacity planning** | Each live space costs its own storage and index memory | Ops |
| 7 | **Migration/rollback rewrite** | Cross-dimension rollback stops being a flag flip | Medium |
| 8 | **Contract v2 + superseding ADR** | Ratify multiple concurrent spaces | Governance |

**Item 3 is the decisive one:** multi-space retrieval requires modifying `VectorStore`, which is
frozen. Multi-space support is therefore a *versioned architectural change*, not an increment — and
that is precisely why it needs its own ADR rather than arriving as a side effect of a provider
choice.

### Recommended sequencing

1. **Now:** single space, Contract v1 (1536/cosine). Vendor independence within it costs one adapter.
2. **If a >1536 model proves materially better** on this corpus: supersede with Contract v2 and a
   one-time re-embed — still a single live space, so items 3–5 are avoided entirely.
3. **Only if two spaces must be live simultaneously** (e.g. a sovereign local fallback beside a
   hosted primary): implement items 1–8 under a new ADR.

Option 2 satisfies almost every realistic future need at a fraction of the cost, because the corpus
is small: a full re-embed is **$0.00057** and about a minute.
