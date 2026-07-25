# Readiness Validation

**Date:** 2026-07-24 · Does `/health/ready` now answer the question operators think it answers?

## The original failure

Readiness aggregated **configuration** and **database**. Both were genuinely healthy throughout the
outage, so the endpoint returned `status=UP, is_ready=True` while the assistant abstained on 100% of
questions. The endpoint was not lying about what it measured — it was measuring a narrower question
than its name implied, and nothing represented the component that was actually down.

## Design constraint: a probe must not cause the outage it detects

The failed budget was **1000 embedding requests/day**. A readiness probe that called
`embed_content` on every poll would consume that budget faster than user traffic. So readiness is
built from two sources with an explicit precedence:

1. **Recorded outcomes of real traffic** (free, authoritative). A provider whose last real call was
   quota-rejected is DOWN.
2. **Quota-free capability probes** (only when no traffic has been observed), cached 60 s:
   * Gemini `list_models` — **proven quota-free**: it returned 56 models while every
     `embed_content` call was rejected.
   * Groq `GET /models` — returns no `x-ratelimit-*` headers, i.e. unmetered.

**Recorded traffic always outranks a probe.** This is the crux: during the outage the capability
probe *succeeded* — credential valid, model present — while the provider was unusable. Treating a
successful probe as UP would rebuild the original lie.

For that reason a successful probe with no traffic evidence yields **DEGRADED**, never UP:

> `capability ok; quota unverified (no calls observed)`

Boot verification issues one real call of each kind, so a running service normally has ground truth
from its first request.

## Components

| Component | Proves | Cost |
|-----------|--------|------|
| `configuration` | settings load and validate | free |
| `database` | connectivity + pgvector present | 1 query |
| `embedding_provider` | can queries be embedded **right now** | free (recorded) |
| `generation_provider` | can answers be generated **right now** | free (recorded) |
| `knowledge_base` | an active version exists with chunks **and** embeddings | 1 query |
| `vector_search` | a real ANN ordering executes | 1 query, no API call |

Aggregation: any DOWN ⇒ overall DOWN ⇒ **NOT READY**. A service that cannot embed a query therefore
can never report READY.

## Live evidence

**During the outage (embedding quota exhausted):**
```
OVERALL down   is_ready=False
  configuration        up
  database             up
  embedding_provider   down       quota exhausted (429 You exceeded your current quota ...)
  generation_provider  up
  knowledge_base       up         version 500793a5: 131 chunks, 131 embeddings
  vector_search        up         ANN search returned 5
```
The same system state previously reported `UP / is_ready=True`.

**Before boot verification (no traffic observed):**
```
OVERALL degraded  is_ready=False
  embedding_provider   degraded   capability ok; quota unverified (no calls observed)
  generation_provider  degraded   capability ok; quota unverified (no calls observed)
```
Deliberately not READY: nothing has yet proven the providers usable.

## Anti-regression: the "readiness lying" check

`scripts/preflight_check.py` asserts the invariant directly — READY must never coexist with a DOWN
component:

```
readiness_truthful   PASS   overall=down; down=['embedding_provider']
```

Backed by `test_readiness_is_not_ready_when_embeddings_are_down` and
`test_capability_probe_alone_never_reports_up`.

## Probe cost per readiness poll

| Situation | Network calls | Provider quota |
|-----------|--------------|----------------|
| Traffic observed (normal) | 0 provider calls | **none** |
| No traffic, cache warm | 0 | **none** |
| No traffic, cache cold (≤1×/60 s) | 2 unmetered calls | **none** |

No readiness path ever consumes embedding or generation quota.

## API compatibility

No new endpoints and no schema change: `HealthResponse` already carried
`components[].{name,status,detail}`. Existing consumers see additional components and richer
`detail` strings. `/health/ready` still returns 503 when DOWN.
