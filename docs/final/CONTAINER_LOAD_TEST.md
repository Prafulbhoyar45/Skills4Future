# Container Load Test (Gate 5)

**Date:** 2026-07-25 · Executed **inside** the Docker deployment (`skills4future-server-1`), real
bge-m3 embeddings via the containerised Ollama, unique query text per request so the content-addressed
cache cannot mask the provider.

## Results

| Concurrency | P50 (ms) | P95 (ms) | P99 (ms) | Throughput (rps) | Embed P50 (ms) | Retrieval P50 (ms) | Errors | RSS (MB) |
|------------:|---------:|---------:|---------:|-----------------:|---------------:|-------------------:|-------:|---------:|
| 1 | 154.4 | 160.6 | 163.7 | 6.46 | 148.5 | 5.6 | **0%** | 110.0 |
| 10 | 398.7 | 533.2 | 567.1 | 22.02 | 383.0 | 14.5 | **0%** | 116.6 |
| 25 | 1007.8 | 1477.8 | 1487.5 | 17.36 | 995.7 | 14.1 | **0%** | 127.7 |
| 50 | 1296.6 | 1722.5 | 1727.1 | 17.00 | 1283.0 | 13.6 | **0%** | 132.3 |
| 100 | 1137.7 | 1569.5 | 1608.3 | 18.27 | 1125.3 | 13.0 | **0%** | 133.2 |

## Latency breakdown

* **Embedding dominates** (P50 148 ms → 1125 ms) and is the throughput ceiling — it is the
  self-hosted, GPU-bound bge-m3 call.
* **Retrieval is flat and fast** (~13–15 ms P50 at every level) — pgvector ANN scales cleanly.
* **Database latency** is a component of retrieval (single-digit ms of the ~13 ms).
* **Generation latency: EXCLUDED and the reason recorded** — the generation vendor enforces
  ~8,000 tokens/minute; a 100-concurrent generation sweep at ~1,600 tokens/request would exhaust it
  in seconds, measuring the vendor's rate limiter and risking the outage this platform already
  suffered twice. Embedding (the self-hosted tier) carries no such limit.

## Interpretation

* **0% errors at every level** — no pool exhaustion, no timeouts, no dropped requests.
* Throughput saturates ~18–22 rps on a single Ollama container; beyond that, latency grows and
  throughput holds — healthy queueing, not shedding.
* **Memory is stable**: 110 → 133 MB across a 100× concurrency increase (server process RSS).
* **CPU/RAM caveat:** figures are the server process's own CPU-time and RSS. Ollama runs in a
  separate container; its GPU/CPU is not captured here and is the real scaling lever (add replicas).

## Scaling lever

The ceiling is the single Ollama container's embedding throughput — **deployed infrastructure**, not
a vendor quota. Horizontal scaling = more Ollama replicas behind the compose network.

## Status: PASS — containerised concurrency 1→100, 0% errors, self-hosted embedding scales with hardware.
