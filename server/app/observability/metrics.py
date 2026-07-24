"""Metrics registry (HLD §14, SIDA §10).

A minimal, dependency-free, thread-safe in-process metrics registry with a stable
interface (counters + histograms). It is intentionally simple: the real backend
(OpenTelemetry / Prometheus exporter) is attached in the Infrastructure phase by
swapping the sink — callers use this interface and are unaffected.

Framework metrics recorded in Phase 2.3: request counts/latency, health checks, and
startup. **No AI metrics** here (AIEO §12).
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache


def _key(name: str, labels: dict[str, str] | None) -> tuple:
    return (name, tuple(sorted((labels or {}).items())))


@dataclass
class MetricsRegistry:
    """In-process counters + histogram summaries. Swap the sink later (SIDA §10)."""

    _counters: dict[tuple, float] = field(default_factory=lambda: defaultdict(float))
    _histograms: dict[tuple, list[float]] = field(default_factory=lambda: defaultdict(list))
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def increment(
        self, name: str, value: float = 1.0, labels: dict[str, str] | None = None
    ) -> None:
        with self._lock:
            self._counters[_key(name, labels)] += value

    def observe(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        with self._lock:
            self._histograms[_key(name, labels)].append(value)

    def snapshot(self) -> dict[str, object]:
        """Return a plain snapshot (used by tests and a future /metrics exporter)."""
        with self._lock:
            counters = {f"{n}{list(label)}": v for (n, label), v in self._counters.items()}
            histos = {
                f"{n}{list(label)}": {"count": len(vals), "sum": sum(vals)}
                for (n, label), vals in self._histograms.items()
            }
        return {"counters": counters, "histograms": histos}


@lru_cache(maxsize=1)
def get_metrics() -> MetricsRegistry:
    """Return the process-wide metrics registry (singleton)."""
    return MetricsRegistry()
