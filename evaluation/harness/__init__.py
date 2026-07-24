"""Offline evaluation harness (AIEO §6). Framework only — execution is gated on OI-1/OI-3/OI-8."""
from evaluation.harness.scorers import CaseResult, Metrics, Outcome, aggregate
from evaluation.harness.thresholds import DEFAULT, AcceptanceThresholds
from evaluation.harness.quality_gates import GateResult, all_passed, evaluate_gates

__all__ = ["CaseResult", "Metrics", "Outcome", "aggregate", "AcceptanceThresholds", "DEFAULT",
           "GateResult", "evaluate_gates", "all_passed"]
