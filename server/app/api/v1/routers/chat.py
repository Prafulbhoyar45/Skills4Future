"""Chat routers (AICD §4.3, §5). THIN — delegate to the ChatUseCase / AIOrchestrator.

Routers contain NO AI logic, NO retrieval, NO prompt building, NO pgvector access. They:
authenticate → authorize → validate (Pydantic) → call the use-case → shape the response.
Abstention is a successful 200 outcome (grounded-or-abstain), never an error.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.v1.dependencies import require_permissions
from app.api.v1.dependencies.services import ChatUseCaseDep, FeedbackUseCaseDep
from app.api.v1.schemas.chat import (
    ChatFeedbackRequest,
    ChatRequest,
    ChatResponse,
    CitationSchema,
    FeedbackResponse,
)
from app.api.v1.security import Principal
from app.api.v1.streaming import stream_chat
from app.business.use_cases import ChatOutcome
from app.logging.context import correlation_id_var, trace_id_var

router = APIRouter(prefix="/chat", tags=["chat"])


def _to_response(outcome: ChatOutcome) -> ChatResponse:
    r = outcome.result
    return ChatResponse(
        outcome=r.outcome.value,
        answer=r.answer,
        language=r.language,
        confidence=r.confidence,
        answer_source=r.answer_source.value,
        citations=[
            CitationSchema(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                kb_version_id=c.kb_version_id,
                rank=c.rank,
            )
            for c in r.citations
        ],
        kb_version_id=r.kb_version_id,
        prompt_version=r.prompt_version,
        model=r.model,
        provider=r.provider,
        abstained=not r.is_answered,
        abstention_reason=r.abstention_reason.value if r.abstention_reason else None,
        conversation_id=outcome.conversation_id,
        message_id=outcome.assistant_message_id,
        correlation_id=correlation_id_var.get(),
    )


@router.post(
    "", response_model=ChatResponse, operation_id="chatSendMessage", summary="Ask a question"
)
async def send_message(
    body: ChatRequest,
    use_case: ChatUseCaseDep,
    principal: Annotated[Principal, Depends(require_permissions("chat.ask"))],
) -> ChatResponse:
    outcome = await use_case.ask(
        principal,
        content=body.content,
        language=body.language,
        conversation_id=body.conversation_id,
    )
    return _to_response(outcome)


@router.post("/stream", operation_id="chatStreamMessage", summary="Ask a question (SSE stream)")
async def stream_message(
    body: ChatRequest,
    use_case: ChatUseCaseDep,
    principal: Annotated[Principal, Depends(require_permissions("chat.ask"))],
) -> StreamingResponse:
    # Reuse the orchestrator output; the SSE adapter segments it into the AICD §5 events.
    outcome = await use_case.ask(
        principal,
        content=body.content,
        language=body.language,
        conversation_id=body.conversation_id,
    )
    generator = stream_chat(
        outcome, correlation_id=correlation_id_var.get(), trace_id=trace_id_var.get()
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    operation_id="chatSendFeedback",
    summary="Rate an answer",
)
async def send_feedback(
    body: ChatFeedbackRequest,
    use_case: FeedbackUseCaseDep,
    principal: Annotated[Principal, Depends(require_permissions("chat.rate"))],
) -> FeedbackResponse:
    await use_case.record(
        principal, message_id=body.message_id, rating=body.rating, comment=body.comment
    )
    return FeedbackResponse(status="recorded")
