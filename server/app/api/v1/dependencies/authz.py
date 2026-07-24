"""Authorization dependencies (RBAC) — AICD §13, EDD §8.

Route guards that evaluate the principal's resolved permissions/roles. Enforced
server-side on every protected route. Content authorization (role-scoped retrieval) is
applied separately at retrieval time in the AI layer (EDD §5) — this is action-level RBAC.

Policy hooks live here; NO business rules outside the policy layer.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Depends

from app.api.v1.dependencies.auth import get_current_principal
from app.api.v1.security import Principal
from app.exceptions.errors import AuthorizationError
from app.infrastructure.persistence.enums import RoleType
from app.logging import LogChannel, get_logger

_sec_log = get_logger(LogChannel.SECURITY)


def require_permissions(*required: str) -> Callable[..., Coroutine[Any, Any, Principal]]:
    """Guard: principal must hold ALL required permissions."""

    async def _guard(principal: Principal = Depends(get_current_principal)) -> Principal:
        missing = [p for p in required if not principal.has_permission(p)]
        if missing:
            _sec_log.warning(
                "authz.denied",
                extra={"event": "authz.denied", "missing": missing, "subject": principal.subject},
            )
            raise AuthorizationError("Insufficient permissions.", code="auth.forbidden")
        return principal

    return _guard


def require_roles(*roles: RoleType) -> Callable[..., Coroutine[Any, Any, Principal]]:
    """Guard: principal must hold at least one of the given roles."""

    async def _guard(principal: Principal = Depends(get_current_principal)) -> Principal:
        if not any(principal.has_role(r) for r in roles):
            raise AuthorizationError("Role not permitted.", code="auth.forbidden")
        return principal

    return _guard
