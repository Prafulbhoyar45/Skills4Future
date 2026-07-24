"""Approval workflow engine (EDD §6). Explicit, audited transitions."""

from app.knowledge.workflow.engine import WorkflowEngine
from app.knowledge.workflow.states import (
    ALLOWED_TRANSITIONS,
    WorkflowAction,
    WorkflowTransitionError,
    resolve_target,
)

__all__ = [
    "ALLOWED_TRANSITIONS",
    "WorkflowAction",
    "WorkflowEngine",
    "WorkflowTransitionError",
    "resolve_target",
]
