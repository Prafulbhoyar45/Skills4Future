# Dependency Health Report

**Date:** 2026-07-24 · Independent health states, and how each is derived.

## Six independent states

Previously two states (configuration, database) stood in for the whole system. Now each dependency
reports separately, so an operator can tell *which* capability is lost.

```
application ──┬── configuration        settings load + validate
              └── database             connectivity + pgvector

knowledge  ───┬── knowledge_base       active version, chunk & embedding counts
              └── vector_search        a real ANN ordering executes

providers  ───┬── embedding_provider   can a query be embedded now
              └── generation_provider  can an answer be generated now

overall readiness = DOWN if any DOWN · DEGRADED if any DEGRADED · else UP
```

## Derivation rules

### Provider components

Precedence, highest first:

| Condition | State | Rationale |
|-----------|:-----:|-----------|
| Last call quota-rejected, no success since | **DOWN** | Observed reality; a probe cannot see quota |
| ≥3 consecutive failures | **DOWN** | Sustained unavailability |
| ≥1 consecutive failure (below threshold) | **DEGRADED** | Failing but not yet conclusive |
| Provider reports ≤10% of a budget remaining | **DEGRADED** | Provider's own figure, never inferred |
| Calls observed, none failing | **UP** | Proven working |
| No calls; capability probe ok | **DEGRADED** | Credential proven, quota unproven |
| No calls; capability probe fails | **DOWN** | Credential/model/endpoint broken |

### `knowledge_base`

| Condition | State |
|-----------|:-----:|
| No active KB version | DOWN |
| Active version with 0 chunks | DOWN |
| embeddings < chunks | DEGRADED |
| chunks > 0 and embeddings ≥ chunks | UP |

Current: `version 500793a5: 131 chunks, 131 embeddings` → UP.

### `vector_search`

pgvector must be installed **and** a real similarity ordering must execute — against a stored
vector, so it costs no provider quota while still exercising the operator and index.
Current: `ANN search returned 5` → UP.

## Failure taxonomy

Every provider failure is classified, so logs and alerts state the cause rather than the symptom:

| Kind | Trigger | Self-heals? | Action |
|------|---------|:-----------:|--------|
| `quota_exhausted` | 429 / ResourceExhausted | ✅ at window reset | Wait, or raise quota |
| `unauthorized` | 401/403 | ❌ | Rotate credential |
| `not_configured` | no credential | ❌ | Set the env var |
| `not_installed` | optional SDK missing | ❌ | Install extra, or fix chain |
| `unavailable` | 5xx / timeout | usually | Watch; escalate if sustained |
| `other` | unclassified | ? | Read `last_failure_detail` |

Classification is tested against error strings taken verbatim from the incident.

## Signals emitted

**Metrics**
```
ai_provider_calls_total{role,provider,outcome}
ai_provider_failures_total{role,provider,kind}
ai_provider_quota_exhausted_total{role,provider}
ai_provider_remaining_tokens{role,provider}     (provider-reported only)
ai_provider_remaining_requests{role,provider}   (provider-reported only)
ai_provider_limit_tokens / ai_provider_limit_requests
```

**Logs**

| Event | Level | Meaning |
|-------|-------|---------|
| `ai.provider.failed` | WARNING (ERROR if quota) | One call failed; carries `kind` |
| `ai.provider.down` | ERROR | Consecutive-failure threshold reached |
| `ai.provider.quota_low` | WARNING | Provider reports ≤10% of a budget left |
| `ai.provider.recovered` | INFO | First success after failures |
| `ai.query.completed` | INFO / WARNING | Per-query diagnostic record |
| `boot.validation.*` | INFO / WARNING / ERROR | Startup check outcomes |

## Per-query diagnostics

One structured record per query, populated by timing proxies installed at the DI boundary — no
node, retriever or prompt was modified.

Real record from the outage:
```json
{"embedding_provider":"gemini","generation_provider":"grok","retrieved_chunks":null,
 "retrieval_ms":2947.4,"generation_ms":null,"total_ms":2947.91,
 "provider_failures":[{"role":"embedding","provider":"gemini","kind":"quota_exhausted"},
                      {"role":"embedding","provider":"gemini","kind":"quota_exhausted"},
                      {"role":"embedding","provider":"gemini","kind":"quota_exhausted"}],
 "provider_failure_count":3,"outcome":"abstained","abstention_reason":"no_context",
 "confidence":0.0,"citations":0}
```
Healthy record:
```json
{"kb_version_id":"500793a5-…","generation_model":"openai/gpt-oss-120b","retrieved_chunks":20,
 "reranked_chunks":6,"retrieval_ms":39.86,"generation_ms":787.09,"total_ms":834.06,
 "provider_failures":[],"outcome":"answered","confidence":0.935,"citations":6}
```

During the incident the only signal was `ai.retrieval.failed` with no cause. This record answers
"which provider, which stage, which KB version, how slow, how many chunks, why it abstained" in one
line.

**Privacy:** the record carries a query *id*, never the query text, and no credential. A structural
test asserts the exported provider status has no credential-shaped field.
