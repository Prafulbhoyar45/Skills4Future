# Performance Report — RC1

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

## Measured (live)

| Metric | Value | Assessment |
|--------|:-----:|------------|
| **ANN retrieval latency** | **46 ms** avg (13–50 ms, n=120) | Excellent |
| End-to-end chat (retrieval + LLM) | **0.9 – 2.6 s** typical | Good |
| `/api/v1/health` | **~218 ms** (5 samples: 0.223/0.218/0.216/0.217/0.219 s) | Slow for a liveness probe |
| Embedding throughput | **1.25 vectors/s** (64 vectors in 51.2 s) | Free-tier limited |
| Server memory (RSS) | **165 MB** | Efficient |
| Database size | **14 MB** (35 docs / 204 chunks / 204 vectors) | Small, healthy |
| Chunk statistics | 204 chunks, avg **884 chars** (44–1000), overlap 150 | Consistent |
| Embedding integrity | **204/204**, 1536-dim uniform, 0 failures, 0 retries | Clean |
| Vector index | HNSW cosine, m=16, ef_construction=64, **0 orphans** | Production-grade |

## Ceilings and constraints
- **Gemini free tier: 100 embed requests/minute.** A 118-query burst produced `429 ResourceExhausted`
  and, through the chat path, `ai.retrieval.failed` → abstention. Reproduced and confirmed.
- **Groq `429 Too Many Requests`** caused 7/21 generations to fall back (grok → ollama, absent) and
  abstain. Re-running paced returned **7/7 answered** — a throughput ceiling, not a defect.
- `http.slow_request` events are emitted by the application's own middleware under these conditions.

## Not measured (stated honestly)
- **Recall** — requires an exhaustively relevance-labelled corpus that does not exist; no figure is invented.
- Sustained concurrency / load-test throughput — no load harness present in the repository.
- CPU utilisation under load — not instrumented (no `/metrics` endpoint).

## Score: **8.0 / 10**
Latency and footprint are strong; the deductions are the slow health probe, absent load/CPU
telemetry, and provider-imposed ingestion throughput.
