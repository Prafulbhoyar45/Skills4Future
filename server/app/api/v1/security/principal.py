"""Principal / identity context (AICD §6/§13).

The authenticated caller. Roles come from the validated token/API key; permissions are
resolved from roles via the RBAC map (EDD §8). No business authorization here — only the
identity + its resolved capabilities.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from app.infrastructure.persistence.enums import RoleType
from app.security.rbac import permissions_for


@dataclass(frozen=True)
class Principal:
    """An authenticated identity."""

    subject: str                       # token subject (user id or service id)
    roles: list[RoleType]
    user_id: uuid.UUID | None = None
    tenant_id: uuid.UUID | None = None
    auth_method: str = "jwt"           # "jwt" | "api_key"
    scopes: frozenset[str] = field(default_factory=frozenset)

    @property
    def permissions(self) -> frozenset[str]:
        return permissions_for(self.roles)

    @property
    def primary_role(self) -> RoleType:
        # Highest-privilege role wins for retrieval scope (admin > trainer > support > ...).
        order = [
            RoleType.ADMINISTRATOR,
            RoleType.TRAINER,
            RoleType.SUPPORT_AGENT,
            RoleType.STAKEHOLDER,
            RoleType.STUDENT,
        ]
        for role in order:
            if role in self.roles:
                return role
        return RoleType.STUDENT

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def has_role(self, role: RoleType) -> bool:
        return role in self.roles
