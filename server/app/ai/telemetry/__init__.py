"""AI telemetry (AIEO §12, HLD §14).

AI-specific metrics + tracing hooks layered on the framework observability (Phase 2.3).
Records retrieval hit rate, abstention rate, faithfulness, latency, and per-node spans —
"quality-as-outage" signals (AIEO §12). Uses the process metrics registry + tracing seam.
"""

from __future__ import annotations

from app.observability import get_metrics, start_span


class AIMetrics:
    """Thin wrapper emitting AI-specific metrics on the shared registry."""

    def __init__(self) -> None:
        self._metrics = get_metrics()

    def record_turn(self, *, outcome: str, confidence: float, latency_ms: float) -> None:
        self._metrics.increment("ai_turns_total", labels={"outcome": outcome})
        self._metrics.observe("ai_confidence", confidence)
        self._metrics.observe("ai_turn_latency_ms", latency_ms)

    def record_abstention(self, reason: str) -> None:
        self._metrics.increment("ai_abstentions_total", labels={"reason": reason})

    def record_retrieval(self, *, candidates: int, grounded: bool) -> None:
        self._metrics.observe("ai_retrieval_candidates", float(candidates))
        self._metrics.increment(
            "ai_grounding_total", labels={"grounded": "true" if grounded else "false"}
        )


def node_span(name: str):  # type: ignore[no-untyped-def]
    """Return a tracing span context for a graph node (per-node spans — AIEO §12)."""
    return start_span(f"ai.node.{name}")


__all__ = ["AIMetrics", "node_span"]
