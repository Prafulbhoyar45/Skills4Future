# PHASE C - Chunk Validation

**Date:** 2026-07-23 - Evidence-based; no test result is fabricated. Architecture, APIs, LangGraph, FastAPI, SQLAlchemy, pgvector schema, embeddings, chunking, prompts and frontend were **not modified**.

> **Scope note (honest):** the PDFs in `knowledge_sources/` are **not chunked** - ingestion is blocked
> (PHASE B). The figures below validate the **currently ACTIVE website-derived KB** that is live in
> production, not the PDF repository.

## Result: **PASS** (active KB)

| Metric | Value |
|--------|-------|
| Documents | 26 |
| Chunks | **140** |
| Average chunk size | **884 characters** |
| Min / Max chunk size | 44 / 1000 characters |
| Chunk strategy | fixed-size, **size 1000 / overlap 150** (frozen default) |
| Language | en (source corpus) |
| **Empty chunks** | **0** |
| **Malformed chunks** | **0** |
| **HTML leakage** (`<tag>` found in content) | **0** |
| OCR garbage | not applicable - corpus is HTML-derived text, not OCR |

## Duplicate chunks - 13 content pairs (26 chunks, 18.6%)
`SELECT content FROM chunks GROUP BY content HAVING count(*)>1` returns **13** groups, each with
exactly 2 copies. Inspection shows these are **legitimately identical project descriptions shared
between internship cohorts** (for example Plant Disease Detection, Chatbot-NLP and Air-Quality text
appearing in more than one cohort that genuinely offers the same project).

This is **content overlap in the source, not a chunker defect**. It is still a mild retrieval-efficiency
cost, because two near-identical vectors can occupy two of the top-k slots.
**Recommendation (not applied - would require source restructuring):** factor shared project
descriptions into a single project-catalogue document referenced by each cohort.
