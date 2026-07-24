"""Rate-limit & CSRF placeholders (AICD §13, SIDA §6).

These define the **contract seams** for security controls that are enforced in later
phases. They are intentionally no-ops now (Phase 2.3 implements no enforcement, no auth).
Feature routes will later depend on ``rate_limit_placeholder`` / ``csrf_protect_placeholder``
so swapping in the real implementation requires no route changes.
"""

from __future__ import annotations

from typing import Protocol


class RateLimiter(Protocol):
    """Port for a rate limiter (AICD §3/§13). Real token-bucket impl lands later."""

    async def check(self, key: str) -> bool:
        """Return True if the request is within limits; False if it should be 429'd."""
        ...


class NoOpRateLimiter:
    """Placeholder limiter that allows everything (Phase 2.3)."""

    async def check(self, key: str) -> bool:  # noqa: ARG002 - placeholder
        return True


async def rate_limit_placeholder() -> None:
    """FastAPI dependency placeholder — enforces nothing yet (AICD §13).

    Later phases replace the body with per-user/per-IP token-bucket enforcement that
    raises ``RateLimitError`` (→ 429). Routes depend on this now so the seam exists.
    """
    return None


async def csrf_protect_placeholder() -> None:
    """FastAPI dependency placeholder for CSRF protection (AICD §13).

    Bearer-token APIs are CSRF-immune; cookie-based refresh flows will enforce SameSite +
    CSRF token here when authentication is implemented (later phase).
    """
    return None
