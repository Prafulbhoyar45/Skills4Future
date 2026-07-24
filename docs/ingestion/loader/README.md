# Knowledge Registration, Embedding & Vector Indexing (Phase 3.2)

The **loader** (`server/app/ingestion/loader/`) consumes Phase 3.1 outputs and drives the
**existing** platform services — **no duplicate implementations, no modification** to any existing
module (Phase 3.1 crawler/parser/normalizer are consumed read-only).

## Pipeline (over existing services)

```
document_manifest.json -> register (DocumentRegistrationService) -> approve (ApprovalService)
  -> KB version (VersionManager) -> chunk (existing chunking) -> embed (EmbeddingService)
  -> store vectors (persistence) -> build/verify ANN (IndexManager + pgvector) -> publish (activate)
```

## Run

```bash
cd server
python -m app.ingestion.cli register   # manifest -> Knowledge Repository (DRAFT versions)
python -m app.ingestion.cli approve     # draft -> approved
python -m app.ingestion.cli embed       # chunk approved docs -> embeddings -> finalize index
python -m app.ingestion.cli verify      # integrity: no orphans, dims consistent
python -m app.ingestion.cli publish     # activate immutable KB version, archive previous
```

Requires a live database + embedding provider (the manifest reader + incremental detection run
offline). After `publish`, the AI Runtime retrieves the new knowledge **with no code changes**.

## Guides
[Registration](registration-guide.md) · [Embedding](embedding-guide.md) · [Vector Index](vector-index-guide.md) ·
[Knowledge Version](knowledge-version-guide.md) · [Publishing](publishing-guide.md) ·
[Operations](operations-guide.md) · [Developer](developer-guide.md)
