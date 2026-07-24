# Ingestion Developer Guide (Phase 3.1)

## Layout
Source-specific code lives only in `connectors/<source>/`; shared stages are packages
(cleaner/normalizer/metadata/deduplicator/validator/manifest/storage/pipeline). `models.py`
holds leaf types (imported everywhere; never imports back → no cycles — enforced by `arch_check`).

## Extend
- **New connector**: subclass `Connector`, implement `discover/crawl/download/extract`; inherit
  the rest. Register nothing — the Pipeline drives it.
- **Richer HTML/PDF parsing**: swap the parser behind `extract` (stdlib default keeps it offline).

## Test offline
`tests/ingestion/` uses an in-memory fake site + injected `fetch` (no network). Covers discovery,
extraction (boilerplate stripped), normalization, metadata, dedup, validation, dry-run, resume.
Run in CI: `pytest tests/ingestion`.

## Invariants (checked by `scripts/arch_check.py`)
- No circular imports (leaf-module imports for `discovery`).
- No AI/embeddings/retrieval in ingestion (separate subsystem).
- Every `app.*` import resolves.

## Guardrails
Stdlib-only; deterministic; per-page failure isolation; the pipeline is the single driver.
