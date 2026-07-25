# Final Performance Report — v1.0.0

**Date:** 2026-07-25.

## Frontend
- Production build: **✓ compiled**, 13 routes, **shared First-Load JS ≈ 103 kB** (lean; no chart library — dependency-free SVG/CSS charts).
- Lazy: Next.js route-level code splitting; LangGraph is not imported into the client.
- Streaming chat via SSE; `prefers-reduced-motion` honoured.

## Backend
- **Retrieval**: pgvector similarity search + rerank (top-k), self-hosted bge-m3 embeddings (no per-request embedding-provider network egress).
- **Generation**: provider failover chain with **per-target circuit breakers** — a tripped target is short-circuited, so a sustained outage does not pay the full retry+timeout on every request.
- **Caching**: process-singleton provider router / embedder / document workspace / LMS service (lru_cache); Redis available in compose for future rate-limit/session use.
- **Embedding batching**: one `embed_texts` call per document ingest.

## Measured behaviour (executed this programme)
- Grounded KB answer: `answered / knowledge_base`, ~5–6 citations, confidence ~0.85–0.93 (bge-m3).
- Cold start: server readiness in ~2–6 s after container start (health probe).
- Streaming: token/answer streamed over SSE.

## Not load-benchmarked here (honest)
A concurrent-user / concurrent-chat / multi-PDF load test was **not executed** — no load-test harness or dedicated load environment is provisioned, and the shared free-tier generation quota would confound results. The architecture supports it (stateless request handlers, async I/O, circuit-breaker degradation, connection-pooled DB). **Recommendation:** run k6/Locust against a staging deploy with a paid generation tier before high-traffic launch. This is documented rather than fabricated.
