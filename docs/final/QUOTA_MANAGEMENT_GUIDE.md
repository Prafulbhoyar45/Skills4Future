# Quota Management Guide

**Date:** 2026-07-24 · **Rule: only report what providers actually expose.** Nothing here is
estimated, extrapolated or synthesized.

## What each provider actually tells us

| | Groq (generation) | Gemini (embeddings) |
|---|---|---|
| Rate-limit headers | ✅ `x-ratelimit-*` on every response | ❌ none |
| Remaining requests | ✅ | ❌ |
| Remaining tokens | ✅ | ❌ |
| Reset interval | ✅ (`1m26.4s`, `570ms`) | ❌ |
| Quota state | proactive **and** on failure | **only on failure** (429) |

Measured Groq response headers:
```
x-ratelimit-limit-requests: 1000     x-ratelimit-remaining-requests: 999
x-ratelimit-limit-tokens:   8000     x-ratelimit-remaining-tokens:   7924
x-ratelimit-reset-requests: 1m26.4s  x-ratelimit-reset-tokens:       570ms
```

**Consequence, stated plainly: remaining Gemini embedding budget is not observable.** It can only
be discovered by a call failing. No estimate is published in its place — `remaining_tokens` is
`None` for Gemini, and `None` is deliberately distinguishable from `0`.

## The two quota classes that caused the outage

| Provider | Limit | Window | Observed at failure |
|----------|-------|--------|---------------------|
| Gemini `gemini-embedding-001` | **1000 requests/day** | daily | `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier` |
| Groq `llama-3.3-70b-versatile` | **100000 tokens/day (TPD)** | daily, **per model** | `Limit 100000, Used 99980, Requested 1483` |

Two properties made these hard to see:

1. **Per-model budgets.** Groq meters each model separately, so swapping the model is a
   configuration change, not a code change — and a model at its limit says nothing about its
   siblings.
2. **A near-empty budget looks healthy to a small probe.** With 20 tokens left, a 42-token health
   check returned 200 while every 1,500-token RAG request failed. *A cheap probe cannot prove
   capacity.* This is why readiness relies on real-traffic outcomes.

## What is tracked

Per `(role, provider)`:

| Field | Source |
|-------|--------|
| `calls`, `successes`, `failures` | counted locally |
| `quota_failures`, `quota_failure_rate` | counted locally (429s) |
| `consecutive_failures` | counted locally |
| `last_failure_kind`, `last_failure_detail` | classified from the provider's error |
| `quota_exhausted` | derived: last outcome was a 429 with no success since |
| `rate_limit.*` | **provider headers only** — absent ⇒ `None` |

## Metrics

```
ai_provider_calls_total{role,provider,outcome}
ai_provider_failures_total{role,provider,kind}
ai_provider_quota_exhausted_total{role,provider}
ai_provider_remaining_tokens{role,provider}      # only where the provider reports it
ai_provider_remaining_requests{role,provider}
ai_provider_limit_tokens{role,provider}
ai_provider_limit_requests{role,provider}
```

Live sample:
```
ai_provider_calls_total[outcome=failure, provider=gemini, role=embedding] = 1.0
ai_provider_quota_exhausted_total[provider=gemini, role=embedding]        = 1.0
ai_provider_calls_total[outcome=success, provider=grok, role=generation]  = 1.0
ai_provider_remaining_tokens[provider=grok, role=generation]              = 7924
```

## Alert thresholds

| Signal | Condition | Severity | Meaning |
|--------|-----------|----------|---------|
| `ai.provider.quota_low` | provider reports ≤10% of a budget left | WARNING | Act before impact — Groq only |
| `ai.provider.failed` (`kind=quota_exhausted`) | any 429 | ERROR | Users are being abstained at |
| `ai.provider.down` | ≥3 consecutive failures | ERROR | Provider unusable |
| readiness `embedding_provider=down` | any | PAGE | Assistant cannot answer anything |
| `ai.provider.recovered` | first success after failures | INFO | Self-heal observed |

Suggested paging rule: **page on readiness, not on individual 429s.** A single 429 is absorbed by
retries; readiness DOWN means users are affected.

## Reducing quota consumption

| Practice | Effect |
|----------|--------|
| Run benchmarks on the `benchmark` profile | Removes bulk load from the serving budget — this is what caused both outages |
| Keep readiness probes unmetered | 0 quota per poll (verified) |
| `S4F_AI_VERIFY_PROVIDERS_ON_BOOT` | 1 embedding request + ~40 tokens per process start; disable in high-restart environments and accept DEGRADED-until-traffic |
| Swap the chat model when a per-model TPD is hit | Config-only; sibling models have independent budgets |

## Known blind spot

Gemini publishes no proactive quota signal, so embedding exhaustion is detectable only at the moment
of failure. Mitigations in place: the failure is classified immediately, readiness flips to DOWN on
the first occurrence, and `preflight_check` surfaces it before users do. Closing the gap properly
requires a provider-side quota API that does not currently exist.
