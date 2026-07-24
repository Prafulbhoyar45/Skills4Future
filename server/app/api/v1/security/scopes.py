"""Security scopes (AICD §6/§13). Coarse OAuth-style scopes; fine RBAC is server-side."""

from __future__ import annotations

# Scope constants (declared for the OpenAPI security scheme; enforcement is via RBAC).
CHAT = "chat"
KB_READ = "kb:read"
KB_MANAGE = "kb:manage"
ADMIN = "admin"

ALL_SCOPES = frozenset({CHAT, KB_READ, KB_MANAGE, ADMIN})
