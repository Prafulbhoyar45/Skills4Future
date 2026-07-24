# Ingestion Architecture (Phase 3.1)

```
connectors/            source-specific (website first; pdf/docx/ppt placeholders)
  base.py              Connector ABC (11-stage contract)
  website/             discovery · crawler · extractor · parser · connector
cleaner/               boilerplate line hygiene
normalizer/            content blocks → clean Markdown (unicode/tables/lists/links)
metadata/              category/language/keywords/reading-time/word-count inference
deduplicator/          URL · checksum · content · near-duplicate (Jaccard)
validator/             UTF-8 · size · markdown · required metadata · malformed
manifest/              crawl/document/statistics/errors/warnings builders
pipeline/              orchestrator (drives every stage; nothing bypasses it)
storage/               filesystem bundles (raw.html / content.md / metadata.json) + state
jobs/ metrics/ logging/ versioning/ scheduler/   observability + provenance + scheduling
config/                generic + per-connector settings
cli/                   crawl/resume/validate/stats/manifest/clean/dry-run
models.py              IngestedDocument, PageType, Category, ContentBlock, CrawlState
```

## Principles
- **Generic**: source-specific logic is only in `connectors/<source>/`; everything else is shared.
- **No bypass**: the Pipeline owns the stage order; connectors implement the stage contract.
- **No AI**: embeddings/indexing/retrieval/LLM are the existing platform's job (Phase 2.5).
- **Re-indexable output**: stored bundles + `document_manifest.json` let a later phase register
  documents with the Knowledge Platform without re-crawling.
- **Stdlib-only** (offline-testable); richer parsers/HTTP clients can be swapped behind interfaces.
