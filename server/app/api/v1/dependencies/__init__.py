"""API v1 dependencies (LLD §12). Auth, authz, services, pagination."""

from app.api.v1.dependencies.auth import PrincipalDep, get_current_principal
from app.api.v1.dependencies.authz import require_permissions, require_roles
from app.api.v1.dependencies.pagination import PaginationDep, pagination_params
from app.api.v1.dependencies.services import (
    ChatUseCaseDep,
    FeedbackUseCaseDep,
    get_chat_use_case,
    get_feedback_use_case,
    get_orchestrator,
    get_provider_router,
)

__all__ = [
    "ChatUseCaseDep",
    "FeedbackUseCaseDep",
    "PaginationDep",
    "PrincipalDep",
    "get_chat_use_case",
    "get_current_principal",
    "get_feedback_use_case",
    "get_orchestrator",
    "get_provider_router",
    "pagination_params",
    "require_permissions",
    "require_roles",
]
