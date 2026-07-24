# Loader Operations Guide (Phase 3.2 §11-12)

## Commands
`python -m app.ingestion.cli {register|approve|embed|index|publish|verify}` (plus Phase 3.1 crawl/…).

## Sequence
`register -> approve -> embed -> verify -> publish`. Each stage persists a checkpoint
(`<store>/_loader/<connector>.json`) with the working `kb_version_id`, so later commands resume.

## Observability
Job ids + structured logs (application channel); metrics: documents registered/duplicate/rejected/
approved, chunks created, embeddings/vectors stored, skipped, failures, retries, chunks/sec, vectors/sec.

## Idempotency / resume
Registration dedups (content-addressed); chunking skips already-chunked docs; embedding skips
already-embedded chunks; publish is gated + repeatable. Re-running any stage safely resumes.

## Prerequisites
Live PostgreSQL + pgvector + a configured embedding provider (`S4F_AI_EMBEDDING_PROVIDER/MODEL`,
`S4F_DB_EMBEDDING_DIMENSION`). The manifest reader + incremental detection run offline.
