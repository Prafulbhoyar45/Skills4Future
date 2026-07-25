"""Hybrid Chat Mode — general-AI fallback for coverage-driven abstentions.

The certified pipeline is grounded-or-abstain: when the KB cannot support an answer it
returns a safe refusal. Hybrid Chat Mode adds ONE behaviour on top, without touching
retrieval, grounding, the embedding-space guard, provider abstraction or KB versioning:

    if the graph abstained *only because the KB lacks coverage*
    (no_context / low_grounding / low_confidence) and hybrid mode is enabled,
    answer the user from the configured LLM's general knowledge instead of refusing.

Hard invariants, enforced here:

* **Safety refusals never fall back.** UNSAFE (injection/moderation), OUT_OF_SCOPE and
  UNFAITHFUL keep their refusal. PROVIDER_UNAVAILABLE keeps its refusal (a fallback call
  would fail too). Only ``FALLBACK_ELIGIBLE_REASONS`` are eligible.
* **General answers never carry citations.** Citations bind a claim to a KB chunk; a
  general answer has no chunk, so ``citations`` is always empty and ``kb_version_id`` None.
* **The runtime guard is already satisfied** — the orchestrator runs the embedding-space
  check before the graph, so reaching this point means the process is space-compatible.
* **Provider abstraction is preserved** — generation goes through the same ProviderRouter
  the RAG path uses; no provider is called directly.
"""

from __future__ import annotations

from typing import Protocol

from app.ai.contracts import (
    FALLBACK_ELIGIBLE_REASONS,
    AnswerResult,
    AnswerSource,
    Completion,
)
from app.ai.providers.base import GenerationParams
from app.ai.providers.registry import ProviderUnavailableError
from app.infrastructure.persistence.enums import AnswerOutcome
from app.logging import LogChannel, get_logger


class _Generator(Protocol):
    """Minimal generation surface — the ProviderRouter or its timing proxy."""

    async def generate(self, prompt: str, params: GenerationParams) -> Completion: ...


_log = get_logger(LogChannel.APPLICATION)

# System prompt for the general-knowledge fallback. It must NOT claim to speak for the
# Skills4Future knowledge base, and must never invent citations or sources.
_GENERAL_AI_SYSTEM = (
    "You are the Skills4Future assistant operating in general-knowledge mode. The approved "
    "Skills4Future knowledge base does not cover this question, so answer it helpfully from "
    "your own general knowledge, the way a capable general-purpose assistant would.\n\n"
    "Rules:\n"
    "- Be accurate, concise and helpful across any topic (programming, math, science, "
    "writing, business, careers, general reasoning, everyday questions).\n"
    "- Do NOT claim your answer comes from Skills4Future materials.\n"
    "- Do NOT invent citations, sources, document names or references.\n"
    "- If you are genuinely unsure, say what you do and don't know rather than refusing.\n"
    "- Reply in the same language as the user's question."
)


def is_fallback_eligible(result: AnswerResult, *, enabled: bool) -> bool:
    """True iff a general-AI fallback should be attempted for this abstention."""
    if not enabled:
        return False
    if result.outcome is AnswerOutcome.ANSWERED:
        return False
    return result.abstention_reason in FALLBACK_ELIGIBLE_REASONS


async def general_ai_answer(
    query: str,
    *,
    original: AnswerResult,
    provider_router: _Generator,
    chat_model: str,
) -> AnswerResult:
    """Produce a general-knowledge answer, or return ``original`` if generation fails.

    Never raises: a provider failure during fallback is not worse than the abstention we
    already have, so it degrades back to that abstention rather than erroring the request.
    """
    params = GenerationParams(model=chat_model, system=_GENERAL_AI_SYSTEM)
    try:
        completion = await provider_router.generate(query, params)
    except ProviderUnavailableError:
        _log.warning(
            "ai.hybrid.fallback_unavailable",
            extra={"event": "ai.hybrid.fallback_unavailable", "reason": _reason(original)},
        )
        return original
    except Exception:
        _log.error(
            "ai.hybrid.fallback_failed",
            extra={"event": "ai.hybrid.fallback_failed", "reason": _reason(original)},
        )
        return original

    text = (completion.text or "").strip()
    if not text:
        return original

    _log.info(
        "ai.hybrid.general_ai_answer",
        extra={
            "event": "ai.hybrid.general_ai_answer",
            "reason": _reason(original),
            "provider": completion.provider,
            "model": completion.model,
        },
    )
    # A general answer: ANSWERED, source GENERAL_AI, NO citations, NO kb_version_id.
    return AnswerResult(
        outcome=AnswerOutcome.ANSWERED,
        answer=text,
        language=original.language,
        confidence=0.0,  # not a grounded confidence; the UI shows the source badge instead
        citations=[],
        kb_version_id=None,
        prompt_version=None,
        model=completion.model,
        provider=completion.provider,
        trace_id=original.trace_id,
        abstention_reason=None,
        usage=completion.usage,
        answer_source=AnswerSource.GENERAL_AI,
    )


def _reason(result: AnswerResult) -> str | None:
    return result.abstention_reason.value if result.abstention_reason else None


__all__ = ["general_ai_answer", "is_fallback_eligible"]
