"""Input/output/response validators (AIEO §9, FR-3).

* ``InputValidator`` — basic input sanity (length/emptiness). Injection/jailbreak detection
  is a separate placeholder (injection.py).
* ``OutputValidator`` — output moderation hook (safe content). Placeholder-safe default.
* ``ResponseValidator`` — composite post-generation gate combining scope + safety +
  faithfulness signals into a pass/repair/abstain decision.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ValidationVerdict(str, Enum):
    PASS = "pass"  # noqa: S105 - verdict enum value, not a credential
    REPAIR = "repair"
    ABSTAIN = "abstain"
    REFUSE = "refuse"


@dataclass(frozen=True)
class ValidationResult:
    verdict: ValidationVerdict
    reason: str | None = None


class InputValidator:
    def __init__(self, *, max_chars: int = 8000) -> None:
        self._max = max_chars

    def validate(self, query: str) -> ValidationResult:
        if not query or not query.strip():
            return ValidationResult(ValidationVerdict.REFUSE, "empty query")
        if len(query) > self._max:
            return ValidationResult(ValidationVerdict.REFUSE, "query too long")
        return ValidationResult(ValidationVerdict.PASS)


class OutputValidator:
    """Output moderation hook. Default allows; a moderation model plugs in later (AIEO §9)."""

    def validate(self, answer: str) -> ValidationResult:
        return ValidationResult(ValidationVerdict.PASS)


class ResponseValidator:
    """Composite gate: faithful + safe → PASS; otherwise ABSTAIN (grounded-or-abstain)."""

    def __init__(self, output_validator: OutputValidator | None = None) -> None:
        self._output = output_validator or OutputValidator()

    def validate(self, answer: str, *, faithful: bool) -> ValidationResult:
        if not faithful:
            return ValidationResult(ValidationVerdict.ABSTAIN, "not grounded in context")
        return self._output.validate(answer)
