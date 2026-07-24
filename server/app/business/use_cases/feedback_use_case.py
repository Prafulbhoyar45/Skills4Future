"""Feedback use-case (LLD §4, FR-4.4). Persists a rating on an assistant message."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.security import Principal
from app.infrastructure.persistence.enums import FeedbackRating
from app.infrastructure.persistence.models import Feedback


class FeedbackUseCase:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record(
        self, principal: Principal, *, message_id: uuid.UUID, rating: str, comment: str | None
    ) -> None:
        self._session.add(
            Feedback(
                message_id=message_id,
                user_id=principal.user_id or uuid.uuid4(),
                rating=FeedbackRating(rating),
                comment=comment,
            )
        )
        await self._session.commit()
