"""Approval workflow states & explicit transition table (EDD §6).

The frozen EDD lifecycle enum ``KnowledgeLifecycleState`` is the source of truth. The
requested workflow verbs (Draft/Review/Approved/Rejected/Archived) map onto it WITHOUT
adding a new DB enum (no schema change):

    Draft     → DRAFT
    Review    → PENDING_APPROVAL
    Approved  → APPROVED
    Rejected  → transition back to DRAFT (decision recorded in audit)
    Archived  → EXPIRED

Every transition is EXPLICIT: only pairs in ``ALLOWED_TRANSITIONS`` are permitted;
anything else raises. This makes the lifecycle auditable and prevents illegal jumps
(e.g. Draft → Approved without review).
"""

from __future__ import annotations

from enum import Enum

from app.infrastructure.persistence.enums import KnowledgeLifecycleState as State


class WorkflowAction(str, Enum):
    SUBMIT_FOR_REVIEW = "submit_for_review"   # DRAFT → PENDING_APPROVAL
    APPROVE = "approve"                        # PENDING_APPROVAL → APPROVED
    REJECT = "reject"                          # PENDING_APPROVAL → DRAFT
    SUPERSEDE = "supersede"                    # APPROVED → SUPERSEDED
    ARCHIVE = "archive"                        # APPROVED|DRAFT → EXPIRED


# Explicit allowed (from_state, action) → to_state.
ALLOWED_TRANSITIONS: dict[tuple[State, WorkflowAction], State] = {
    (State.DRAFT, WorkflowAction.SUBMIT_FOR_REVIEW): State.PENDING_APPROVAL,
    (State.PENDING_APPROVAL, WorkflowAction.APPROVE): State.APPROVED,
    (State.PENDING_APPROVAL, WorkflowAction.REJECT): State.DRAFT,
    (State.APPROVED, WorkflowAction.SUPERSEDE): State.SUPERSEDED,
    (State.APPROVED, WorkflowAction.ARCHIVE): State.EXPIRED,
    (State.DRAFT, WorkflowAction.ARCHIVE): State.EXPIRED,
}


def resolve_target(current: State, action: WorkflowAction) -> State:
    """Return the target state for an action, or raise if the transition is illegal."""
    target = ALLOWED_TRANSITIONS.get((current, action))
    if target is None:
        raise WorkflowTransitionError(
            f"Illegal transition: cannot '{action.value}' from '{current.value}'"
        )
    return target


class WorkflowTransitionError(Exception):
    """Raised on an illegal workflow transition (explicit-transition guarantee)."""
