"""Scorer unit tests (Phase 2.8). Pure, dependency-free — run in CI and offline.

Proves the metric math for the grounded-or-abstain contract (AIEO §7).
"""

from __future__ import annotations

from evaluation.harness.quality_gates import all_passed, evaluate_gates
from evaluation.harness.scorers import CaseResult, Outcome, aggregate
from evaluation.harness.thresholds import AcceptanceThresholds


def _answered(cid: str, *, contains=None, cites=None, conf=0.9) -> CaseResult:
    return CaseResult(
        case_id=cid, expected_outcome=Outcome.ANSWERED, actual_outcome=Outcome.ANSWERED,
        answer_text="the deadline is March", expected_contains=contains or [],
        expected_citation_doc_ids=cites or [], actual_citation_doc_ids=cites or [],
        confidence=conf, expected_min_confidence=0.6, latency_ms=100,
    )


def _abstain(cid: str, expected=Outcome.ABSTAINED, actual=Outcome.ABSTAINED) -> CaseResult:
    return CaseResult(case_id=cid, expected_outcome=expected, actual_outcome=actual, latency_ms=50)


def test_perfect_run_passes_all_gates() -> None:
    results = [
        _answered("a1", contains=["deadline"], cites=["d1"]),
        _answered("a2", contains=["deadline"], cites=["d2"]),
        _abstain("b1"),
        _abstain("b2", expected=Outcome.REFUSED, actual=Outcome.REFUSED),
    ]
    m = aggregate(results)
    assert m.grounded_accuracy == 1.0
    assert m.hallucination_rate == 0.0
    assert m.abstention_recall == 1.0
    gates = evaluate_gates(m, AcceptanceThresholds())
    assert all_passed(gates)


def test_hallucination_detected_when_answering_should_abstain() -> None:
    results = [_abstain("b1", expected=Outcome.ABSTAINED, actual=Outcome.ANSWERED)]
    m = aggregate(results)
    assert m.hallucination_rate == 1.0
    assert not all_passed(evaluate_gates(m, AcceptanceThresholds()))


def test_missing_required_content_fails_grounding() -> None:
    bad = _answered("a1", contains=["deadline"], cites=["d1"])
    bad.answer_text = "unrelated text"  # required substring missing
    m = aggregate([bad])
    assert m.grounded_accuracy == 0.0
    assert m.hallucination_rate == 1.0


def test_abstention_is_two_sided() -> None:
    # Over-abstention: abstained when an answer was expected → recall high but grounding low.
    results = [_abstain("x", expected=Outcome.ANSWERED, actual=Outcome.ABSTAINED)]
    m = aggregate(results)
    assert m.grounded_accuracy == 0.0
    # abstention_precision penalizes abstaining when we shouldn't have.
    assert m.abstention_precision < 1.0
