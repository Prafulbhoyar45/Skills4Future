"""Approval workflow engine (EDD §6 approval workflow, §10 audit).

Executes explicit, audited state transitions on a ``DocumentVersion``. Every transition:
1. Validates legality against the explicit transition table (states.py).
2. Mutates the version's state (+ approval fields on APPROVE).
3. Writes an immutable ``AuditLog`` admin-action record (the "approval record" — EDD §10).
4. Dispatches the relevant knowledge event (AICD §10).

No UI, no HTTP. The engine operates within the caller's Unit of Work (transaction owned
by the caller — LLD §4).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.events import get_dispatcher
from app.infrastructure.persistence.enums import AuditEventType
from app.infrastructure.persistence.models import AuditLog, DocumentVersion
from app.knowledge.events import DocumentApproved, DocumentArchived
from app.knowledge.workflow.states import WorkflowAction, resolve_target
from app.logging import LogChannel, get_logger
from app.logging.context import correlation_id_var

_audit_log = get_logger(LogChannel.AUDIT)


class WorkflowEngine:
    """Executes audited knowledge lifecycle transitions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._dispatcher = get_dispatcher()

    async def transition(
        self,
        version: DocumentVersion,
        action: WorkflowAction,
        *,
        actor_id: uuid.UUID | None = None,
        reason: str | None = None,
    ) -> DocumentVersion:
        current = version.state
        target = resolve_target(current, action)  # raises on illegal transition

        version.state = target
        version.updated_by = actor_id
        if action is WorkflowAction.APPROVE:
            version.approved_at = datetime.now(timezone.utc)

        # Immutable approval/admin-action record (EDD §10) — self-contained snapshot.
        self._session.add(
            AuditLog(
                event_type=AuditEventType.ADMIN_ACTION,
                event=f"knowledge.workflow.{action.value}",
                actor_id=actor_id,
                actor_role=None,
                correlation_id=correlation_id_var.get(),
                payload={
                    "document_id": str(version.document_id),
                    "document_version_id": str(version.id),
                    "from_state": current.value,
                    "to_state": target.value,
                    "reason": reason,
                },
            )
        )
        _audit_log.info(
            "knowledge.workflow.transition",
            extra={
                "event": "knowledge.workflow.transition",
                "action": action.value,
                "from": current.value,
                "to": target.value,
            },
        )

        await self._dispatch_event(version, action)
        return version

    async def _dispatch_event(self, version: DocumentVersion, action: WorkflowAction) -> None:
        if action is WorkflowAction.APPROVE:
            await self._dispatcher.publish(
                DocumentApproved(
                    document_id=str(version.document_id),
                    document_version_id=str(version.id),
                    approved_by=str(version.updated_by) if version.updated_by else None,
                )
            )
        elif action is WorkflowAction.ARCHIVE:
            await self._dispatcher.publish(
                DocumentArchived(
                    document_id=str(version.document_id),
                    document_version_id=str(version.id),
                )
            )
