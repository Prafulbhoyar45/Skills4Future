# Manifest Specification (Phase 3.1)

Written to `<output>/<connector>/manifests/`.

| File | Contents |
|------|----------|
| `crawl_manifest.json` | job id, root URL, domain, urls discovered/visited, pages fetched/skipped |
| `document_manifest.json` | list of documents (id, canonical_url, title, page_type, category, language, checksum, word_count, path) — the **hand-off surface** for registration |
| `statistics.json` | job timing + full metrics (fetched/skipped/extracted/normalized/validated/duplicates/saved/errors/warnings, by page_type, by category) |
| `errors.json` | per-URL errors (stage + message) |
| `warnings.json` | per-URL warnings (duplicates, long-doc-no-headings, …) |

Crawl state (`crawl_state.json`) is persisted alongside for incremental/resumable runs.
All manifests are deterministic JSON — auditable and re-consumable.
