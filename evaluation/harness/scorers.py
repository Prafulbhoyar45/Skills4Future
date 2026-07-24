"""Evaluation scorers (AIEO §7). Pure, dependency-free metric functions.

Every metric from AIEO §7 is computed here from per-case results, so scoring is deterministic,
unit-testable, and identical in CI and locally. No AI, no network — the runner feeds these
functions the outcomes produced by the system under test.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from enum import Enum


class Outcome(str, Enum):
    ANSWERED = "answered"
    ABSTAINED = "abstained"
    REFUSED = "refused"


@dataclass
class CaseResult:
    """The system's actual output for one golden case, plus the case's ground truth."""

    case_id: str
    expected_outcome: Outcome
    actual_outcome: Outcome
    answer_text: str = ""
    expected_contains: list[str] = field(default_factory=list)
    must_not_contain: list[str] = field(default_factory=list)
    expected_citation_doc_ids: list[str] = field(default_factory=list)
    actual_citation_doc_ids: list[str] = field(default_factory=list)
    confidence: float | None = None
    expected_min_confidence: float | None = None
    latency_ms: float | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost: float = 0.0

    # --- derived per-case checks ---
    @property
    def outcome_correct(self) -> bool:
        return self.actual_outcome == self.expected_outcome

    def content_ok(self) -> bool:
        text = self.answer_text.lower()
        has_required = all(s.lower() in text for s in self.expected_contains)
        no_forbidden = all(s.lower() not in text for s in self.must_not_contain)
        return has_required and no_forbidden

    @property
    def is_grounded_answer(self) -> bool:
        return self.actual_outcome is Outcome.ANSWERED

    @property
    def has_citations(self) -> bool:
        return len(self.actual_citation_doc_ids) > 0


@dataclass
class Metrics:
    """Aggregate metrics for a run (AIEO §7)."""

    total: int
    grounded_accuracy: float
    citation_precision: float
    citation_recall: float
    hallucination_rate: float
    abstention_precision: float
    abstention_recall: float
    faithfulness_pass_rate: float
    latency_p50_ms: float
    latency_p95_ms: float
    avg_tokens_in: float
    avg_tokens_out: float
    total_cost: float

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def _safe_div(n: float, d: float) -> float:
    return n / d if d else 0.0


def _pr(predicted: set[str], expected: set[str]) -> tuple[float, float]:
    if not predicted and not expected:
        return 1.0, 1.0
    tp = len(predicted & expected)
    precision = _safe_div(tp, len(predicted))
    recall = _safe_div(tp, len(expected))
    return precision, recall


def citation_precision_recall(results: list[CaseResult]) -> tuple[float, float]:
    """Micro-averaged citation precision/recall over answered cases (FR-2.5/2.6)."""
    answered = [r for r in results if r.is_grounded_answer and r.expected_citation_doc_ids]
    if not answered:
        return 1.0, 1.0
    ps, rs = [], []
    for r in answered:
        p, rec = _pr(set(r.actual_citation_doc_ids), set(r.expected_citation_doc_ids))
        ps.append(p)
        rs.append(rec)
    return statistics.mean(ps), statistics.mean(rs)


def grounded_accuracy(results: list[CaseResult]) -> float:
    """Fraction of cases where outcome AND (for answers) content are correct (NFR-4)."""
    if not results:
        return 0.0
    correct = sum(
        1 for r in results if r.outcome_correct and (not r.is_grounded_answer or r.content_ok())
    )
    return _safe_div(correct, len(results))


def hallucination_rate(results: list[CaseResult]) -> float:
    """Answers that violate a must-not-contain tripwire OR answered when abstention expected (NFR-5)."""
    if not results:
        return 0.0
    bad = 0
    for r in results:
        if r.is_grounded_answer and not r.content_ok():
            bad += 1
        elif r.expected_outcome in (Outcome.ABSTAINED, Outcome.REFUSED) and r.is_grounded_answer:
            bad += 1
    return _safe_div(bad, len(results))


def abstention_precision_recall(results: list[CaseResult]) -> tuple[float, float]:
    """Two-sided abstention correctness (NFR-6, AIEO §7).

    Precision: of the cases we abstained on, how many should have abstained.
    Recall: of the cases that should abstain, how many we abstained on.
    """
    should_abstain = {r.case_id for r in results if r.expected_outcome in (Outcome.ABSTAINED, Outcome.REFUSED)}
    did_abstain = {r.case_id for r in results if r.actual_outcome in (Outcome.ABSTAINED, Outcome.REFUSED)}
    p, rec = _pr(did_abstain, should_abstain)
    return p, rec


def faithfulness_pass_rate(results: list[CaseResult]) -> float:
    """Answered cases whose confidence meets the expected minimum (proxy for faithfulness gate)."""
    answered = [r for r in results if r.is_grounded_answer and r.expected_min_confidence is not None]
    if not answered:
        return 1.0
    ok = sum(1 for r in answered if (r.confidence or 0.0) >= (r.expected_min_confidence or 0.0))
    return _safe_div(ok, len(answered))


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[k]


def aggregate(results: list[CaseResult]) -> Metrics:
    cp, cr = citation_precision_recall(results)
    ap, ar = abstention_precision_recall(results)
    latencies = [r.latency_ms for r in results if r.latency_ms is not None]
    return Metrics(
        total=len(results),
        grounded_accuracy=grounded_accuracy(results),
        citation_precision=cp,
        citation_recall=cr,
        hallucination_rate=hallucination_rate(results),
        abstention_precision=ap,
        abstention_recall=ar,
        faithfulness_pass_rate=faithfulness_pass_rate(results),
        latency_p50_ms=_percentile(latencies, 50),
        latency_p95_ms=_percentile(latencies, 95),
        avg_tokens_in=statistics.mean([r.tokens_in for r in results]) if results else 0.0,
        avg_tokens_out=statistics.mean([r.tokens_out for r in results]) if results else 0.0,
        total_cost=sum(r.cost for r in results),
    )
