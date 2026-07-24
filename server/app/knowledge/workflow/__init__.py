"""Approval workflow engine (EDD §6). Explicit, audited transitions."""

from app.knowledge.workflow.engine import WorkflowEngine
from app.knowledge.workflow.states import (
    ALLOWED_TRANSITIONS,
    WorkflowAction,
    WorkflowTransitionError,
    resolve_target,
)

__all__ = [
    "WorkflowEngine",
    "WorkflowAction",
    "WorkflowTransitionError",
    "ALLOWED_TRANSITIONS",
    "resolve_target",
]
