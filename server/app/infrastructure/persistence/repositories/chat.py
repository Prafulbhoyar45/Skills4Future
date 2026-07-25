"""ChatRepository (AICD §8, LLD §4). Conversation + message + citation persistence.

Business repository over the frozen chat entities (Phase 2.2). Used by the ChatUseCase to
persist interactions. No AI logic — persistence only.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import ChannelType

from app.infrastructure.persistence.models import (
    ChatSession,
    Citation,
    Message,
)
from app.infrastructure.persistence.repositories.base import BaseRepository


class ChatRepository(BaseRepository[ChatSession]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ChatSession)

    async def get_conversation(
        self, conversation_id: uuid.UUID, user_id: uuid.UUID | None
    ) -> ChatSession | None:
        stmt = select(ChatSession).where(
            ChatSession.id == conversation_id, ChatSession.deleted_at.is_(None)
        )
        if user_id is not None:
            stmt = stmt.where(ChatSession.user_id == user_id)
        return (await self._session.execute(stmt)).scalars().first()

    async def create_conversation(
        self, *, user_id: uuid.UUID, language: str | None, channel: ChannelType = ChannelType.WEB
    ) -> ChatSession:
        conversation = ChatSession(user_id=user_id, language=language, channel=channel)
        self._session.add(conversation)
        await self._session.flush()
        return conversation

    async def list_conversations(
        self, user_id: uuid.UUID, *, limit: int = 50
    ) -> Sequence[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id, ChatSession.deleted_at.is_(None))
            .order_by(ChatSession.created_at.desc())
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def next_sequence(self, conversation_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(Message.sequence), 0)).where(
            Message.chat_session_id == conversation_id
        )
        return int((await self._session.execute(stmt)).scalar_one()) + 1

    def add_message(self, message: Message) -> Message:
        self._session.add(message)
        return message

    async def list_messages(self, conversation_id: uuid.UUID) -> Sequence[Message]:
        stmt = (
            select(Message)
            .where(Message.chat_session_id == conversation_id, Message.deleted_at.is_(None))
            .order_by(Message.sequence)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    def add_citations(self, citations: Sequence[Citation]) -> None:
        self._session.add_all(list(citations))
