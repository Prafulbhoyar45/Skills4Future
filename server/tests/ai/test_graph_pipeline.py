"""Grounded-or-abstain pipeline tests (Phase 2.5, DB-free, no LangGraph).

These are the most important tests in the AI layer: they prove the invariant holds across
the node pipeline — a grounded query is answered with citations; every ungrounded/unfaithful
path abstains WITHOUT fabricating an answer.
"""

from __future__ import annotations

import pytest

from app.ai.contracts import AbstentionReason
from app.infrastructure.persistence.enums import AnswerOutcome
from tests.ai.conftest import build_deps, make_chunk, run_pipeline


@pytest.mark.unit
async def test_grounded_query_is_answered_with_citations(grounded_chunks) -> None:  # type: ignore[no-untyped-def]
    deps = build_deps(
        grounded_chunks,
        response="Grounded answer based on the provided context program enrollment.",
    )
    result = await run_pipeline(deps, "How do I enroll in the program?")
    assert result.outcome is AnswerOutcome.ANSWERED
    assert result.citations, "answered result MUST carry citations (citation-required)"
    assert result.kb_version_id is not None
    # Bound to the production prompt version (drift-proof).
    from app.ai.graph.deps import GraphConfig

    assert result.prompt_version == f"system.grounding@{GraphConfig.prompt_version}"
    assert result.confidence > 0


@pytest.mark.unit
async def test_no_context_abstains() -> None:
    deps = build_deps([], response="anything")
    result = await run_pipeline(deps, "What is the meaning of life?")
    assert result.outcome is AnswerOutcome.ABSTAINED
    assert result.abstention_reason is AbstentionReason.NO_CONTEXT
    assert result.citations == []


@pytest.mark.unit
async def test_unfaithful_generation_abstains() -> None:
    # Chunk passes the grounding score gate but is topically unrelated to the answer,
    # so the hallucination guard blocks it → abstain (no fabricated answer surfaces).
    unrelated = [make_chunk("A cooking recipe about tomatoes, basil, and olive oil.", score=0.9)]
    deps = build_deps(unrelated, response="Grounded answer based on the provided context.")
    result = await run_pipeline(deps, "How do I enroll?")
    assert result.outcome is AnswerOutcome.ABSTAINED
    assert result.abstention_reason is AbstentionReason.UNFAITHFUL


@pytest.mark.unit
async def test_out_of_scope_refuses() -> None:
    deps = build_deps([make_chunk("irrelevant")], response="x")
    result = await run_pipeline(deps, "Can you give me legal advice about my contract?")
    assert result.outcome is AnswerOutcome.REFUSED
    assert result.abstention_reason is AbstentionReason.OUT_OF_SCOPE


@pytest.mark.unit
async def test_empty_query_refused() -> None:
    deps = build_deps([make_chunk("x")], response="x")
    result = await run_pipeline(deps, "   ")
    assert result.outcome is AnswerOutcome.REFUSED
