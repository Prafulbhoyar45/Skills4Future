"""Correlation / request context middleware (AICD §3, LLD §10).

Establishes the request-scoped ids that propagate end-to-end (client → server → …
→ logs → audit):

* ``X-Correlation-Id`` — accepted from the client if present, else generated. Echoed
  back on the response so the client can link to server logs (AICD §12).
* ``X-Trace-Id`` — accepted from upstream tracing if present.
* ``request_id`` — a fresh per-request id stored on ``request.state``.

Ids are bound into the logging ``ContextVar``s (LLD §10) so every log line for the
request carries them, without threading them through call signatures.

This is NOT authentication — no identity is established here (auth is a later phase).
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.logging.context import (
    bind_context,
    correlation_id_var,
    new_correlation_id,
    trace_id_var,
)

CORRELATION_HEADER = "X-Correlation-Id"
REQUEST_ID_HEADER = "X-Request-Id"
TRACE_HEADER = "X-Trace-Id"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Bind correlation/trace/request ids for the request lifetime."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        correlation_id = request.headers.get(CORRELATION_HEADER) or new_correlation_id()
        trace_id = request.headers.get(TRACE_HEADER)
        request_id = new_correlation_id()

        bind_context(correlation_id=correlation_id, trace_id=trace_id)
        request.state.correlation_id = correlation_id
        request.state.request_id = request_id
        request.state.trace_id = trace_id

        try:
            response: Response = await call_next(request)
        finally:
            # Reset context so ids never leak across requests (LLD §10 isolation).
            correlation_id_var.set(None)
            trace_id_var.set(None)

        response.headers[CORRELATION_HEADER] = correlation_id
        response.headers[REQUEST_ID_HEADER] = request_id
        if trace_id:
            response.headers[TRACE_HEADER] = trace_id
        return response
