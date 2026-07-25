"""Runtime provider status tracking (operational resilience — no architectural change).

The 2026-07-24 outage was invisible to readiness: the service reported UP while every
chat request abstained, because health only checked configuration and the database. This
module records what actually happened on each provider call so health, readiness, metrics
and alerts can be derived from evidence rather than from configuration.

Two independent signal sources, deliberately kept separate:

* **Passive outcomes** — every real call records success/failure and, on failure, *why*.
  A provider whose last call was quota-rejected is DOWN regardless of what a probe says.
* **Provider-reported rate limits** — parsed ONLY from headers the provider actually
  sends (Groq emits ``x-ratelimit-*``). Nothing is inferred, estimated or synthesized;
  a provider that reports nothing yields ``None``, not a guess.

No API key or credential value is stored, logged or exposed here.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, replace
from enum import Enum

_log = logging.getLogger(__name__)


class ProviderRole(str, Enum):
    """What the provider is used FOR. A provider can serve more than one role."""

    EMBEDDING = "embedding"
    GENERATION = "generation"


class FailureKind(str, Enum):
    """Why a provider call failed — drives health, alerting and the runbook."""

    QUOTA_EXHAUSTED = "quota_exhausted"  # 429 / ResourceExhausted
    UNAUTHORIZED = "unauthorized"  # 401/403 — bad or missing credential
    NOT_CONFIGURED = "not_configured"  # no credential supplied
    NOT_INSTALLED = "not_installed"  # optional SDK missing (e.g. ollama)
    UNAVAILABLE = "unavailable"  # 5xx / timeout / transport
    OTHER = "other"


# A provider is considered DOWN after this many consecutive failures with no success.
DEFAULT_FAILURE_THRESHOLD = 3
# Warn when the provider itself reports it has less than this fraction of a window left.
DEFAULT_REMAINING_WARN_RATIO = 0.10


@dataclass(frozen=True)
class RateLimitSnapshot:
    """Rate-limit figures **as reported by the provider**. Never inferred.

    Fields are ``None`` when the provider does not report them, so a consumer can always
    distinguish "provider says 0 remaining" from "provider tells us nothing".
    """

    limit_requests: int | None = None
    remaining_requests: int | None = None
    limit_tokens: int | None = None
    remaining_tokens: int | None = None
    reset_requests: str | None = None
    reset_tokens: str | None = None
    source: str = "provider-headers"

    @property
    def remaining_token_ratio(self) -> float | None:
        if not self.limit_tokens or self.remaining_tokens is None:
            return None
        return self.remaining_tokens / self.limit_tokens

    @property
    def remaining_request_ratio(self) -> float | None:
        if not self.limit_requests or self.remaining_requests is None:
            return None
        return self.remaining_requests / self.limit_requests


@dataclass
class ProviderStatus:
    """Accumulated evidence for one (role, provider) pair."""

    role: ProviderRole
    provider: str
    model: str | None = None

    calls: int = 0
    successes: int = 0
    failures: int = 0
    quota_failures: int = 0

    consecutive_failures: int = 0
    last_success_at: float | None = None
    last_failure_at: float | None = None
    last_failure_kind: FailureKind | None = None
    last_failure_detail: str | None = None

    rate_limit: RateLimitSnapshot | None = None

    @property
    def failure_rate(self) -> float:
        return (self.failures / self.calls) if self.calls else 0.0

    @property
    def quota_failure_rate(self) -> float:
        return (self.quota_failures / self.calls) if self.calls else 0.0

    @property
    def is_quota_exhausted(self) -> bool:
        """Last observed outcome was a quota rejection, with no success since."""
        if self.last_failure_kind is not FailureKind.QUOTA_EXHAUSTED:
            return False
        if self.last_success_at is None:
            return True
        return (self.last_failure_at or 0.0) > self.last_success_at

    def health(
        self,
        *,
        failure_threshold: int = DEFAULT_FAILURE_THRESHOLD,
        warn_ratio: float = DEFAULT_REMAINING_WARN_RATIO,
    ) -> tuple[str, str | None]:
        """Derive ``(status, detail)`` from recorded evidence.

        Returns one of ``"up" | "degraded" | "down" | "unknown"``. ``unknown`` means no
        call has been observed yet — the caller decides whether to probe.
        """
        if self.is_quota_exhausted:
            return "down", f"quota exhausted ({self.last_failure_detail or 'provider 429'})"
        if self.consecutive_failures >= failure_threshold:
            return "down", (
                f"{self.consecutive_failures} consecutive failures "
                f"({(self.last_failure_kind or FailureKind.OTHER).value})"
            )
        if self.calls == 0:
            return "unknown", "no calls observed"
        if self.consecutive_failures > 0:
            return "degraded", (
                f"{self.consecutive_failures} consecutive failures "
                f"({(self.last_failure_kind or FailureKind.OTHER).value})"
            )
        rl = self.rate_limit
        if rl is not None:
            for ratio, what in (
                (rl.remaining_token_ratio, "tokens"),
                (rl.remaining_request_ratio, "requests"),
            ):
                if ratio is not None and ratio <= warn_ratio:
                    return "degraded", f"provider reports {ratio:.0%} of {what} remaining"
        return "up", None

    def as_dict(self) -> dict[str, object]:
        status, detail = self.health()
        out: dict[str, object] = {
            "role": self.role.value,
            "provider": self.provider,
            "model": self.model,
            "status": status,
            "detail": detail,
            "calls": self.calls,
            "successes": self.successes,
            "failures": self.failures,
            "quota_failures": self.quota_failures,
            "failure_rate": round(self.failure_rate, 4),
            "quota_failure_rate": round(self.quota_failure_rate, 4),
            "consecutive_failures": self.consecutive_failures,
            "last_failure_kind": (self.last_failure_kind.value if self.last_failure_kind else None),
            "last_failure_detail": self.last_failure_detail,
            "quota_exhausted": self.is_quota_exhausted,
        }
        if self.rate_limit is not None:
            out["rate_limit"] = {k: v for k, v in vars(self.rate_limit).items() if v is not None}
        return out


def parse_groq_rate_limit_headers(headers) -> RateLimitSnapshot | None:  # type: ignore[no-untyped-def]
    """Parse Groq/OpenAI-compatible ``x-ratelimit-*`` headers.

    Returns ``None`` when the provider sent no rate-limit headers, so callers never
    mistake absence of data for a zero budget.
    """

    def _int(name: str) -> int | None:
        raw = headers.get(name)
        if raw is None:
            return None
        try:
            return int(str(raw).strip())
        except ValueError:
            return None

    snap = RateLimitSnapshot(
        limit_requests=_int("x-ratelimit-limit-requests"),
        remaining_requests=_int("x-ratelimit-remaining-requests"),
        limit_tokens=_int("x-ratelimit-limit-tokens"),
        remaining_tokens=_int("x-ratelimit-remaining-tokens"),
        reset_requests=headers.get("x-ratelimit-reset-requests"),
        reset_tokens=headers.get("x-ratelimit-reset-tokens"),
    )
    reported = [
        snap.limit_requests,
        snap.remaining_requests,
        snap.limit_tokens,
        snap.remaining_tokens,
        snap.reset_requests,
        snap.reset_tokens,
    ]
    return snap if any(v is not None for v in reported) else None


def classify_failure(exc: BaseException) -> tuple[FailureKind, str]:
    """Map a provider exception to a failure kind + a short, key-free detail string.

    Detection is on the provider's own error text/status, so it stays correct across the
    two very different SDK styles in use (google-generativeai exceptions vs. httpx/HTTP).
    """
    name = type(exc).__name__
    text = str(exc)
    low = text.lower()

    if name == "ResourceExhausted" or "429" in text or "quota" in low or "rate limit" in low:
        return FailureKind.QUOTA_EXHAUSTED, _short(text)
    if "not installed" in low:
        return FailureKind.NOT_INSTALLED, _short(text)
    if "not configured" in low or "api key" in low:
        return FailureKind.NOT_CONFIGURED, _short(text)
    if any(code in text for code in ("401", "403")) or "unauthor" in low or "permission" in low:
        return FailureKind.UNAUTHORIZED, _short(text)
    if any(code in text for code in ("500", "502", "503", "504")) or "timeout" in low:
        return FailureKind.UNAVAILABLE, _short(text)
    return FailureKind.OTHER, f"{name}: {_short(text)}"


def _short(text: str, limit: int = 160) -> str:
    return " ".join(text.split())[:limit]


def _emit_success(
    role: ProviderRole,
    provider: str,
    rate_limit: RateLimitSnapshot | None,
    *,
    recovered: bool,
) -> None:
    """Metrics + logs for a successful call. Emission never breaks the request path."""
    try:
        from app.observability import get_metrics

        labels = {"role": role.value, "provider": provider}
        metrics = get_metrics()
        metrics.increment("ai_provider_calls_total", labels={**labels, "outcome": "success"})
        if rate_limit is not None:
            # Provider-reported budget only — recorded as observations, never inferred.
            for field_name in (
                "remaining_tokens",
                "remaining_requests",
                "limit_tokens",
                "limit_requests",
            ):
                value = getattr(rate_limit, field_name)
                if value is not None:
                    metrics.observe(f"ai_provider_{field_name}", float(value), labels=labels)
        if recovered:
            _log.info(
                "ai.provider.recovered",
                extra={"event": "ai.provider.recovered", "role": role.value, "provider": provider},
            )
        if rate_limit is not None:
            for ratio, what in (
                (rate_limit.remaining_token_ratio, "tokens"),
                (rate_limit.remaining_request_ratio, "requests"),
            ):
                if ratio is not None and ratio <= DEFAULT_REMAINING_WARN_RATIO:
                    _log.warning(
                        "ai.provider.quota_low",
                        extra={
                            "event": "ai.provider.quota_low",
                            "role": role.value,
                            "provider": provider,
                            "budget": what,
                            "remaining_ratio": round(ratio, 4),
                        },
                    )
    except Exception:  # noqa: S110 - see below  # pragma: no cover
        # Intentionally silent: this runs inside the request path purely to emit telemetry.
        # Logging the failure here risks recursing into the same broken logging/metrics sink,
        # and observability must never turn a served request into an error.
        pass


def _emit_failure(
    role: ProviderRole,
    provider: str,
    kind: FailureKind,
    detail: str | None,
    consecutive: int,
) -> None:
    """Metrics + logs for a failed call.

    Logs the failure KIND explicitly. During the outage, `ai.retrieval.failed` was logged
    without the cause, so diagnosis required manual isolation instead of reading one line.
    """
    try:
        from app.observability import get_metrics
        from app.observability.query_diagnostics import note_provider_failure

        note_provider_failure(role.value, provider, kind.value)
        labels = {"role": role.value, "provider": provider}
        metrics = get_metrics()
        metrics.increment("ai_provider_calls_total", labels={**labels, "outcome": "failure"})
        metrics.increment("ai_provider_failures_total", labels={**labels, "kind": kind.value})
        if kind is FailureKind.QUOTA_EXHAUSTED:
            metrics.increment("ai_provider_quota_exhausted_total", labels=labels)
        level = _log.error if kind is FailureKind.QUOTA_EXHAUSTED else _log.warning
        level(
            "ai.provider.failed",
            extra={
                "event": "ai.provider.failed",
                "role": role.value,
                "provider": provider,
                "kind": kind.value,
                "detail": detail,
                "consecutive_failures": consecutive,
            },
        )
        if consecutive >= DEFAULT_FAILURE_THRESHOLD:
            _log.error(
                "ai.provider.down",
                extra={
                    "event": "ai.provider.down",
                    "role": role.value,
                    "provider": provider,
                    "kind": kind.value,
                    "consecutive_failures": consecutive,
                },
            )
    except Exception:  # noqa: S110 - see below  # pragma: no cover
        # Intentionally silent, same rationale as _emit_success: telemetry emission must
        # never convert a served request into an error, and logging from inside a failing
        # logging path risks recursing.
        pass


class ProviderStatusRegistry:
    """Process-wide provider evidence. Thread-safe; cheap enough for the hot path."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._statuses: dict[tuple[ProviderRole, str], ProviderStatus] = {}

    def _get(self, role: ProviderRole, provider: str) -> ProviderStatus:
        key = (role, provider)
        st = self._statuses.get(key)
        if st is None:
            st = ProviderStatus(role=role, provider=provider)
            self._statuses[key] = st
        return st

    def record_success(
        self,
        role: ProviderRole,
        provider: str,
        *,
        model: str | None = None,
        rate_limit: RateLimitSnapshot | None = None,
    ) -> None:
        with self._lock:
            st = self._get(role, provider)
            st.calls += 1
            st.successes += 1
            was_failing = st.consecutive_failures
            st.consecutive_failures = 0
            st.last_success_at = time.time()
            if model:
                st.model = model
            if rate_limit is not None:
                st.rate_limit = rate_limit
        _emit_success(role, provider, rate_limit, recovered=bool(was_failing))

    def record_failure(
        self,
        role: ProviderRole,
        provider: str,
        *,
        kind: FailureKind,
        detail: str | None = None,
        model: str | None = None,
    ) -> None:
        with self._lock:
            st = self._get(role, provider)
            st.calls += 1
            st.failures += 1
            st.consecutive_failures += 1
            st.last_failure_at = time.time()
            st.last_failure_kind = kind
            st.last_failure_detail = detail
            if kind is FailureKind.QUOTA_EXHAUSTED:
                st.quota_failures += 1
            if model:
                st.model = model
            consecutive = st.consecutive_failures
        _emit_failure(role, provider, kind, detail, consecutive)

    def record_exception(
        self,
        role: ProviderRole,
        provider: str,
        exc: BaseException,
        *,
        model: str | None = None,
    ) -> FailureKind:
        kind, detail = classify_failure(exc)
        self.record_failure(role, provider, kind=kind, detail=detail, model=model)
        return kind

    def get(self, role: ProviderRole, provider: str) -> ProviderStatus | None:
        with self._lock:
            st = self._statuses.get((role, provider))
            return replace(st) if st is not None else None

    def for_role(self, role: ProviderRole) -> list[ProviderStatus]:
        with self._lock:
            return [replace(s) for (r, _), s in self._statuses.items() if r is role]

    def snapshot(self) -> list[dict[str, object]]:
        with self._lock:
            return [s.as_dict() for s in self._statuses.values()]

    def reset(self) -> None:
        """Test hook only."""
        with self._lock:
            self._statuses.clear()


_registry = ProviderStatusRegistry()


def get_provider_status_registry() -> ProviderStatusRegistry:
    return _registry


__all__ = [
    "DEFAULT_FAILURE_THRESHOLD",
    "DEFAULT_REMAINING_WARN_RATIO",
    "FailureKind",
    "ProviderRole",
    "ProviderStatus",
    "ProviderStatusRegistry",
    "RateLimitSnapshot",
    "classify_failure",
    "get_provider_status_registry",
    "parse_groq_rate_limit_headers",
]
