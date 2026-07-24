"""Workflow state-machine tests (Phase 2.4, DB-free).

Validates the EXPLICIT transition table (EDD §6) — legal transitions succeed, illegal
ones raise. This is the core governance guarantee: no illegal lifecycle jumps.
"""

from __future__ import annotations

import pytest

from app.infrastructure.persistence.enums import KnowledgeLifecycleState as State
from app.knowledge.workflow import WorkflowAction, WorkflowTransitionError, resolve_target


@pytest.mark.unit
def test_legal_transitions() -> None:
    assert resolve_target(State.DRAFT, WorkflowAction.SUBMIT_FOR_REVIEW) is State.PENDING_APPROVAL
    assert resolve_target(State.PENDING_APPROVAL, WorkflowAction.APPROVE) is State.APPROVED
    assert resolve_target(State.PENDING_APPROVAL, WorkflowAction.REJECT) is State.DRAFT
    assert resolve_target(State.APPROVED, WorkflowAction.SUPERSEDE) is State.SUPERSEDED
    assert resolve_target(State.APPROVED, WorkflowAction.ARCHIVE) is State.EXPIRED


@pytest.mark.unit
def test_illegal_transition_raises() -> None:
    # Cannot approve straight from draft (must go through review).
    with pytest.raises(WorkflowTransitionError):
        resolve_target(State.DRAFT, WorkflowAction.APPROVE)
    # Cannot supersede a draft.
    with pytest.raises(WorkflowTransitionError):
        resolve_target(State.DRAFT, WorkflowAction.SUPERSEDE)


@pytest.mark.unit
def test_review_maps_to_pending_approval() -> None:
    # 'Review' (spec) is the frozen PENDING_APPROVAL state — no new DB enum introduced.
    assert resolve_target(State.DRAFT, WorkflowAction.SUBMIT_FOR_REVIEW) is State.PENDING_APPROVAL
