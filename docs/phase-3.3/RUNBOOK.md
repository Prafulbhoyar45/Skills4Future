# Phase 3.3 Runbook — Publish KB v1.0 & Validate Retrieval

Reproducible procedure to finalize the vector half of the lifecycle in an environment that has the
DB stack installed, a reachable **PostgreSQL + pgvector**, and configured **embedding + LLM
providers**. No code changes are required — every command drives existing services.

## 0. Prerequisites

```bash
pip install -e server[all]              # installs sqlalchemy, psycopg, pgvector, alembic, …
export S4F_DB_URL="postgresql+psycopg://user:pass@host:5432/skills4future"
export S4F_AI_EMBEDDING_PROVIDER="gemini"          # or openai/claude/ollama
export S4F_AI_EMBEDDING_MODEL="text-embedding-004"
export S4F_DB_EMBEDDING_DIMENSION="1536"           # MUST match the model (ARB OI-8)
export S4F_AI_LLM_PROVIDER="gemini"; export GEMINI_API_KEY="…"
cd server && alembic upgrade head                  # schema incl. pgvector HNSW
```

Reuse the store already produced by Phase 3.3 (16 real documents):
`OUT=../.ingestion-store` (connector `website:skills4future.in`).
To re-crawl fresh: `python -m app.ingestion.cli crawl --root https://skills4future.in/ --output "$OUT"`.

## 1–6. Loader pipeline (Steps 3 & 4)

```bash
cd server
python -m app.ingestion.cli register --output "$OUT"    # → DocumentRegistrationService (16 docs, dedup)
python -m app.ingestion.cli approve  --output "$OUT"     # → ApprovalService (draft→approved)
python -m app.ingestion.cli embed    --output "$OUT"     # → chunk + EmbeddingService → vectors
python -m app.ingestion.cli index    --output "$OUT"     # → IndexManager ANALYZE + verify
python -m app.ingestion.cli verify   --output "$OUT"     # → integrity: orphans/dims/counts
python -m app.ingestion.cli publish  --output "$OUT"     # → activate KB v1.0, archive prior (immutable)
```

Idempotent/resumable: re-running any stage resumes from the checkpoint
(`$OUT/_loader/website_skills4future.in.json`). Registration dedups; chunking skips chunked docs;
embedding skips embedded chunks; publish is gated.

## Step 4 — Publication verification (expected)

`verify` + `publish` must confirm: `documents=16`, `chunks≈190` (chunk_size=1000/overlap=150),
`embeddings==chunks`, `vectors==embeddings`, **orphan_chunks=0**, **orphan_vectors=0**,
`dimension==1536`, published version `is_active=true`, all prior versions `is_active=false`.
Record actuals into [PRODUCTION-PUBLICATION-REPORT.md §3](PRODUCTION-PUBLICATION-REPORT.md).

## Step 5 — Retrieval evaluation

Author `evaluation/datasets/golden/golden-s4f-v1/cases.jsonl` binding expected citations to real
KB v1.0 `document_id`s (see [RETRIEVAL-EVALUATION-REPORT.md §3](RETRIEVAL-EVALUATION-REPORT.md)), then:

```bash
python -m evaluation.harness.runner --dataset golden-s4f-v1 --kb-version 1.0 \
    --out evaluation/reports/kb-v1.0-retrieval.json
python -m evaluation.harness.release_gate evaluation/reports/kb-v1.0-retrieval.json   # nonzero on fail
```

## Step 7/8 — Stress & observability (DB-backed)

```bash
python -m app.ingestion.cli embed --output "$OUT"        # re-run: expect 0 new (idempotent)
python -m app.ingestion.cli publish --output "$OUT"       # repeat publish: same version, no dup
# capture: registration duration, embedding throughput, vectors/sec, pipeline duration, retries
```

## Rollback

Re-activating a prior version is a flag flip (immutable versions): publish the previous
`kb_version_id`; the loader sets it `is_active=true` and archives v1.0. No data mutation.

## Success

`register|approve|embed|publish` yields a published, `is_active` KB v1.0; the **unchanged** AI Runtime
retriever serves it (grounded-or-abstain, cited) — confirming the phase's success criterion with zero
AI code changes.
