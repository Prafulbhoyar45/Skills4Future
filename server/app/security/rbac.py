"""RBAC permission map (EDD §8, SRS §9).

The in-code authoritative mirror of the seeded Role→Permission map (Phase 2.4 seeds). Used
by the authorization dependency to resolve a principal's permissions from its roles without a
DB round-trip on the hot path. The DB (``role_permissions``) remains the source of truth;
this mirror is kept in sync and can be swapped for a DB-backed ``PermissionEvaluator`` behind
the same interface (data-driven RBAC — EDD §8). No business rules here — only the mapping.
"""

from __future__ import annotations

from app.infrastructure.persistence.enums import RoleType

# Permission codes (mirror knowledge/seeds/reference_data.py — single conceptual source).
PERMISSIONS = frozenset(
    {
        "chat.ask",
        "chat.rate",
        "escalation.create",
        "escalation.handle",
        "kb.read",
        "kb.manage",
        "users.manage",
        "analytics.view_detailed",
        "analytics.view_aggregate",
        "config.manage",
    }
)

_ADMIN = PERMISSIONS  # administrators have all permissions

ROLE_PERMISSIONS: dict[RoleType, frozenset[str]] = {
    RoleType.STUDENT: frozenset({"chat.ask", "chat.rate", "escalation.create", "kb.read"}),
    RoleType.TRAINER: frozenset(
        {"chat.ask", "chat.rate", "escalation.create", "kb.read", "analytics.view_aggregate"}
    ),
    RoleType.ADMINISTRATOR: _ADMIN,
    RoleType.STAKEHOLDER: frozenset({"chat.ask", "chat.rate", "analytics.view_aggregate"}),
    RoleType.SUPPORT_AGENT: frozenset({"chat.ask", "kb.read", "escalation.handle"}),
}


def permissions_for(roles: list[RoleType]) -> frozenset[str]:
    """Union of permissions across a principal's roles."""
    result: set[str] = set()
    for role in roles:
        result |= ROLE_PERMISSIONS.get(role, frozenset())
    return frozenset(result)
