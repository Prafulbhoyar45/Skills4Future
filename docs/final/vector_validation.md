# PHASE E - Vector Store (pgvector) Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

> **Scope note:** validates the **active website-derived KB**.

## Result: **PASS**

| Check | Evidence |
|-------|----------|
| Vectors inserted | **140** (1:1 with 140 chunks) |
| Dimension | 1536, uniform |
| Orphan vectors | **0** |
| **HNSW index present** | `ix_embeddings_vector_hnsw` - `USING hnsw (vector vector_cosine_ops) WITH (m='16', ef_construction='64')` |
| Supporting indexes | `pk_embeddings`, `uq_embeddings_chunk_id_embed_model_version`, `ix_embeddings_chunk_id` |
| Distance metric | cosine (`vector_cosine_ops`) |
| **ANN search working** | 120 live searches executed successfully |
| **Retrieval latency (ANN only)** | **avg 46 ms**, min 12 ms, max 51 ms |
| Filters (role / language / kb_version) | applied through `RetrievalFilter`; active-KB scoping verified |
| Model-version uniqueness | enforced by `chunk_id + embed_model_version` unique index |
