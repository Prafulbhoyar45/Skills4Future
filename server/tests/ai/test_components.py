"""Component unit tests (Phase 2.5, DB-free): guardrails, citations, confidence, prompting,
providers, language. No LLM calls, no DB, no LangGraph."""

from __future__ import annotations

import uuid

import pytest

from app.ai.citations import CitationGenerator, CitationResolver
from app.ai.confidence import ConfidenceCalculator, ConfidenceSignals, ThresholdModel
from app.ai.contracts import AbstentionReason, RetrievedChunk
from app.ai.guardrails import GroundingGate, HallucinationGuard, build_abstention
from app.ai.language import LanguageRouter
from app.ai.prompting import PromptManager, PromptTemplate, PromptValidationError, PromptVariables
from app.ai.prompting.manager import PromptRegistry
from app.ai.providers import (
    MockLLMProvider,
    ProviderRegistry,
    ProviderRouter,
    ProviderUnavailableError,
)
from app.infrastructure.persistence.enums import AnswerOutcome, ProviderType


def _chunk(content: str, score: float = 0.9) -> RetrievedChunk:
    return RetrievedChunk(uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), content, score)


# ---- Guardrails ----
@pytest.mark.unit
def test_grounding_gate_abstains_on_empty() -> None:
    assert not GroundingGate(threshold=0.3).evaluate([]).passed


@pytest.mark.unit
def test_grounding_gate_abstains_below_threshold() -> None:
    decision = GroundingGate(threshold=0.8).evaluate([_chunk("x", score=0.2)])
    assert not decision.passed
    assert decision.reason is AbstentionReason.LOW_GROUNDING


@pytest.mark.unit
def test_hallucination_guard_blocks_unsupported() -> None:
    guard = HallucinationGuard(threshold=0.5)
    faithful = guard.is_faithful(
        "apples oranges bananas", [_chunk("completely different words here")]
    )
    assert not faithful.faithful


@pytest.mark.unit
def test_abstention_never_carries_citations() -> None:
    result = build_abstention(AbstentionReason.LOW_CONFIDENCE, language="en")
    assert result.outcome is AnswerOutcome.ABSTAINED
    assert result.citations == []


# ---- Citations ----
@pytest.mark.unit
def test_citation_generator_and_verify() -> None:
    chunks = [_chunk("enrollment deadline program orientation details")]
    cites = CitationGenerator().generate("The enrollment deadline for the program", chunks)
    assert cites
    assert CitationResolver.verify(cites, chunks)


@pytest.mark.unit
def test_citation_verify_rejects_foreign_chunk() -> None:
    ctx = [_chunk("a")]
    foreign = CitationGenerator().generate("a", [_chunk("a b c d")])  # different chunk ids
    # foreign citations reference chunks not in ctx → verification fails
    assert not CitationResolver.verify(foreign, ctx) or foreign == []


# ---- Confidence ----
@pytest.mark.unit
def test_confidence_no_citations_penalized() -> None:
    calc = ConfidenceCalculator()
    with_c = calc.score(ConfidenceSignals(0.9, 0.9, 0.9, citation_count=3))
    without_c = calc.score(ConfidenceSignals(0.9, 0.9, 0.9, citation_count=0))
    assert without_c < with_c


@pytest.mark.unit
def test_threshold_model() -> None:
    assert ThresholdModel(0.5).should_abstain(0.4)
    assert not ThresholdModel(0.5).should_abstain(0.6)


# ---- Prompting ----
@pytest.mark.unit
def test_prompt_render_and_version() -> None:
    # Bind to the PRODUCTION prompt version so a version bump can never silently drift the suite.
    from app.ai.graph.deps import GraphConfig

    version = GraphConfig.prompt_version
    rendered = PromptManager().build(
        "system.grounding",
        version,
        PromptVariables(query="q", context="ctx", language="en"),
    )
    assert rendered.prompt_version == f"system.grounding@{version}"
    assert "<<<CONTEXT>>>" in rendered.text  # context delimited as data (injection defense)


@pytest.mark.unit
def test_prompt_versions_are_immutable() -> None:
    reg = PromptRegistry()
    reg.register(PromptTemplate("p", "1.0.0", "sys", "$query"))
    with pytest.raises(PromptValidationError):
        reg.register(
            PromptTemplate("p", "1.0.0", "sys-changed", "$query")
        )  # same version, diff hash


@pytest.mark.unit
def test_prompt_missing_variable_raises() -> None:
    from app.ai.graph.deps import GraphConfig

    with pytest.raises(PromptValidationError):
        PromptManager().build(
            "system.grounding",
            GraphConfig.prompt_version,
            PromptVariables(query="", context="c", language="en"),
        )


# ---- Providers ----
@pytest.mark.unit
async def test_router_falls_back_to_available_provider() -> None:
    from app.ai.providers.base import GenerationParams

    registry = ProviderRegistry()
    registry.register_llm(MockLLMProvider(response="ok"))
    router = ProviderRouter(registry, primary=ProviderType.OLLAMA, fallbacks=[])
    completion = await router.generate("prompt", GenerationParams(model="mock"))
    assert completion.text == "ok"


@pytest.mark.unit
async def test_router_raises_when_no_provider() -> None:
    from app.ai.providers.base import GenerationParams

    router = ProviderRouter(ProviderRegistry(), primary=ProviderType.GEMINI, fallbacks=[])
    with pytest.raises(ProviderUnavailableError):
        await router.generate("p", GenerationParams(model="x"))


# ---- Language ----
@pytest.mark.unit
def test_language_router_override_and_default() -> None:
    router = LanguageRouter()
    assert router.route("hello", override="pt-BR") == "pt"
    assert router.route("hello world") == "en"
