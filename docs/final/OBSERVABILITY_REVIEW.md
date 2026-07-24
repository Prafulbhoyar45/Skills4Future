# Observability Review

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

## Overall: **5.0 / 10** — excellent logs, missing the rest of the stack

## Strengths (verified)

| Capability | Evidence |
|------------|----------|
| Structured logging | JSON lines with `event`, `channel`, `service`, **`correlation_id`**, `trace_id` — genuinely above typical |
| Request tracing context | correlation id propagated through middleware into AI nodes; verified in the injection audit record |
| Security audit events | `ai.security.injection_blocked` with `rule`, `severity`, `stage`, `action` — and **no raw user text** (privacy-preserving forensics) |
| Liveness / readiness split | `/health/live` and `/health/ready`, with 503 on not-ready — correct for orchestrators |
| Slow-request detection | `http.slow_request` events emitted by middleware |
| In-process metrics | `MetricsRegistry.increment/record_*`; admin-only `/api/v1/admin/metrics` JSON summary |

## Gaps

| ID | Finding | Evidence | Impact | Effort | Priority |
|----|---------|----------|--------|:------:|:--------:|
| O-1 | **No metrics exporter** | metrics live in-process; no `/metrics` Prometheus endpoint; `metrics.py` states the exporter is "attached in the Infrastructure phase" | metrics vanish on restart; no scraping, no time series | 3–5 days | P1 |
| O-2 | **No dashboards** | none in the repository | no operational view of latency, abstention rate, provider errors | 1 wk | P2 |
| O-3 | **No alert rules / SLOs** | none defined | incidents are discovered by users, not monitors | 1 wk | P1 |
| O-4 | Tracing is optional/stubbed | OpenTelemetry API used only if installed; no exporter or collector configured | no distributed traces across API → graph → provider → DB | 1 wk | P2 |
| O-5 | Health checks omit critical dependencies | only `configuration` + `database` | LLM/vector outage invisible to probes | hours | P2 |
| O-6 | No log aggregation/retention policy | logs to stdout/file only | no searchable history for incident review | 1 wk | P2 |

## Readiness assessment
The platform emits **high-quality signals** but has **no destination for them**. The RAG-specific
metrics that matter operationally — abstention rate, grounding-gate rejections, citation counts,
provider error/fallback rate, retrieval latency percentiles — are computed but never exported.
Making `/metrics` scrapeable would convert existing instrumentation into real observability at
modest cost; this is the single highest-leverage operational improvement available.
