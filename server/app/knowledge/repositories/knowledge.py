"""KnowledgeRepository — KB version management (LLD §4, EDD E14)."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.models import KnowledgeBaseVersion
from app.infrastructure.persistence.repositories.base import BaseRepository


class KnowledgeRepository(BaseRepository[KnowledgeBaseVersion]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, KnowledgeBaseVersion)

    async def get_active(self) -> KnowledgeBaseVersion | None:
        stmt = select(KnowledgeBaseVersion).where(KnowledgeBaseVersion.is_active.is_(True))
        return (await self._session.execute(stmt)).scalars().first()

    async def next_version_number(self) -> int:
        stmt = select(func.coalesce(func.max(KnowledgeBaseVersion.version_number), 0))
        current = int((await self._session.execute(stmt)).scalar_one())
        return current + 1

    async def list_versions(self) -> Sequence[KnowledgeBaseVersion]:
        stmt = select(KnowledgeBaseVersion).order_by(KnowledgeBaseVersion.version_number.desc())
        return list((await self._session.execute(stmt)).scalars().all())
