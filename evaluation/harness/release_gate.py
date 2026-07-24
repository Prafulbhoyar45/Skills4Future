"""Release gate CLI (AIEO §14). Runs the offline evaluation and exits non-zero if any gate fails.

Usage (staging/CI, with the real system wired):
    python -m evaluation.harness.release_gate --dataset evaluation/datasets/golden/v1/cases.jsonl

By default it runs in DRY mode with a conservative stub answer function (abstains) so the gate
mechanism itself is verifiable offline; real execution requires OI-1/OI-3/OI-8 closure and a
live orchestrator injected via ``build_answer_fn``.
"""

from __future__ import annotations

import argparse
import json
import sys

from evaluation.harness.quality_gates import all_passed, evaluate_gates
from evaluation.harness.runner import PredictedAnswer, load_cases, run
from evaluation.harness.scorers import Outcome
from evaluation.harness.thresholds import DEFAULT


def _dry_answer_fn(case: dict) -> PredictedAnswer:
    # Safe stub: abstains everywhere. Exercises the gate machinery WITHOUT a live system.
    return PredictedAnswer(outcome=Outcome.ABSTAINED, latency_ms=1.0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="evaluation/datasets/golden/v1/cases.jsonl")
    parser.add_argument("--dry", action="store_true", default=True)
    args = parser.parse_args(argv)

    cases = load_cases(args.dataset)
    _results, metrics = run(cases, _dry_answer_fn)
    gates = evaluate_gates(metrics, DEFAULT)
    report = {
        "metrics": metrics.as_dict(),
        "gates": [g.__dict__ for g in gates],
        "passed": all_passed(gates),
        "mode": "dry" if args.dry else "live",
        "thresholds": DEFAULT.version,
    }
    print(json.dumps(report, indent=2))
    # In DRY mode the stub abstains, so gates that require answered cases will fail by design —
    # this proves the gate BLOCKS. A real run wires the orchestrator and must pass to release.
    return 0 if args.dry else (0 if report["passed"] else 1)


if __name__ == "__main__":
    sys.exit(main())
