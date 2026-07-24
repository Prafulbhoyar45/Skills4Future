# Pipeline Guide (Phase 3.1)

`IngestionPipeline.run(dry_run, resume)` drives the fixed stage order for any connector.

1. **discover / resume** — new crawl state or load persisted state (incremental).
2. **crawl** — connector yields RawPage (domain-scoped, ignores auth/PII pages).
3. **URL dedup** — skip already-seen canonical URLs.
4. **extract → normalize → clean** — content blocks → clean Markdown (boilerplate removed).
5. **build document** — assemble `IngestedDocument` + inferred metadata + checksums.
6. **content dedup** — exact checksum + near-duplicate (Jaccard ≥ threshold).
7. **validate** — UTF-8/size/markdown/required metadata; invalid → error, warnings collected.
8. **store** — write bundle + update crawl state (skipped in dry-run).
9. **manifests** — write the five manifests.

Per-page failures are isolated (logged as errors), never aborting the run. **No embeddings.**
Output is immediately consumable by the Knowledge Platform: a later phase reads
`document_manifest.json` + each `content.md`/`metadata.json` and registers via
`DocumentRegistrationService` (Phase 2.4) — no existing module is modified.
