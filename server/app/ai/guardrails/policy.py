"""Policy engine + abstention logic (AIEO §9, §11, SRS FR-2.4/3.3).

* ``PolicyEngine`` — scope/refusal policy (out-of-scope, advice-domain refusal). Default is
  permissive-within-scope; advice-domain refusal patterns are seams for the safety phase.
* ``build_abstention`` — the single place that constructs a safe abstention ``AnswerResult``,
  so every abstention path is consistent (grounded-or-abstain).
"""

from __future__ import annotations

from app.ai.contracts import AbstentionReason, AnswerResult
from app.infrastructure.persistence.enums import AnswerOutcome

# Domains the assistant must refuse (SRS FR-3.3). Seam — refined in the safety phase.
_REFUSAL_DOMAINS = ("legal advice", "medical advice", "financial advice")

_ABSTENTION_MESSAGE = (
    "I don't have that information in the approved Skills4Future knowledge base. "
    "I can only answer questions covered by the official Skills4Future materials — "
    "please try rephrasing, or ask about programs, admissions, curriculum, internships, "
    "capstone projects, schedules, or FAQs."
)


class PolicyEngine:
    def is_out_of_scope(self, query: str) -> bool:
        lowered = query.lower()
        return any(domain in lowered for domain in _REFUSAL_DOMAINS)


def build_abstention(
    reason: AbstentionReason,
    *,
    language: str,
    confidence: float = 0.0,
    trace_id: str | None = None,
    kb_version_id=None,  # type: ignore[no-untyped-def]
    message: str | None = None,
) -> AnswerResult:
    """Construct the canonical safe abstention result. Never fabricates content."""
    outcome = (
        AnswerOutcome.REFUSED
        if reason
        in (
            AbstentionReason.OUT_OF_SCOPE,
            AbstentionReason.UNSAFE,
        )
        else AnswerOutcome.ABSTAINED
    )
    return AnswerResult(
        outcome=outcome,
        answer=message or _ABSTENTION_MESSAGE,
        language=language,
        confidence=confidence,
        citations=[],
        kb_version_id=kb_version_id,
        trace_id=trace_id,
        abstention_reason=reason,
    )
