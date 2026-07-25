"""Hybrid Chat Mode — general-AI fallback for coverage-driven abstentions.

The safety-critical properties, pinned deterministically (no live provider):

* KB answers are never touched.
* Only NO_CONTEXT / LOW_GROUNDING / LOW_CONFIDENCE fall back.
* UNSAFE / OUT_OF_SCOPE / UNFAITHFUL / PROVIDER_UNAVAILABLE never fall back.
* A general answer NEVER carries citations or a kb_version_id.
* A failed fallback degrades to the original abstention, never a 500.
"""

from __future__ import annotations

import uuid

import pytest

from app.ai.contracts import (
    AbstentionReason,
    AnswerOutcome,
    AnswerResult,
    AnswerSource,
    Citation,
    Completion,
    Usage,
)
from app.ai.orchestrator.hybrid import general_ai_answer, is_fallback_eligible
from app.ai.providers.registry import ProviderUnavailableError


def _abstention(reason: AbstentionReason) -> AnswerResult:
    return AnswerResult(
        outcome=AnswerOutcome.ABSTAINED,
        answer="I don't have that information in the approved Skills4Future knowledge base.",
        language="en",
        confidence=0.0,
        abstention_reason=reason,
    )


def _kb_answer() -> AnswerResult:
    return AnswerResult(
        outcome=AnswerOutcome.ANSWERED,
        answer="Skills4Future is a Shell-Edunet programme.",
        language="en",
        confidence=0.93,
        citations=[
            Citation(chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), kb_version_id=uuid.uuid4())
        ],
        kb_version_id=uuid.uuid4(),
        answer_source=AnswerSource.KNOWLEDGE_BASE,
    )


class _StubRouter:
    def __init__(self, text: str = "Paris is the capital of France.") -> None:
        self._text = text
        self.calls = 0

    async def generate(self, prompt, params):  # type: ignore[no-untyped-def]
        self.calls += 1
        return Completion(
            text=self._text,
            usage=Usage(tokens_in=10, tokens_out=8),
            model=params.model,
            provider="grok",
        )


# ------------------------------------------------------------------ eligibility
@pytest.mark.parametrize(
    "reason",
    [AbstentionReason.NO_CONTEXT, AbstentionReason.LOW_GROUNDING, AbstentionReason.LOW_CONFIDENCE],
)
def test_coverage_abstentions_are_eligible(reason):
    assert is_fallback_eligible(_abstention(reason), enabled=True) is True


@pytest.mark.parametrize(
    "reason",
    [
        AbstentionReason.UNSAFE,
        AbstentionReason.OUT_OF_SCOPE,
        AbstentionReason.UNFAITHFUL,
        AbstentionReason.PROVIDER_UNAVAILABLE,
    ],
)
def test_safety_and_infra_abstentions_are_not_eligible(reason):
    """The whole point: a safety refusal must never be answered from general knowledge."""
    assert is_fallback_eligible(_abstention(reason), enabled=True) is False


def test_answered_results_are_never_eligible():
    assert is_fallback_eligible(_kb_answer(), enabled=True) is False


def test_disabled_hybrid_never_falls_back():
    assert is_fallback_eligible(_abstention(AbstentionReason.NO_CONTEXT), enabled=False) is False


# ------------------------------------------------------------------ fallback answer
async def test_general_answer_is_answered_with_source_general_ai_and_no_citations():
    router = _StubRouter()
    original = _abstention(AbstentionReason.NO_CONTEXT)

    result = await general_ai_answer(
        "What is the capital of France?",
        original=original,
        provider_router=router,
        chat_model="openai/gpt-oss-120b",
    )

    assert router.calls == 1
    assert result.outcome is AnswerOutcome.ANSWERED
    assert result.answer_source is AnswerSource.GENERAL_AI
    assert result.answer == "Paris is the capital of France."
    assert result.abstention_reason is None
    # The invariant that matters most: a general answer NEVER carries citations or a KB id.
    assert result.citations == []
    assert result.kb_version_id is None


async def test_general_answer_preserves_language_and_provider():
    router = _StubRouter()
    original = AnswerResult(
        outcome=AnswerOutcome.ABSTAINED,
        answer="…",
        language="hi",
        confidence=0.0,
        abstention_reason=AbstentionReason.LOW_CONFIDENCE,
        trace_id="t-1",
    )

    result = await general_ai_answer(
        "प्रश्न",
        original=original,
        provider_router=router,
        chat_model="m",
    )

    assert result.language == "hi"
    assert result.provider == "grok"
    assert result.trace_id == "t-1"


async def test_fallback_failure_degrades_to_original_abstention():
    class _Down:
        async def generate(self, prompt, params):  # type: ignore[no-untyped-def]
            raise ProviderUnavailableError("all providers failed")

    original = _abstention(AbstentionReason.NO_CONTEXT)
    result = await general_ai_answer(
        "q", original=original, provider_router=_Down(), chat_model="m"
    )

    assert result is original  # unchanged: an abstention, not a 500


async def test_empty_generation_degrades_to_original():
    result = await general_ai_answer(
        "q",
        original=_abstention(AbstentionReason.NO_CONTEXT),
        provider_router=_StubRouter(text="   "),
        chat_model="m",
    )
    assert result.outcome is AnswerOutcome.ABSTAINED


async def test_unexpected_error_never_propagates():
    class _Boom:
        async def generate(self, prompt, params):  # type: ignore[no-untyped-def]
            raise RuntimeError("boom")

    original = _abstention(AbstentionReason.LOW_GROUNDING)
    result = await general_ai_answer(
        "q", original=original, provider_router=_Boom(), chat_model="m"
    )

    assert result is original
