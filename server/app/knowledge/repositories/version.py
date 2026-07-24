"""DocumentVersionRepository (LLD §4, EDD E15)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import KnowledgeLifecycleState
from app.infrastructure.persistence.models import DocumentVersion
from app.infrastructure.persistence.repositories.base import BaseRepository


class DocumentVersionRepository(BaseRepository[DocumentVersion]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, DocumentVersion)

    async def list_by_document(self, document_id: uuid.UUID) -> Sequence[DocumentVersion]:
        stmt = select(DocumentVersion).where(DocumentVersion.document_id == document_id)
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_by_document_and_kb_version(
        self, document_id: uuid.UUID, kb_version_id: uuid.UUID
    ) -> DocumentVersion | None:
        stmt = select(DocumentVersion).where(
            DocumentVersion.document_id == document_id,
            DocumentVersion.kb_version_id == kb_version_id,
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def list_by_state(self, state: KnowledgeLifecycleState) -> Sequence[DocumentVersion]:
        stmt = select(DocumentVersion).where(DocumentVersion.state == state)
        return list((await self._session.execute(stmt)).scalars().all())
