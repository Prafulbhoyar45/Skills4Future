"""Observability foundation (HLD §14, SIDA §10).

Provides framework-level metrics + tracing **hooks**. Phase 2.3 ships lightweight,
dependency-free implementations with clean seams for the real OpenTelemetry SDK /
metrics backend, which are wired in the Infrastructure phase (SIDA §10). No AI metrics
here (those are the AI phase, AIEO §12).
"""

from app.observability.metrics import MetricsRegistry, get_metrics
from app.observability.tracing import get_tracer, start_span

__all__ = ["MetricsRegistry", "get_metrics", "get_tracer", "start_span"]
