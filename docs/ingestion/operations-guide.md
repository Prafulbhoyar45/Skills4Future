# Ingestion Operations Guide (Phase 3.1)

## Commands
`python -m app.ingestion.cli {crawl|resume|dry-run|validate|stats|manifest|clean}`
Flags: `--root`, `--max-depth`, `--max-pages`, `--output` (crawl); `--yes` (clean).

## Typical run
1. `dry-run` to preview (no writes) and confirm scope/exclusions.
2. `crawl` to produce the store + manifests.
3. `validate` + `stats` to review results.
4. Re-run periodically with `resume` for incremental updates.

## Behavior
- **Domain-scoped**: only skills4future.in; external links ignored.
- **Auth/PII excluded**: `/login`, `/dashboard`, `/profile`, `/certificate`, … never fetched.
- **Robots**: `noindex` pages contribute links but are not ingested.
- **Retries**: bounded exponential backoff on fetch failure; per-page isolation.

## Observability
Structured logs (application channel) with job id; `statistics.json` holds durations, pages
processed/skipped, duplicates, errors, warnings, retries. No secrets; polite User-Agent.

## Hand-off to the Knowledge Platform
Point the next-phase importer at `<output>/<connector>/` — it reads `document_manifest.json`
and each bundle, then registers via `DocumentRegistrationService`. Ingestion never embeds.
