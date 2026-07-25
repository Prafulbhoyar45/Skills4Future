"""Generation failover primitives — priority-ordered ``(provider, model)`` targets with a
per-target circuit breaker (AIEO §3, reliability debt R-1/H-2 closed).

Design goals (production, not demo):

* **Never let one provider/model outage look like a knowledge-base failure.** A target that
  fails (quota exhaustion, 5xx, timeout) is recorded and the router advances to the next healthy
  target. Only when *every* target is unavailable does generation raise
  ``ProviderUnavailableError`` — which the graph turns into an honest *service* abstention, never a
  "not in the knowledge base" message.
* **Fast failover under sustained outage.** A tripped breaker short-circuits a known-bad target so
  requests do not pay the full retry+timeout cost on every call (the documented ~4.4 s/request
  regression). After a cooldown the breaker half-opens and lets a single probe through.
* **Per-target isolation.** Groq's free tier caps *each model* independently, so
  ``grok:llama-3.1-8b-instant`` and ``grok:llama-3.3-70b-versatile`` are distinct targets with
  independent breakers — failover between models on the same provider defeats per-model daily caps.

This module holds no vendor logic and no I/O; it is pure, deterministic and unit-testable.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum

from app.infrastructure.persistence.enums import ProviderType


@dataclass(frozen=True)
class GenerationTarget:
    """One ordered failover destination: a specific model on a specific provider."""

    provider: ProviderType
    model: str

    @property
    def key(self) -> str:
        return f"{self.provider.value}:{self.model}"

    @classmethod
    def parse(cls, spec: str) -> "GenerationTarget":
        """Parse a ``"provider:model"`` spec. Model may itself contain ':' (rare) — split once."""
        provider, sep, model = spec.strip().partition(":")
        if not sep or not model.strip():
            raise ValueError(f"invalid generation target {spec!r}; expected 'provider:model'")
        return cls(ProviderType(provider.strip()), model.strip())


class BreakerState(str, Enum):
    CLOSED = "closed"      # healthy — requests flow
    OPEN = "open"          # tripped — requests short-circuited until cooldown elapses
    HALF_OPEN = "half_open"  # cooldown elapsed — a single probe is allowed


@dataclass
class _TargetHealth:
    consecutive_failures: int = 0
    opened_at: float | None = None       # monotonic seconds when the breaker tripped
    last_error: str | None = None
    total_failures: int = 0
    total_successes: int = 0


@dataclass
class CircuitBreaker:
    """Per-target circuit breaker.

    A target trips OPEN after ``failure_threshold`` consecutive failures and stays open for
    ``cooldown_seconds``. After the cooldown it becomes HALF_OPEN and permits exactly one probe;
    a successful probe closes it, a failed probe re-opens it. In-process state (per worker); this
    is intentional and sufficient — the goal is fast local failover, not distributed consensus.
    """

    failure_threshold: int = 3
    cooldown_seconds: float = 30.0
    _clock: "callable" = field(default=time.monotonic, repr=False)
    _health: dict[str, _TargetHealth] = field(default_factory=dict)

    def _h(self, key: str) -> _TargetHealth:
        return self._health.setdefault(key, _TargetHealth())

    def state(self, key: str) -> BreakerState:
        h = self._h(key)
        if h.opened_at is None:
            return BreakerState.CLOSED
        if (self._clock() - h.opened_at) >= self.cooldown_seconds:
            return BreakerState.HALF_OPEN
        return BreakerState.OPEN

    def allows(self, key: str) -> bool:
        """True if a request to this target should be attempted (closed or half-open probe)."""
        return self.state(key) is not BreakerState.OPEN

    def record_success(self, key: str) -> None:
        h = self._h(key)
        h.consecutive_failures = 0
        h.opened_at = None
        h.last_error = None
        h.total_successes += 1

    def record_failure(self, key: str, error: str | None = None) -> None:
        h = self._h(key)
        h.consecutive_failures += 1
        h.total_failures += 1
        h.last_error = error
        if h.consecutive_failures >= self.failure_threshold and h.opened_at is None:
            h.opened_at = self._clock()
        elif self.state(key) is BreakerState.HALF_OPEN:
            # a failed probe re-opens the breaker and restarts the cooldown
            h.opened_at = self._clock()

    def snapshot(self) -> dict[str, dict[str, object]]:
        """Monitoring view of every known target's health (for admin/health endpoints)."""
        return {
            key: {
                "state": self.state(key).value,
                "consecutive_failures": h.consecutive_failures,
                "total_failures": h.total_failures,
                "total_successes": h.total_successes,
                "last_error": h.last_error,
            }
            for key, h in self._health.items()
        }
