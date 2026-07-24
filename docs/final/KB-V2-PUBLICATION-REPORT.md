# Knowledge Base v2 — Publication Report

**Date:** 2026-07-22 · Pipeline: existing connector → register → approve → chunk → embed (Gemini) → verify → publish. No architecture change; reused every stage.

## Why v2 (coverage improved → publish)
Per the rule "publish v2 only if coverage improves": it does.
- **+ Added** `/beneficiary-coverage` — official outreach data (students trained, colleges onboarded, FDP), not in v1 and not statically available anywhere else on the site.
- **– Removed** the stray "DMIT" document (0 chunks; registration noise).
- Extraction verified good on the affected/thin pages (tables, FAQs, headings all captured) — **no extractor code change was necessary**.

## v2 vs v1
| Metric | v1 | **v2** |
|--------|----|--------|
| Documents | 17 (incl. 1 empty stray) | **17 (all with content)** |
| Chunks | 192 | **193** |
| Embeddings / vectors | 192 | **193** |
| Embedding model | gemini-embedding-001 @ 1536 (unchanged) | same |
| Orphan chunks / vectors | 0 / 0 | **0 / 0** |
| New coverage | — | **Beneficiary/impact outreach numbers** |
| Active version | archived | **active** |

## Verification (executed)
- `verify`: `ok=true`, chunks 193, embeddings 193, **orphans 0**, `dimension_ok`, `issues []`.
- `publish`: `published=true`; new version `is_active`.
- DB confirms: active KB = 17 docs / 193 chunks; **"Beneficiary Coverage" document present**.
- Live retrieval: "How many students trained / colleges onboarded?" → **beneficiary chunk at rank 1 (0.864)** (answers correctly when the LLM is within quota — see Performance report).

## Embeddings (unchanged, as required)
Gemini `gemini-embedding-001` @ 1536-dim reused for all chunks — vectors regenerated only through the
existing embedding service; **no new embedding model, no pgvector rebuild of the schema.** Embed run:
193 vectors, 0 failures, ~1.34 vec/s (~2m26s).

## Note on the orphan page (honesty)
`/beneficiary-coverage` is publicly reachable (HTTP 200, no auth) but its only navigation link is
**commented out** in the site's HTML, so the connector's (correct) HTML parser never followed it. It
was included by seeding the crawl at that URL. This is official, public content; the inclusion is
disclosed rather than silent.
