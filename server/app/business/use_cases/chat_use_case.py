"""Chat application use-case (LLD §4, §7).

Coordinates the mandated flow AFTER auth/authz/validation (which happen in the API layer):
    AIOrchestrator → Persistence → Response.

* AI logic lives entirely in ``AIOrchestrator`` (Phase 2.5) — this use-case NEVER builds
  prompts, retrieves, or touches pgvector.
* Persistence reuses Phase 2.2 repositories/models: conversation + messages + citations +
  the immutable audit interaction record (prompt version, KB version, sources).

Owns the transaction (commits once). Returns the ``AnswerResult`` + persisted ids for the
router to shape into a response DTO.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import AnswerRequest, AnswerResult
from app.ai.orchestrator import AIOrchestrator
from app.api.v1.security import Principal
from app.infrastructure.persistence.enums import AuditEventType, MessageRole
from app.infrastructure.persistence.models import AuditLog, Citation, Message
from app.infrastructure.persistence.repositories.chat import ChatRepository
from app.logging.context import correlation_id_var


@dataclass
class ChatOutcome:
    result: AnswerResult
    conversation_id: uuid.UUID
    assistant_message_id: uuid.UUID


class ChatUseCase:
    def __init__(self, session: AsyncSession, orchestrator: AIOrchestrator) -> None:
        self._session = session
        self._orchestrator = orchestrator
        self._chat = ChatRepository(session)

    async def ask(
        self,
        principal: Principal,
        *,
        content: str,
        language: str | None,
        conversation_id: uuid.UUID | None,
    ) -> ChatOutcome:
        conversation = await self._resolve_conversation(principal, conversation_id, language)

        # Persist the user turn.
        seq = await self._chat.next_sequence(conversation.id)
        self._chat.add_message(
            Message(
                chat_session_id=conversation.id,
                sequence=seq,
                role=MessageRole.USER,
                content=content,
                language=language,
            )
        )

        # --- AI: delegate entirely to the orchestrator (grounded-or-abstain enforced there) ---
        result = await self._orchestrator.answer(
            AnswerRequest(
                query=content,
                role=principal.primary_role,
                user_id=principal.user_id,
                session_id=conversation.id,
                language=language,
            )
        )

        # Persist the assistant turn + provenance.
        assistant = Message(
            chat_session_id=conversation.id,
            sequence=seq + 1,
            role=MessageRole.ASSISTANT,
            content=result.answer,
            language=result.language,
            outcome=result.outcome,
            confidence=result.confidence,
            kb_version_id=result.kb_version_id,
        )
        self._chat.add_message(assistant)
        await self._session.flush()

        # Citations (only for answered turns; abstentions carry none).
        if result.citations:
            self._chat.add_citations(
                [
                    Citation(
                        message_id=assistant.id,
                        chunk_id=c.chunk_id,
                        kb_version_id=c.kb_version_id,
                        rank=c.rank,
                    )
                    for c in result.citations
                ]
            )

        # Immutable audit interaction record (EDD §10) — reconstructable answer.
        self._session.add(
            AuditLog(
                event_type=AuditEventType.INTERACTION,
                event="chat.interaction",
                actor_id=principal.user_id,
                actor_role=principal.primary_role.value,
                correlation_id=correlation_id_var.get(),
                kb_version_ref=str(result.kb_version_id) if result.kb_version_id else None,
                prompt_version_ref=result.prompt_version,
                payload={
                    "question": content,
                    "outcome": result.outcome.value,
                    "confidence": result.confidence,
                    "citation_chunk_ids": [str(c.chunk_id) for c in result.citations],
                    "provider": result.provider,
                    "model": result.model,
                },
            )
        )

        await self._session.commit()
        return ChatOutcome(
            result=result, conversation_id=conversation.id, assistant_message_id=assistant.id
        )

    async def _resolve_conversation(self, principal, conversation_id, language):  # type: ignore[no-untyped-def]
        if conversation_id is not None:
            existing = await self._chat.get_conversation(conversation_id, principal.user_id)
            if existing is not None:
                return existing
        # user_id may be None for token-only principals without a DB user; use subject-derived id.
        user_id = principal.user_id or uuid.uuid4()
        return await self._chat.create_conversation(user_id=user_id, language=language)
