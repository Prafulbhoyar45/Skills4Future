"""Request body size limit (SIDA §6 request-size limit / DoS mitigation).

Rejects requests whose declared ``Content-Length`` exceeds the configured maximum with
a 413. This is a cheap first-line guard; the edge/WAF enforces stricter limits (SIDA §4).
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp

from app.exceptions.error_response import ErrorEnvelope
from app.exceptions.errors import ValidationError


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, max_bytes: int) -> None:
        super().__init__(app)
        self._max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self._max_bytes:
                    envelope = ErrorEnvelope.from_exception(
                        ValidationError(
                            "Request body too large.",
                            code="validation.body_too_large",
                        )
                    )
                    return JSONResponse(status_code=413, content=envelope.model_dump(mode="json"))
            except ValueError:
                pass
        return await call_next(request)
