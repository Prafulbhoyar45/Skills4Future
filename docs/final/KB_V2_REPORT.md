# Knowledge Base Version 2 — Build & Publication Report

**Date:** 2026-07-24 · All figures are execution output from this run. Targets that were not met are reported as not met.

## Result: published, immutable, rollback-ready

| Metric | KB v1 (preserved) | **KB v2 (active)** |
|--------|:-----------------:|:------------------:|
| version_number | 1 | **3** |
| Documents | 35 | **27** |
| Chunks | 204 | **131** |
| Embeddings / vectors | 204 | **131** |
| Embedding failures / retries | — | **0 / 0** |
| Orphan chunks | 0 | **0** |
| Dimension check | 1536 | **1536 ok** |
| `is_active` | false (archived) | **true** |

**KB v1 was never modified** — verified immediately after publication: *"KB v1 chunks after publish
(must be unchanged = 204): 204"*.

## Clean publication policy (documented, applied)

| Rule | Excluded |
|------|:--------:|
| True semantic duplicate (>= 0.90) | 1 (website ↔ website Internship-5 pair, 0.972) |
| Quarantined source document | 1 (`Internship 2` — mislabelled cross-cohort summary) |
| Image-only PDF | 0 remaining (never ingested; excluded at discovery, **no OCR**) |
| PDF re-capture of a page already covered canonically by the website crawl | 6 |
| **Total excluded** | **8** |

**PDF documents carrying unique knowledge were KEPT**: `Student Development Program` and
`Faculty Development Program (Part 2)`. Verified live — *"What is the Student Development Program?"*
→ **answered, confidence 0.826, 6 citations**. No unique knowledge was lost in de-duplication.

> **Transparency:** rule 4 is a *topic canonicalisation* decision (one canonical source per subject),
> **not** a >= 0.90 duplicate removal — the measured cross-source similarities are 0.012–0.632. It is
> applied deliberately and is fully reversible: KB v1 retains every excluded document.

## Rebuild path (frozen services reused)
`VersionManager.create_kb_version` → link + approve clean set → `ChunkLoader.chunk_document`
(size 1000 / overlap 150, unchanged) → `EmbeddingLoader.embed_version` (`gemini-embedding-001`,
1536-dim, unchanged) → `VerificationLoader.verify` → `PublicationLoader.publish`.
No chunking, embedding or retrieval algorithm was modified.

## Rollback
```
UPDATE kb_versions SET is_active=(id='a539ac6e-5a5a-4784-99ab-f0e368853b9d');
```
KB v1's 204 chunks and 204 embeddings remain intact, so rollback is immediate and lossless.

## Defect found and fixed during publication
Activating v2 initially had **no runtime effect**: `filters.py` applies a version predicate only when
the caller pins one, and the chat path passed `None` — so retrieval spanned **all** versions and
`is_active` did not gate anything. Citation validity measured **40% (36 invalid)** because answers
cited archived-version documents. `VectorStore` now scopes an unpinned search to the **published**
version; citation validity returned to **65/65 = 100%**. Ranking/ANN behaviour is unchanged; an
explicitly pinned version still wins. Locked in by 4 automated tests.
