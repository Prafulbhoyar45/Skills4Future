"""Approval service (EDD §6). Thin façade over the workflow engine.

Exposes the approval verbs with clear intent, delegating the audited transitions to
:class:`WorkflowEngine`. Keeps callers (workers/later use-cases) from touching the raw
transition table. No UI, no HTTP.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.models import DocumentVersion
from app.knowledge.workflow import WorkflowAction, WorkflowEngine


class ApprovalService:
    def __init__(self, session: AsyncSession) -> None:
        self._engine = WorkflowEngine(session)

    async def submit_for_review(
        self, version: DocumentVersion, *, actor_id: uuid.UUID | None = None
    ) -> DocumentVersion:
        return await self._engine.transition(
            version, WorkflowAction.SUBMIT_FOR_REVIEW, actor_id=actor_id
        )

    async def approve(
        self, version: DocumentVersion, *, actor_id: uuid.UUID | None = None
    ) -> DocumentVersion:
        return await self._engine.transition(version, WorkflowAction.APPROVE, actor_id=actor_id)

    async def reject(
        self,
        version: DocumentVersion,
        *,
        actor_id: uuid.UUID | None = None,
        reason: str | None = None,
    ) -> DocumentVersion:
        return await self._engine.transition(
            version, WorkflowAction.REJECT, actor_id=actor_id, reason=reason
        )

    async def archive(
        self, version: DocumentVersion, *, actor_id: uuid.UUID | None = None
    ) -> DocumentVersion:
        return await self._engine.transition(version, WorkflowAction.ARCHIVE, actor_id=actor_id)
