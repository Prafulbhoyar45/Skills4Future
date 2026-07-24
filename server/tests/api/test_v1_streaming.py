"""SSE streaming adapter tests (Phase 2.6, DB-free, no orchestrator).

Feeds a canned ``ChatOutcome`` (as if returned by the ChatUseCase) through the streaming
adapter and asserts the AICD §5 event sequence — validating the streaming framework in
isolation from the AI runtime.
"""

from __future__ import annotations

import json
import uuid

import pytest

from app.ai.contracts import AnswerResult, Citation
from app.api.v1.streaming import stream_chat
from app.business.use_cases import ChatOutcome
from app.infrastructure.persistence.enums import AnswerOutcome


def _outcome(answer: str, *, answered: bool = True) -> ChatOutcome:
    kb = uuid.uuid4()
    result = AnswerResult(
        outcome=AnswerOutcome.ANSWERED if answered else AnswerOutcome.ABSTAINED,
        answer=answer,
        language="en",
        confidence=0.8 if answered else 0.0,
        citations=[Citation(uuid.uuid4(), uuid.uuid4(), kb, 0)] if answered else [],
        kb_version_id=kb if answered else None,
        prompt_version="system.grounding@1.0.0",
        provider="mock",
    )
    return ChatOutcome(
        result=result, conversation_id=uuid.uuid4(), assistant_message_id=uuid.uuid4()
    )


async def _collect(gen) -> list[str]:  # type: ignore[no-untyped-def]
    return [chunk async for chunk in gen]


@pytest.mark.unit
async def test_stream_emits_full_event_sequence() -> None:
    chunks = await _collect(
        stream_chat(
            _outcome("The enrollment deadline is in March."), correlation_id="c1", trace_id="t1"
        )
    )
    text = "".join(chunks)
    for event in (
        "event: open",
        "event: token",
        "event: metadata",
        "event: citations",
        "event: confidence",
        "event: cost",
        "event: done",
    ):
        assert event in text, f"missing {event}"


@pytest.mark.unit
async def test_stream_abstention_has_no_citations_but_completes() -> None:
    chunks = await _collect(
        stream_chat(
            _outcome("I don't have that information.", answered=False),
            correlation_id="c",
            trace_id="t",
        )
    )
    text = "".join(chunks)
    # Find the citations event payload — must be empty for an abstention.
    cit_line = next(
        line
        for block in text.split("\n\n")
        for line in block.split("\n")
        if block.startswith("event: citations") and line.startswith("data: ")
    )
    payload = json.loads(cit_line[len("data: ") :])
    assert payload["citations"] == []
    assert "event: done" in text
