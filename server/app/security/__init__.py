"""Application security foundation (SIDA §6, AICD §13).

Phase 2.3 delivers app-level security scaffolding: security headers + trusted hosts +
CORS + request-size limits are wired in the middleware stack (see ``app.middleware`` and
``app.core.app_factory``). This package holds the **placeholders** for controls that are
enforced in later phases: rate limiting and CSRF. **No JWT / login / authentication.**
"""

from app.security.placeholders import (
    NoOpRateLimiter,
    RateLimiter,
    csrf_protect_placeholder,
    rate_limit_placeholder,
)

__all__ = [
    "RateLimiter",
    "NoOpRateLimiter",
    "rate_limit_placeholder",
    "csrf_protect_placeholder",
]
