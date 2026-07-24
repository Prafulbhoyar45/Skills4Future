"""Conversation / interaction routers (AICD §4.3). Thin — read persisted conversations."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import SessionDep
from app.api.v1.dependencies import require_permissions
from app.api.v1.schemas.conversations import ConversationSchema, MessageSchema
from app.api.v1.security import Principal
from app.exceptions.errors import AuthorizationError
from app.infrastructure.persistence.repositories.chat import ChatRepository

router = APIRouter(prefix="/conversations", tags=["chat"])


@router.get(
    "",
    response_model=list[ConversationSchema],
    operation_id="listConversations",
    summary="List my conversations",
)
async def list_conversations(
    session: SessionDep,
    principal: Annotated[Principal, Depends(require_permissions("chat.ask"))],
) -> list[ConversationSchema]:
    if principal.user_id is None:
        return []
    convos = await ChatRepository(session).list_conversations(principal.user_id)
    return [
        ConversationSchema(
            id=c.id,
            title=c.title,
            language=c.language,
            status=c.status.value,
            created_at=c.created_at,
        )
        for c in convos
    ]


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageSchema],
    operation_id="listConversationMessages",
    summary="List messages in a conversation",
)
async def list_messages(
    conversation_id: uuid.UUID,
    session: SessionDep,
    principal: Annotated[Principal, Depends(require_permissions("chat.ask"))],
) -> list[MessageSchema]:
    repo = ChatRepository(session)
    conversation = await repo.get_conversation(conversation_id, principal.user_id)
    if conversation is None:
        raise AuthorizationError("Conversation not accessible.", code="auth.forbidden")
    messages = await repo.list_messages(conversation_id)
    return [
        MessageSchema(
            id=m.id,
            role=m.role.value,
            content=m.content,
            sequence=m.sequence,
            outcome=m.outcome.value if m.outcome else None,
            confidence=m.confidence,
            created_at=m.created_at,
        )
        for m in messages
    ]
