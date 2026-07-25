"""LangGraph shared state (LLD §6).

The typed state threaded through every node. Nodes read/write defined slices and return
partial updates. Carries the full provenance the invariants require (kb version, prompt
version, citations, confidence, outcome) so any answer is reconstructable.
"""

from __future__ import annotations

import uuid
from typing import Any, TypedDict

from app.ai.contracts import (
    AbstentionReason,
    AnswerResult,
    Citation,
    RetrievedChunk,
)
from app.infrastructure.persistence.enums import RoleType


class GraphState(TypedDict, total=False):
    # --- inputs ---
    query: str
    role: RoleType
    user_id: uuid.UUID | None
    session_id: uuid.UUID | None
    language_override: str | None
    correlation_id: str | None
    trace_id: str | None

    # --- derived ---
    language: str
    processed_query: str
    candidates: list[RetrievedChunk]
    reranked: list[RetrievedChunk]
    grounding_passed: bool
    grounding_top_score: float
    context_text: str
    prompt: str
    system_prompt: str
    prompt_version: str
    draft_answer: str
    usage: Any
    provider: str | None
    model: str | None
    faithfulness_support: float
    citations: list[Citation]
    confidence: float
    kb_version_id: uuid.UUID | None
    abstention_reason: AbstentionReason | None

    # --- routing flags ---
    # Written by response_validation / confidence_calculation and read by
    # route_after_validation / route_after_confidence.
    #
    # These MUST be declared here. LangGraph coerces the state handed to a callable
    # annotated ``state: GraphState`` down to this schema, so an undeclared key reads back
    # as None inside the routes — both of which then take their `abstain` branch
    # unconditionally, and the graph can never reach `output_answer`. They were previously
    # written with `# type: ignore[typeddict-unknown-key]`; the type checker was correct
    # and the suppression hid a defect that made every answer an abstention.
    _validation_pass: bool
    _answerable: bool

    # --- output ---
    result: AnswerResult
    error: str | None


def initial_state(
    *,
    query: str,
    role: RoleType,
    user_id: uuid.UUID | None,
    session_id: uuid.UUID | None,
    language_override: str | None,
    correlation_id: str | None,
    trace_id: str | None,
) -> GraphState:
    return GraphState(
        query=query,
        role=role,
        user_id=user_id,
        session_id=session_id,
        language_override=language_override,
        correlation_id=correlation_id,
        trace_id=trace_id,
        candidates=[],
        reranked=[],
        citations=[],
        confidence=0.0,
        grounding_passed=False,
        grounding_top_score=0.0,
        faithfulness_support=0.0,
        error=None,
    )
