"""Structured request logging + response timing (LLD §10, HLD §14, AICD §3).

Logs one structured line per request (application channel) with method, path, status,
and duration, and records framework metrics (request count + latency histogram). PII is
not logged (paths only; central redaction still applies). No request/response bodies.
"""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

from app.logging import LogChannel, get_logger
from app.observability import get_metrics

_log = get_logger(LogChannel.APPLICATION)
_perf = get_logger(LogChannel.PERFORMANCE)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Emit structured access logs + latency metrics."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)
        self._metrics = get_metrics()

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        start = time.perf_counter()
        method = request.method
        route = request.url.path
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            labels = {"method": method, "status": str(status)}
            self._metrics.increment("http_requests_total", labels=labels)
            self._metrics.observe(
                "http_request_duration_ms", duration_ms, labels={"method": method}
            )
            _log.info(
                "http.request",
                extra={
                    "event": "http.request",
                    "method": method,
                    "path": route,
                    "status": status,
                    "duration_ms": round(duration_ms, 2),
                },
            )
            if duration_ms > 1000:  # slow-request signal (tunable later, SIDA §10)
                _perf.warning(
                    "http.slow_request",
                    extra={
                        "event": "http.slow_request",
                        "path": route,
                        "duration_ms": round(duration_ms, 2),
                    },
                )
