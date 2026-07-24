"""MetadataRepository — chunk metadata rows (LLD §4, EDD E18).

Manages the ``ChunkMetadata`` retrieval-filter rows (role scope, language, dates). This
phase persists them; the AI phase reads them for pre-filtered retrieval (EDD §5).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.models import ChunkMetadata
from app.infrastructure.persistence.repositories.base import BaseRepository


class MetadataRepository(BaseRepository[ChunkMetadata]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ChunkMetadata)

    async def get_for_chunk(self, chunk_id: uuid.UUID) -> ChunkMetadata | None:
        stmt = select(ChunkMetadata).where(ChunkMetadata.chunk_id == chunk_id)
        return (await self._session.execute(stmt)).scalars().first()
