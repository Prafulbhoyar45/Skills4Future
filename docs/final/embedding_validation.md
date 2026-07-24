# PHASE D - Embedding Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

> **Scope note:** validates the **active website-derived KB**. PDF chunks do not exist (PHASE B blocked).

## Result: **PASS**

| Check | Value |
|-------|-------|
| Chunks requiring embedding | 140 |
| **Embeddings generated** | **140 / 140 (100%)** |
| Embedding model | **`gemini:gemini-embedding-001`** |
| Dimensions | **1536**, uniform across all vectors |
| Embedding failures | **0** |
| Chunks without an embedding (orphans) | **0** |
| Retries required | 0 during the verified build |
| Throughput measured at build | 140 vectors in ~105 s, about **1.3 vectors/s** (free-tier paced) |

### Provider rate limits observed (infrastructure, not defects)
- **Gemini free tier allows 100 embed requests per minute.** A 118-query diagnostic burst exceeded it
  and returned `429 ResourceExhausted`. Mitigated inside the diagnostic harness by pacing (0.75 s
  interval plus back-off). **No pipeline change was made.** Production ingestion at current volume is
  unaffected.
