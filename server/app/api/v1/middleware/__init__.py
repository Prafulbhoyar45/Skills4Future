"""API v1 middleware (AICD §3/§13)."""

from app.api.v1.middleware.rate_limit import RateLimitMiddleware

__all__ = ["RateLimitMiddleware"]
