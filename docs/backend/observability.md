# Observability Guide (HLD §14, SIDA §10)

Phase 2.3 provides framework-level observability **hooks**. The real OpenTelemetry
SDK/exporter and metrics backend are wired in the Infrastructure phase — call sites do
not change.

## Metrics (`app/observability/metrics.py`)
- In-process, thread-safe `MetricsRegistry` (counters + histograms), `get_metrics()` singleton.
- Framework metrics: `http_requests_total`, `http_request_duration_ms`, `app_startup_total`.
- `snapshot()` exposes values (used by tests / future `/metrics` exporter).
- **No AI metrics** yet (AIEO §12).

## Tracing (`app/observability/tracing.py`)
- `start_span(name)` / `get_tracer()` use the OpenTelemetry **API** if installed, else a
  no-op — so spans can be placed now and lit up later without code changes.
- Correlation/trace ids in the logging context (LLD §10) mean logs and traces correlate
  regardless of OTel SDK presence.

## Logging
- Structured JSON, nine channels, correlation/trace ids, PII redaction (LLD §10).
- Request access logs on the `application` channel; slow requests on `performance`.
