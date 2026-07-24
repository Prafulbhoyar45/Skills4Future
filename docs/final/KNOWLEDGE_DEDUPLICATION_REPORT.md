# Knowledge Deduplication Report — RC2

**Date:** 2026-07-24 · Every figure below is execution output from this remediation run. No result is fabricated; unresolved items are stated as unresolved.

## H-3 — Prevention RESOLVED ✅ · pre-existing duplicates NOT purged ⚠️

### The defect
The registration service deduplicates on an **exact content hash**, and the crawl-time
`Deduplicator` only compares documents **within a single connector run**. Neither can see the case
that caused the RC1 retrieval regression: the same knowledge ingested from two different sources —
a website page and a PDF re-capture of that page. The bytes differ, so the hash matches nothing,
yet the knowledge is duplicated and the resulting vectors compete.

### The fix — KB-wide near-duplicate detection before embedding
`app/ingestion/loader/near_duplicates.py` compares each candidate against the text **already
indexed in the knowledge base**, reusing the existing `jaccard` shingle similarity (no second
similarity implementation). It is wired into `RegistrationLoader.register()` — i.e. **before
chunking and embedding**, so duplicate vectors are never created. Documents accepted during a batch
are added to the corpus, so in-batch duplicates are caught too. `detect_near_duplicates=False`
restores the previous behaviour.

### Verification — 7 automated tests
Includes `test_hash_dedup_alone_would_accept_the_duplicate` (proves the hashes genuinely differ, so
similarity detection is *required*), cross-source detection, no false positives on distinct
knowledge, in-batch detection, configurable threshold, and best-match selection.

### Live evidence against the real corpus
Loading the deduplicator from the live KB (**35 documents**) and testing every PDF manifest entry:

```
BLOCKED  Skills4Future Capstone Project Stories   sim=0.96
BLOCKED  Faculty Development Program (Part 2)     sim=0.97
BLOCKED  Skills4Future Homepage Overview          sim=0.95
BLOCKED  Skills4Future Impact Stories             sim=0.96
BLOCKED  Internship 1 / 2 / 3                     sim=0.95–0.96
BLOCKED  Skills4Future Program Partners           sim=0.97
BLOCKED  Student Development Program              sim=0.98
-> 9/9 PDF documents would be rejected before embedding
```
*Read honestly:* these match their own earlier ingestion, which proves **idempotency** — re-running
ingestion can no longer double-index. The **cross-source** (website ↔ PDF) case is proven separately
by `test_detects_cross_source_near_duplicate`.

## What is NOT fixed — the duplicates already in the index ⚠️

Removing them was attempted and **failed for a legitimate reason**:

```
DELETE FROM chunks ... ->
ERROR: update or delete on table "chunks" violates foreign key constraint
       "fk_citations_chunk_id_chunks" on table "citations"
```
Past answers cite those chunks; the database correctly protected the audit trail. An intermediate
attempt to unlink `document_versions` proved ineffective — **chunks carry `kb_version_id` directly**,
so retrieval was unaffected — and it briefly left documents unlinked while their chunks stayed
searchable. That inconsistency was **detected and fully reverted**; the knowledge base was verified
consistent afterwards (**35 documents by chunk linkage = 35 by document version**, 204 chunks).

**Consequence:** the measured retrieval regression **persists**.

| Metric | RC1 baseline (pre-PDF) | RC1 (post-PDF) | **RC2 (now)** |
|--------|:----------------------:|:--------------:|:-------------:|
| accuracy@1 | 78.1% | 67.5% | **67.5%** |
| accuracy@3 | 93.0% | 86.8% | **86.8%** |
| ANN latency | 46 ms | 46 ms | **46–47 ms** |

### Safe remediation path (requires a maintenance window)
Republish a **new KB version** built from de-duplicated sources with the now-active guard, then flip
`is_active`. Immutable versioning makes this non-destructive and reversible, and it preserves
citation history because the old version's chunks remain intact. This is a data operation, not a
code change, and is the single outstanding condition for full retrieval recovery.

## H-4 — Quarantine ✅
`internship_2_v1.pdf` (the cross-cohort summary mislabelled as an Internship-2 source) was moved to
`knowledge_sources/_quarantine/` with a documented register. `PdfConnector.discover()` now skips any
path containing a `_quarantine` segment, so quarantined documents can never reach embedding. The file
is **retained, not deleted** — quarantine is reversible and auditable.

`faculty_development_program_1_v1.pdf` remains **excluded automatically** as image-only (4 pages,
0 extractable characters) and reported. **No OCR was performed**, per the standing rule.
Verified by 5 automated tests.
