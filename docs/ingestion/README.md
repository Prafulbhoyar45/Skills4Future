# Knowledge Ingestion Framework (Phase 3.1)

A **generic, connector-based** subsystem (`server/app/ingestion/`) that produces **normalized
knowledge** (clean Markdown + metadata + manifests) for the existing Knowledge Platform (Phase
2.4) and Embedding Service (Phase 2.5) to consume in a later phase.

**It does NOT** generate embeddings, index vectors, retrieve, call an LLM, or do inference — it
only *prepares* knowledge. Stdlib-only; the pipeline runs offline on fixture HTML (only the live
crawler does network I/O).

## Pipeline (fixed order; no connector may bypass it)
```
discover → download/crawl → extract → clean → normalize → metadata → validate → deduplicate → store
```
→ outputs raw HTML, normalized Markdown, metadata JSON, and five manifests. **No embeddings.**

## First connector
`WebsiteConnector` for https://skills4future.in/ — domain-scoped, canonical-URL-aware, dedup,
depth-limited, incremental/resumable. Future connectors (PDF/DOCX/PPT/SharePoint/Confluence/
GitHub Wiki/S3/REST/local folders) subclass the same base and run the same pipeline.

## Run
```bash
cd server
python -m app.ingestion.cli crawl          # crawl skills4future.in → store + manifests
python -m app.ingestion.cli dry-run        # crawl without writing
python -m app.ingestion.cli resume         # incremental (skips seen URLs)
python -m app.ingestion.cli validate       # re-validate stored documents
python -m app.ingestion.cli stats          # print statistics.json
python -m app.ingestion.cli manifest       # print all manifests
python -m app.ingestion.cli clean --yes    # remove the local store
```

## Guides
[Architecture](architecture.md) · [Connector](connector-guide.md) · [Pipeline](pipeline-guide.md) ·
[Metadata Spec](metadata-spec.md) · [Manifest Spec](manifest-spec.md) · [Operations](operations-guide.md) ·
[Developer](developer-guide.md)
