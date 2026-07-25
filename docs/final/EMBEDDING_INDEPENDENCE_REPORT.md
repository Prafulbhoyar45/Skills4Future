# Embedding Independence Report

**Date:** 2026-07-24 · **Design and plan only** — no production runtime, retrieval, prompt, API or
embedding data was changed. Every measurement below was executed against the live system.

## TASK 1 — Dependency audit

### Where `gemini-embedding-001` is actually assumed

Traced, not guessed. Only **two** places hard-code Gemini; everything else is already
provider-neutral configuration.

| # | Location | Nature | Provider-neutral? |
|---|----------|--------|:-----------------:|
| 1 | `adapters.py:390` `build_embedding_adapter` — only `ProviderType.GEMINI` has a real branch | **hard dependency** | ❌ |
| 2 | `health/providers.py:79` capability probe is Gemini-specific (`list_models`) | **hard dependency** | ❌ |
| 3 | `boot_validation.py` `SUPPORTED_EMBEDDING_PROVIDERS = {"gemini"}` | allow-list | ⚠️ by design |
| 4 | `settings.py:224/233` `embedding_provider` / `embedding_model` | config | ✅ |
| 5 | `settings.py:121` `embedding_dimension = 1536` | config | ✅ |
| 6 | `orchestrator.py:171-173` injects provider + model + dimension | DI | ✅ |
| 7 | `ingestion/loader/orchestrator.py:69-73` same factory for ingestion | DI | ✅ |
| 8 | `embeddings/service.py:103` stamps `embed_model_version` | data | ✅ |
| 9 | `models/knowledge.py:210` `Vector(_EMBEDDING_DIM)` column | **schema** | ⚠️ pinned |
| 10 | `registry.py:127`, `services.py:44`, `verification.py:39`, `admin.py:43` | pass-through | ✅ |

**The abstraction already exists.** `EmbeddingProvider` is a port; `build_embedding_adapter` is the
factory; the model, provider and dimension all come from settings. Adding a provider is **one
adapter class plus one allow-list entry** — no architectural change.

### Dependency graph

```
                      S4F_AI_EMBEDDING_PROVIDER ─┐
                      S4F_AI_EMBEDDING_MODEL ────┤
                      S4F_DB_EMBEDDING_DIMENSION ┤
                                                 ▼
                                    build_embedding_adapter()          ← ❶ only Gemini branch
                                                 │
                    ┌────────────────────────────┴────────────────────────────┐
                    ▼ (runtime / query side)                                  ▼ (ingestion side)
            get_embedding_provider()                            ingestion/loader/orchestrator
                    │                                                         │
            build_orchestrator()                                      EmbeddingService
                    │                                                         │
            EmbeddingService ── model, expected_dimension                stamps embed_model_version
                    │                                                         │
            VectorRetriever                                                   ▼
                    │                                              embeddings.vector  vector(1536)   ← ❷ pinned
            VectorStore ── pgvector <=> ── ix_embeddings_vector_hnsw (single global index)
                    │
            LangGraph retrieval node → grounding gate → prompt → Grok → citations
                                                 ▲
                    boot_validation.validate_vector_space_compatibility()  ← guards ❶ vs ❷
                    health/providers.check_embedding_provider()            ← ❸ Gemini-specific probe
```

Three coupling points: **❶** the factory's single real branch, **❷** the fixed-dimension column and
its index, **❸** the Gemini-shaped capability probe. Nothing in LangGraph, retrieval, chunking,
prompting, the API or the frontend touches the embedding vendor.

### The binding constraint is the embedding *space*, not the vendor

```
embeddings.vector          vector(1536)                      -- fixed dimension
ix_embeddings_vector_hnsw  hnsw (vector vector_cosine_ops)   -- one global index
_EMBEDDING_DIM = get_settings().database.embedding_dimension -- bound at import time
```

A provider swap is cheap. A **dimension** change is not: it requires a column type change, an index
rebuild, and it makes old and new vectors unable to share a table — which is exactly what the
zero-downtime plan depends on.

### Already proven: multiple KB versions coexist in one index

```
 version_number | is_active |     embed_model_version     | dims | count
----------------+-----------+-----------------------------+------+-------
              1 | f         | gemini:gemini-embedding-001 | 1536 |   204
              3 | t         | gemini:gemini-embedding-001 | 1536 |   131
```

335 vectors, two KB versions, one table, one HNSW index. `uq_embeddings_chunk_id_embed_model_version`
already permits a chunk to hold vectors from **several models at once**. The migration pattern this
report recommends is therefore not new machinery — it is the pattern the database already runs.

## What blocks independence today

| Blocker | Severity | Fix |
|---------|:--------:|-----|
| `build_embedding_adapter` has one real branch | High | Add adapters (~40 lines each) — no design change |
| Capability probe is Gemini-shaped | Medium | Move the probe onto the adapter interface |
| `vector(1536)` + single HNSW index pins the space | **Structural** | Either restrict to 1536-capable providers, or add per-space storage |
| Free-tier quota is the only availability control | High | Paid tier, or a second provider in a second KB version |

## Answering the mission question directly

> *Can the platform become permanently independent of a single embedding vendor without changing
> its architecture?*

**Partially — and the boundary is precise.**

* **Within 1536-dimension providers: yes, completely.** Gemini, OpenAI `text-embedding-3-small`
  (native 1536), OpenAI `text-embedding-3-large` (`dimensions=1536`) and Cohere `embed-v4.0` (1536)
  can all be swapped by adding an adapter and building a new KB version. No architecture, retrieval,
  LangGraph, prompt, API or frontend change. Old and new vectors coexist; rollback is a flag flip.

* **Outside 1536: no, not without a data-layer change.** `bge-m3` (1024, fixed) and Voyage
  (2048/1024/512/256 — **no 1536**) cannot enter the existing column. Supporting them needs
  per-space storage (a second vector column, or a table per embedding space) plus its own index.
  That is a schema change, not an architecture redesign — but it is real work and must be a
  deliberate decision, not a side effect of picking a provider.

**Recommendation:** treat **1536 as the platform's embedding-space contract** for the next
migration, so vendor independence costs one adapter. Revisit only if a provider outside that set is
worth a storage redesign. See `EMBEDDING_PROVIDER_COMPARISON.md` and `VECTOR_SPACE_GOVERNANCE.md`.
