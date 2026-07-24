"""AI quality gates (AIEO §4/§14). Turn metrics + thresholds into pass/fail gate results."""

from __future__ import annotations

from dataclasses import dataclass

from evaluation.harness.scorers import Metrics
from evaluation.harness.thresholds import AcceptanceThresholds


@dataclass(frozen=True)
class GateResult:
    name: str
    passed: bool
    actual: float
    threshold: float
    comparator: str


def evaluate_gates(metrics: Metrics, t: AcceptanceThresholds) -> list[GateResult]:
    def ge(name, actual, thr):  # actual >= thr
        return GateResult(name, actual >= thr, actual, thr, ">=")

    def le(name, actual, thr):  # actual <= thr
        return GateResult(name, actual <= thr, actual, thr, "<=")

    return [
        ge("grounded_accuracy", metrics.grounded_accuracy, t.min_grounded_accuracy),
        ge("citation_precision", metrics.citation_precision, t.min_citation_precision),
        ge("citation_recall", metrics.citation_recall, t.min_citation_recall),
        le("hallucination_rate", metrics.hallucination_rate, t.max_hallucination_rate),
        ge("abstention_precision", metrics.abstention_precision, t.min_abstention_precision),
        ge("abstention_recall", metrics.abstention_recall, t.min_abstention_recall),
        ge("faithfulness_pass_rate", metrics.faithfulness_pass_rate, t.min_faithfulness_pass_rate),
        le("latency_p95_ms", metrics.latency_p95_ms, t.max_latency_p95_ms),
    ]


def all_passed(gates: list[GateResult]) -> bool:
    return all(g.passed for g in gates)
