"""Tracing hooks (HLD §14, SIDA §10, AICD §3 end-to-end traces).

Provides ``start_span`` / ``get_tracer`` that use the OpenTelemetry **API** when it is
installed, and degrade to a no-op context manager otherwise. This lets Phase 2.3 place
spans at framework boundaries now, while the OTel **SDK/exporter** is wired in the
Infrastructure phase (SIDA §10) without touching call sites.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

try:  # OpenTelemetry API is optional in Phase 2.3.
    from opentelemetry import trace as _otel_trace  # type: ignore

    _OTEL_AVAILABLE = True
except Exception:  # pragma: no cover - absence path
    _otel_trace = None  # type: ignore
    _OTEL_AVAILABLE = False


def get_tracer(name: str = "skills4future-server") -> Any:
    """Return an OTel tracer if available, else ``None`` (no-op mode)."""
    if _OTEL_AVAILABLE:
        return _otel_trace.get_tracer(name)
    return None


@contextmanager
def start_span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[Any]:
    """Start a span if OTel is present; otherwise a no-op context.

    Correlation/trace ids are also carried in the logging context (LLD §10) so tracing
    and logs correlate regardless of whether the OTel SDK is active.
    """
    tracer = get_tracer()
    if tracer is None:
        yield None
        return
    with tracer.start_as_current_span(name) as span:  # pragma: no cover - needs OTel SDK
        if attributes:
            for k, v in attributes.items():
                span.set_attribute(k, v)
        yield span
