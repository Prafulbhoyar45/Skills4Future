"""DocumentRepository (LLD §4, EDD E13).

Business repository subclassing the generic ``BaseRepository`` (Phase 2.3) with
document-specific queries. Duplicate detection uses the content-addressed
``storage_ref`` (which encodes the checksum) — no schema change to the frozen model.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import DocumentSourceFormat
from app.infrastructure.persistence.models import Document
from app.infrastructure.persistence.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Document)

    async def find_by_storage_ref(self, storage_ref: str) -> Document | None:
        stmt = select(Document).where(
            Document.storage_ref == storage_ref, Document.deleted_at.is_(None)
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def list_by_format(self, fmt: DocumentSourceFormat) -> Sequence[Document]:
        stmt = select(Document).where(
            Document.source_format == fmt, Document.deleted_at.is_(None)
        )
        return list((await self._session.execute(stmt)).scalars().all())
