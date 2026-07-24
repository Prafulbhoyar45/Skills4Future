"""Approval loader (Phase 3.2 §3). Drives the EXISTING ApprovalService.

Transitions the batch's DRAFT document versions through review → approved so only approved
content proceeds. Does not re-implement the workflow (frozen state machine, EDD §6). For an
automated ingestion run this auto-approves; a human-in-the-loop deployment can gate this stage.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import KnowledgeLifecycleState
from app.infrastructure.persistence.models import DocumentVersion
from app.knowledge.approval import ApprovalService


class ApprovalLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._service = ApprovalService(session)

    async def approve_for_version(
        self, kb_version_id: uuid.UUID, *, actor_id: uuid.UUID | None = None
    ) -> int:
        """Submit+approve all DRAFT versions in the given KB version. Returns count approved."""
        stmt = select(DocumentVersion).where(
            DocumentVersion.kb_version_id == kb_version_id,
            DocumentVersion.state == KnowledgeLifecycleState.DRAFT,
        )
        versions = list((await self._session.execute(stmt)).scalars().all())
        for v in versions:
            await self._service.submit_for_review(v, actor_id=actor_id)
            await self._service.approve(v, actor_id=actor_id)
        return len(versions)

    async def count_approved(self, kb_version_id: uuid.UUID) -> int:
        stmt = select(DocumentVersion).where(
            DocumentVersion.kb_version_id == kb_version_id,
            DocumentVersion.state == KnowledgeLifecycleState.APPROVED,
        )
        return len(list((await self._session.execute(stmt)).scalars().all()))


__all__ = ["ApprovalLoader"]
