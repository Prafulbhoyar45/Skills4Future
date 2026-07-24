"""Confidence engine (LLD §6, FR-2.4, NFR-6).

Provider-independent scoring that aggregates retrieval, reranking, and faithfulness signals
into a single [0,1] confidence. Drives the abstention decision: below the abstention
threshold → abstain (two-sided metric — balances safety vs. over-abstention, AIEO §7).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConfidenceSignals:
    grounding_top_score: float          # from grounding gate
    rerank_top_score: float             # best reranked score
    faithfulness_support: float         # from hallucination guard
    citation_count: int


@dataclass(frozen=True)
class ThresholdModel:
    abstention_threshold: float

    def should_abstain(self, confidence: float) -> bool:
        return confidence < self.abstention_threshold


class ConfidenceCalculator:
    """Evidence-weighted confidence. Provider-independent (no model call)."""

    def __init__(
        self,
        *,
        w_grounding: float = 0.35,
        w_rerank: float = 0.25,
        w_faithfulness: float = 0.4,
    ) -> None:
        total = w_grounding + w_rerank + w_faithfulness
        self._wg = w_grounding / total
        self._wr = w_rerank / total
        self._wf = w_faithfulness / total

    def score(self, signals: ConfidenceSignals) -> float:
        base = (
            self._wg * signals.grounding_top_score
            + self._wr * signals.rerank_top_score
            + self._wf * signals.faithfulness_support
        )
        # No citations → cannot be a confident grounded answer (citation-required).
        if signals.citation_count == 0:
            base *= 0.5
        return max(0.0, min(1.0, base))


__all__ = ["ConfidenceCalculator", "ConfidenceSignals", "ThresholdModel"]
