"""Reranking framework (LLD §6). Precision re-ordering before the grounding gate.

Non-LLM by default: a deterministic score model combines retrieval score with lexical
overlap to sharpen precision (no LLM reranking required). The ``Reranker`` port allows a
cross-encoder/model reranker to be dropped in later behind the same interface. On failure,
the pipeline falls back to the original retrieval order (never drops grounding).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Protocol

from app.ai.contracts import RetrievedChunk
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.RETRIEVAL)
_WORD = re.compile(r"\w+")


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD.findall(text)}


class Reranker(Protocol):
    async def rerank(self, query: str, candidates: list[RetrievedChunk], *, top_k: int) -> list[RetrievedChunk]: ...


@dataclass(frozen=True)
class ScoreModel:
    """Deterministic score = w_vec * vector_score + w_lex * lexical_overlap."""

    vector_weight: float = 0.7
    lexical_weight: float = 0.3

    def score(self, query_tokens: set[str], candidate: RetrievedChunk) -> float:
        overlap = 0.0
        if query_tokens:
            ct = _tokens(candidate.content)
            overlap = len(query_tokens & ct) / max(1, len(query_tokens))
        return self.vector_weight * candidate.score + self.lexical_weight * overlap


class HeuristicReranker:
    """Default non-LLM reranker (score model + trim). Falls back to input order on error."""

    def __init__(self, model: ScoreModel | None = None) -> None:
        self._model = model or ScoreModel()

    async def rerank(
        self, query: str, candidates: list[RetrievedChunk], *, top_k: int
    ) -> list[RetrievedChunk]:
        if not candidates:
            return []
        try:
            qt = _tokens(query)
            scored = sorted(
                candidates, key=lambda c: self._model.score(qt, c), reverse=True
            )
            return [
                replace(c, rank=i, score=self._model.score(qt, c))
                for i, c in enumerate(scored[:top_k])
            ]
        except Exception:  # noqa: BLE001 - fallback preserves grounding
            _log.warning("ai.rerank.fallback", extra={"event": "ai.rerank.fallback"})
            return candidates[:top_k]


__all__ = ["Reranker", "ScoreModel", "HeuristicReranker"]
