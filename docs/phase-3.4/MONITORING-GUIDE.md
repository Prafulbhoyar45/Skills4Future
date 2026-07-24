# Monitoring Guide (Step 7)

Observability for the running platform. Uses the platform's existing structured logging + metrics +
OpenTelemetry hooks (Phase 2.3 `S4F_OBS_*`). Configuration only — no code changes.

## 1. Signals to collect
| Signal | Where | Key fields/metrics |
|--------|-------|--------------------|
| **Structured logs** | app (JSON, PII-redacted) | request_id, route, role, kb_version, outcome (answered/abstained), latency_ms |
| **Metrics** | `S4F_OBS_METRICS_ENABLED=true` | request rate/errors, retrieval latency histogram, provider latency/errors |
| **Traces** | `S4F_OBS_TRACING_ENABLED=true`, OTLP endpoint | span tree: API → retriever → provider; DB spans |
| **Pipeline** | ingestion CLI logs/metrics | crawl duration, docs registered/duplicate/rejected, chunks, **embedding throughput**, **vectors/sec**, retries, published version |
| **Publication history** | `knowledge_version` + audit log | version, activated_at, actor, doc/chunk/vector counts |

## 2. Dashboards
1. **Serving health** — availability, RPS, error %, retrieval p50/p95/p99, provider latency.
2. **Grounding quality** — answered vs abstained rate, citation coverage, gate pass/fail trend.
3. **Ingestion** — job status, duration, docs delta, embedding throughput, retries, last published version.
4. **Infra** — DB CPU/connections/replication lag, vector index size, Redis hit rate/memory, object-store size.

## 3. Alerts (thresholds tie to SLOs)
| Alert | Condition |
|-------|-----------|
| API error spike | 5xx rate > 2% for 5m |
| Latency SLO breach | retrieval p95 > 6000ms for 10m |
| Grounding regression | abstention rate drift or gate fail on scheduled eval |
| Provider degraded | provider error rate > 5% / quota near limit → fallback provider engaged |
| Pipeline failure | crawl/publish job non-zero exit; publish gate blocked |
| Backup failure | nightly dump/PITR check failed |
| DB health | connections > 80% pool, replication lag > 30s |

## 4. Error tracking
Route ERROR logs + unhandled exceptions to the error tracker keyed by request_id (correlates with
traces and audit). Redaction (`S4F_REDACT_PII=true`) stays on in all environments.

## 5. Retrieval-latency & throughput measurement
p95 from the retrieval span histogram; embedding throughput and vectors/sec from ingestion metrics
(Step 11). These are **measured at runtime** — populate the Performance section of the Go-Live Report
from live data, never estimates.
