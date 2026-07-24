# Authorization Guide (RBAC — AICD §13, EDD §8)

- **Action-level RBAC:** `require_permissions("chat.ask", ...)` and `require_roles(...)` route
  guards. Permissions are resolved from roles via `app/security/rbac.py` (the in-code mirror of
  the seeded `role_permissions`; DB is the source of truth, this is the hot-path resolver).
- **Content authorization** (role-scoped retrieval) is enforced separately in the AI layer at
  retrieval time (metadata pre-filter before ANN — EDD §5) — NOT in routers.
- Enforced **server-side** on every protected route; denials are logged on the security channel.
- No business rules outside the policy/guard layer.
