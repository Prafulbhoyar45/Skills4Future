"""AI evaluation hooks (AIEO §6/§7).

Interfaces + hooks for offline/regression evaluation and quality metrics. **No benchmark
execution** in this phase — that runs in the dedicated evaluation harness (`evaluation/` at
repo root) and is a release gate (SRS AC-11). These hooks let later phases plug the runtime
into the golden-dataset evaluation without changing call sites.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class QualityMetrics:
    """The AIEO §7 metric bundle (computed by the harness, not here)."""

    grounded_accuracy: float | None = None
    faithfulness: float | None = None
    citation_precision: float | None = None
    citation_recall: float | None = None
    retrieval_precision: float | None = None
    retrieval_recall: float | None = None
    hallucination_rate: float | None = None
    abstention_correctness: float | None = None


@dataclass(frozen=True)
class GoldenCase:
    """A golden question → expected answer/citations (dataset hook, AIEO §8)."""

    question: str
    language: str
    expected_answer: str | None = None
    expected_chunk_ids: list[str] | None = None


class OfflineEvaluator(Protocol):
    """Port for an offline evaluator (implemented by the harness, later)."""

    async def evaluate(self, cases: list[GoldenCase]) -> QualityMetrics: ...


class EvaluationService:
    """Runtime-side evaluation hooks. Registers a golden dataset + regression cases.

    Does not execute benchmarks — it holds the cases and exposes them to the harness
    (dependency inversion: the harness owns execution, the runtime owns the hooks).
    """

    def __init__(self) -> None:
        self._golden: list[GoldenCase] = []
        self._regression: list[GoldenCase] = []

    def register_golden(self, cases: list[GoldenCase]) -> None:
        self._golden.extend(cases)

    def register_regression(self, cases: list[GoldenCase]) -> None:
        self._regression.extend(cases)

    @property
    def golden(self) -> list[GoldenCase]:
        return list(self._golden)

    @property
    def regression(self) -> list[GoldenCase]:
        return list(self._regression)


__all__ = [
    "QualityMetrics",
    "GoldenCase",
    "OfflineEvaluator",
    "EvaluationService",
]
