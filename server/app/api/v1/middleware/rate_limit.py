"""Rate limiting middleware (AICD §3/§13, SIDA §6).

In-process token-bucket limiter keyed by client IP (per-user keying is applied once auth
runs, in a later enhancement — auth happens in dependencies, after middleware). Emits
``429`` + ``Retry-After`` + ``X-RateLimit-*`` headers. Enabled via
``security.rate_limit_enabled``. NO external gateway assumption — this is app-level.

A Redis-backed distributed limiter is the production seam (SIDA §12); the in-process bucket
is correct for a single instance and safe (fails open only within the instance).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp

from app.exceptions.error_response import ErrorEnvelope
from app.exceptions.errors import RateLimitError

_EXEMPT_PREFIXES = ("/health", "/api/v1/health", "/docs", "/openapi.json", "/redoc")


@dataclass
class _Bucket:
    tokens: float
    updated: float
    capacity: float
    refill_per_sec: float = field(default=1.0)

    def allow(self, now: float) -> bool:
        elapsed = now - self.updated
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_sec)
        self.updated = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, enabled: bool, per_minute: int, burst: int) -> None:
        super().__init__(app)
        self._enabled = enabled
        self._capacity = float(burst)
        self._refill = per_minute / 60.0
        self._per_minute = per_minute
        self._buckets: dict[str, _Bucket] = {}

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        if not self._enabled or any(request.url.path.startswith(p) for p in _EXEMPT_PREFIXES):
            return await call_next(request)

        key = request.client.host if request.client else "anonymous"
        now = time.monotonic()
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = _Bucket(
                tokens=self._capacity,
                updated=now,
                capacity=self._capacity,
                refill_per_sec=self._refill,
            )
            self._buckets[key] = bucket

        if not bucket.allow(now):
            envelope = ErrorEnvelope.from_exception(RateLimitError())
            return JSONResponse(
                status_code=429,
                content=envelope.model_dump(mode="json"),
                headers={
                    "Retry-After": "1",
                    "X-RateLimit-Limit": str(self._per_minute),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self._per_minute)
        response.headers["X-RateLimit-Remaining"] = str(int(bucket.tokens))
        return response
