# Metadata (Source-Side)

> Part of the **Skills4Future Knowledge Source Repository** (`server/knowledge_sources/`). Files here are **original, canonical source documents** — **not** chunked, embedded, or normalized in place. The ingestion pipeline reads this folder as a **read-only** source of truth. **No generated artifacts are ever stored here.**

## Purpose

Human-maintained metadata **describing** the original source documents in `knowledge_sources/`. These files provide **traceability** — which sources exist, their provenance, and which Knowledge Base versions were built from which sources.

**These files are PLACEHOLDERS.** They contain no logic and are not read by any code. They are maintained by hand (or by a future, separately-approved tool) and must never hold generated ingestion artifacts (chunks, embeddings, vectors).

## Types of documents stored

- `source_manifest.yaml` — index of all source documents (placeholder)
- `document_catalog.json` — per-document catalog with provenance (placeholder)
- `versions.json` — KB-version → source-document mapping (placeholder)

## Expected file formats

- `.yaml`
- `.json`

## Naming convention

- **lowercase `snake_case`**, no spaces.
- Pattern: `<topic>[_<qualifier>][_<YYYY-MM-DD>]_v<N>.<ext>`
- The **version suffix `_vN` is mandatory** once a file has been ingested.
- Add an **ISO date** (`YYYY-MM-DD`) for time-bound documents (announcements, events, cohorts).
- One document = one file; keep filenames descriptive and stable.

## Versioning policy

- **Originals are immutable.** Never overwrite a file that has been ingested — add a new `_vN`.
- Increment `_vN` on any content change; **retain superseded versions** for provenance so every Knowledge Base version is reproducible from its exact sources.
- Prefer **PDF** as the canonical archival format; keep an editable source (`.docx`/`.md`) alongside when one exists.

## Examples

```
source_manifest.yaml
document_catalog.json
versions.json
```

---

_Add documents by dropping a new versioned file into this folder. Do not modify the ingestion pipeline, PostgreSQL, pgvector, embeddings, chunking, loaders, parsers, or existing APIs — this repository is a source-of-truth store only._
