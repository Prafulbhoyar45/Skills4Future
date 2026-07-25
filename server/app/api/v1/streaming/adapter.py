"""Streaming adapter (AICD §5).

Consumes the ``AIOrchestrator`` output (a complete ``AnswerResult``, obtained via the
ChatUseCase) and emits the AICD §5 SSE event sequence. Because the AI layer returns a
completed, validated, cited result (grounded-or-abstain already enforced), this adapter
segments the final answer into ``token`` events and appends the metadata/citations/
confidence/cost/done events — it NEVER re-runs AI logic and NEVER fabricates tokens for an
abstention (an abstention streams its safe message + ``done`` with ``abstained=true``).

Provider-native token streaming (adding ``stream()`` to the LLM provider port) is a future
enhancement — it would slot in here without changing routers. Client disconnect stops the
generator (graceful cancellation) — FastAPI/Starlette handle the aborted connection.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from app.ai.contracts import AnswerResult
from app.api.v1.streaming.sse import SSEEvent, format_event
from app.business.use_cases import ChatOutcome


def _segment(text: str, *, size: int = 24) -> list[str]:
    """Segment the final answer into token-like chunks for streaming."""
    words = text.split(" ")
    chunks: list[str] = []
    current = ""
    for word in words:
        if len(current) + len(word) + 1 > size and current:
            chunks.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


async def stream_chat(
    outcome: ChatOutcome, *, correlation_id: str | None, trace_id: str | None
) -> AsyncIterator[str]:
    result: AnswerResult = outcome.result

    yield format_event(
        SSEEvent.OPEN,
        {
            "correlation_id": correlation_id,
            "trace_id": trace_id,
            "protocol_version": "1.0",
            "conversation_id": str(outcome.conversation_id),
        },
    )

    for i, chunk in enumerate(_segment(result.answer)):
        yield format_event(SSEEvent.TOKEN, {"delta": (chunk + " "), "index": i})

    yield format_event(
        SSEEvent.METADATA,
        {
            "language": result.language,
            "kb_version": str(result.kb_version_id) if result.kb_version_id else None,
            "prompt_version": result.prompt_version,
            # Hybrid Chat Mode: lets the UI badge KB vs General-AI answers.
            "answer_source": result.answer_source.value,
        },
    )
    yield format_event(
        SSEEvent.CITATIONS,
        {
            "citations": [
                {
                    "chunk_id": str(c.chunk_id),
                    "document_id": str(c.document_id),
                    "kb_version_id": str(c.kb_version_id),
                    "rank": c.rank,
                }
                for c in result.citations
            ]
        },
    )
    yield format_event(
        SSEEvent.CONFIDENCE,
        {
            "confidence": result.confidence,
            "abstained": not result.is_answered,
            "reason": result.abstention_reason.value if result.abstention_reason else None,
        },
    )
    yield format_event(
        SSEEvent.COST,
        {
            "tokens_in": result.usage.tokens_in,
            "tokens_out": result.usage.tokens_out,
            "provider": result.provider,
        },
    )
    yield format_event(
        SSEEvent.DONE,
        {
            "finish_reason": "stop",
            "outcome": result.outcome.value,
            "message_id": str(outcome.assistant_message_id),
        },
    )
