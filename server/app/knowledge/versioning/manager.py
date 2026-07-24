"""Knowledge version manager (EDD §6 versioning).

Creates immutable, monotonically-numbered KB versions and per-document versions, tracks
changes via the immutable audit log, and records rollback *metadata*. **Publishing**
(making a KB version active/retrievable) is intentionally NOT implemented here — it is
finalized alongside the AI phase (per the phase spec "No publishing workflow yet").

Immutability: a ``KnowledgeBaseVersion`` is never mutated after creation except for the
``is_active`` flag flipped during publishing (a later phase). This manager only creates
and records.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.events import get_dispatcher
from app.infrastructure.persistence.enums import AuditEventType, KnowledgeLifecycleState
from app.infrastructure.persistence.models import (
    AuditLog,
    DocumentVersion,
    KnowledgeBaseVersion,
)
from app.knowledge.events import DocumentVersionCreated, KnowledgeVersionCreated
from app.knowledge.repositories import KnowledgeRepository
from app.logging.context import correlation_id_var


class VersionManager:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._kb_repo = KnowledgeRepository(session)
        self._dispatcher = get_dispatcher()

    async def create_kb_version(self, *, notes: str | None = None) -> KnowledgeBaseVersion:
        """Create a new immutable KB version (inactive until published — later phase)."""
        number = await self._kb_repo.next_version_number()
        version = KnowledgeBaseVersion(version_number=number, is_active=False, notes=notes)
        self._session.add(version)
        await self._session.flush()
        await self._track("knowledge.version.created", {"kb_version_number": number})
        await self._dispatcher.publish(
            KnowledgeVersionCreated(kb_version_id=str(version.id), version_number=number)
        )
        return version

    async def create_document_version(
        self, *, document_id: uuid.UUID, kb_version_id: uuid.UUID
    ) -> DocumentVersion:
        """Create a DRAFT document version within a KB version (EDD §6)."""
        version = DocumentVersion(
            document_id=document_id,
            kb_version_id=kb_version_id,
            state=KnowledgeLifecycleState.DRAFT,
        )
        self._session.add(version)
        await self._session.flush()
        await self._dispatcher.publish(
            DocumentVersionCreated(
                document_id=str(document_id),
                document_version_id=str(version.id),
                kb_version_id=str(kb_version_id),
                state=version.state.value,
            )
        )
        return version

    async def prepare_rollback(
        self, *, target_kb_version_id: uuid.UUID, reason: str | None = None
    ) -> None:
        """Record rollback METADATA only (EDD §6). Does NOT activate/publish.

        The actual reactivation (publishing) is a later phase; here we create the audit
        trail so rollback intent is governed and traceable.
        """
        await self._track(
            "knowledge.version.rollback_prepared",
            {"target_kb_version_id": str(target_kb_version_id), "reason": reason},
        )

    async def _track(self, event: str, payload: dict) -> None:
        """Change tracking via the immutable audit log (EDD §10)."""
        self._session.add(
            AuditLog(
                event_type=AuditEventType.ADMIN_ACTION,
                event=event,
                correlation_id=correlation_id_var.get(),
                payload=payload,
            )
        )
