# Knowledge Bootstrap Guide (D-2)

**Date:** 2026-07-24 · How a brand-new deployment obtains a knowledge base.

## The constraint

A clean clone contains **no** knowledge base, and by policy must not:

* no committed vectors
* no committed PostgreSQL dumps
* no committed `.knowledge-store`

Document content is addressed as `local://<sha256>` into `server/.knowledge-store`, which is
git-ignored (**0 tracked files** — verified). What *is* committed is
`server/knowledge_sources`: **10 PDFs + 64 metadata/doc files**.

## The mechanism — a controlled ingest workflow

```bash
docker compose --profile bootstrap run --rm kb-bootstrap
```

Runs `server/scripts/bootstrap_kb.sh`, which drives the platform's **existing** pipeline over
committed source knowledge only:

```
crawl --source pdf --input knowledge_sources
  → register → approve → embed → index → publish
```

No new ingestion path was created; nothing bypasses the pipeline.

## Governance preserved

| Guarantee | How |
|-----------|-----|
| **ADR-015** | The published version records provider, model, dimension, metric, normalization and `embedding_space_id` |
| **ADR-016** | Vectors are written to the per-space column for the detected dimension (bge-m3 → `vector_1024`) |
| Immutable versioning | `publish` creates a new version; existing versions are never mutated |
| Workload governance | Runs on the `benchmark` credential profile, so a bulk embed cannot spend serving quota |
| Self-hosted | Embeddings come from the `ollama` service — no cloud embedding API |

## Safety properties

* **Idempotent** — exits 0 without changes if an active KB version already exists. It will not
  rebuild over a live knowledge base.
* **Verified** — asserts an active version exists and `vectors == chunks`, exiting non-zero
  otherwise.
* **Gated** — `depends_on: migrate (completed successfully)` and `ollama (healthy)`, so it cannot
  run against an empty schema or an Ollama without the model.

## Expected output

```
── Skills4Future knowledge bootstrap ──
embedding provider : ollama/bge-m3
── 1/6 crawl (PDF connector, offline: no network required)
...
── verification ──
  active version : v1
  embedding space: ollama:bge-m3@1024 [75f69d0ad7c0368c]
  chunks         : N
  vectors        : N
  BOOTSTRAP OK
```

## ⚠️ Status and residual risk — stated plainly

**This bootstrap has NOT been executed end-to-end. It is implemented and its wiring is verified by
`docker compose config`, but producing a KB from the PDFs alone is NOT VERIFIED.**

Two unproven assumptions:

1. The PDF path completes offline for all 10 documents.
2. The resulting corpus is fit for purpose. **The knowledge base validated throughout this
   programme (131 chunks) came from a website crawl, not from these PDFs.** A bootstrapped KB will
   therefore differ in content from the one that was benchmarked.

That second point is a knowledge-coverage decision for the Board, not a packaging problem. If the
website corpus is required, the alternative is `crawl --source website`, which needs network access
to the live source site.
