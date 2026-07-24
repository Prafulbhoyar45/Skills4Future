"""Grounding gate (LLD §6, AIEO §9, SRS FR-2.4) — the prime invariant enforcer.

Implements "grounding before generation": if no relevant context survives retrieval +
reranking (top score below the configured threshold, or no candidates), the gate FAILS and
the pipeline routes to abstention **before the LLM is ever called**. This is a code gate,
not prompt wording — the pipeline structurally cannot answer ungrounded.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.contracts import AbstentionReason, RetrievedChunk


@dataclass(frozen=True)
class GroundingDecision:
    passed: bool
    top_score: float
    reason: AbstentionReason | None = None


class GroundingGate:
    def __init__(self, *, threshold: float) -> None:
        self._threshold = threshold

    def evaluate(self, candidates: list[RetrievedChunk]) -> GroundingDecision:
        if not candidates:
            return GroundingDecision(False, 0.0, AbstentionReason.NO_CONTEXT)
        top = max(c.score for c in candidates)
        if top < self._threshold:
            return GroundingDecision(False, top, AbstentionReason.LOW_GROUNDING)
        return GroundingDecision(True, top)
