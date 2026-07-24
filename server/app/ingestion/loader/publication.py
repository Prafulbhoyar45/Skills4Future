"""Knowledge publication (Phase 3.2 §8). Activates an immutable KB version; archives the prior.

Gated: publishes ONLY when all documents are approved, embeddings generated, and vectors verified
with no failures. Mutates only the ``is_active`` flag (the single mutable field on an otherwise
immutable KnowledgeBaseVersion — EDD §6); it never rewrites content. The AI Runtime retrieves the
newly-active version with no code changes.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import AuditEventType
from app.infrastructure.persistence.models import AuditLog
from app.ingestion.loader.verification import VerificationReport
from app.knowledge.repositories import KnowledgeRepository
from app.logging.context import correlation_id_var


class PublicationBlocked(Exception):  # noqa: N818 - public raised name; renaming breaks callers
    """Raised when publication preconditions are not met."""


class PublicationLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._kb = KnowledgeRepository(session)

    async def publish(
        self,
        kb_version_id: uuid.UUID,
        *,
        verification: VerificationReport,
        approved_documents: int,
        total_documents: int,
    ) -> None:
        if not verification.ok:
            raise PublicationBlocked(f"verification failed: {verification.issues}")
        if total_documents and approved_documents < total_documents:
            raise PublicationBlocked(
                f"not all documents approved ({approved_documents}/{total_documents})"
            )
        if verification.chunks == 0 or verification.embeddings == 0:
            raise PublicationBlocked("no chunks/embeddings to publish")

        versions = await self._kb.list_versions()
        archived = 0
        for v in versions:
            was_active = v.is_active
            v.is_active = v.id == kb_version_id  # activate target, archive all others
            if was_active and v.id != kb_version_id:
                archived += 1

        self._session.add(
            AuditLog(
                event_type=AuditEventType.ADMIN_ACTION,
                event="knowledge.version.published",
                correlation_id=correlation_id_var.get(),
                payload={
                    "kb_version_id": str(kb_version_id),
                    "documents": total_documents,
                    "chunks": verification.chunks,
                    "embeddings": verification.embeddings,
                    "archived_previous": archived,
                },
            )
        )


__all__ = ["PublicationBlocked", "PublicationLoader"]
