"""Interaction persistence tests (Phase 2.6). ``@pytest.mark.db`` — skipped without a DB.

Exercises the ChatRepository (conversation + message persistence) reused by the ChatUseCase.
End-to-end chat (orchestrator + populated vector store) is validated in the AI eval harness,
not here — this covers the persistence wiring the API layer adds.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[object]:
    if os.getenv("S4F_RUN_DB_TESTS", "false").lower() != "true":
        pytest.skip("DB tests disabled (set S4F_RUN_DB_TESTS=true)")
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.config import get_settings
    from app.infrastructure.persistence.models import Base

    engine = create_async_engine(get_settings().database.dsn(driver="psycopg"))
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            yield session
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest.mark.db
async def test_chat_repository_persists_conversation_and_messages(db_session) -> None:  # type: ignore[no-untyped-def]
    from app.infrastructure.persistence.enums import MessageRole
    from app.infrastructure.persistence.models import Message
    from app.infrastructure.persistence.repositories.chat import ChatRepository

    repo = ChatRepository(db_session)
    user_id = uuid.uuid4()
    convo = await repo.create_conversation(user_id=user_id, language="en")

    seq = await repo.next_sequence(convo.id)
    repo.add_message(
        Message(chat_session_id=convo.id, sequence=seq, role=MessageRole.USER, content="hi")
    )
    await db_session.flush()

    messages = await repo.list_messages(convo.id)
    assert len(messages) == 1
    convos = await repo.list_conversations(user_id)
    assert len(convos) == 1
