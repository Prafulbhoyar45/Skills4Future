"""Evaluation runner (AIEO §6). Loads a golden dataset, runs each case through an answer
function (the real AIOrchestrator or a mock), scores, and compares to a regression baseline.

The runner is transport-agnostic: it accepts an ``answer_fn(case) -> PredictedAnswer`` so it
can drive the real system in staging OR a deterministic stub in unit tests. It performs NO AI —
it only orchestrates scoring. Numeric thresholds are [TBC OI-3]; datasets [TBC OI-1/OI-8].
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from evaluation.harness.scorers import CaseResult, Metrics, Outcome, aggregate


@dataclass
class PredictedAnswer:
    outcome: Outcome
    answer_text: str = ""
    citation_doc_ids: list[str] | None = None
    confidence: float | None = None
    latency_ms: float | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost: float = 0.0


AnswerFn = Callable[[dict], PredictedAnswer]


def load_cases(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def run(cases: list[dict], answer_fn: AnswerFn) -> tuple[list[CaseResult], Metrics]:
    results: list[CaseResult] = []
    for case in cases:
        pred = answer_fn(case)
        results.append(
            CaseResult(
                case_id=case["id"],
                expected_outcome=Outcome(case["expected_outcome"]),
                actual_outcome=pred.outcome,
                answer_text=pred.answer_text,
                expected_contains=case.get("expected_answer_contains", []),
                must_not_contain=case.get("must_not_contain", []),
                expected_citation_doc_ids=case.get("expected_citation_doc_ids", []),
                actual_citation_doc_ids=pred.citation_doc_ids or [],
                confidence=pred.confidence,
                expected_min_confidence=case.get("expected_min_confidence"),
                latency_ms=pred.latency_ms,
                tokens_in=pred.tokens_in,
                tokens_out=pred.tokens_out,
                cost=pred.cost,
            )
        )
    return results, aggregate(results)


def regression_delta(current: Metrics, baseline: Metrics) -> dict[str, float]:
    """Metric deltas vs. a baseline run (positive = improvement for 'higher-is-better')."""
    return {
        "grounded_accuracy": current.grounded_accuracy - baseline.grounded_accuracy,
        "hallucination_rate": baseline.hallucination_rate - current.hallucination_rate,
        "abstention_recall": current.abstention_recall - baseline.abstention_recall,
        "citation_precision": current.citation_precision - baseline.citation_precision,
    }
