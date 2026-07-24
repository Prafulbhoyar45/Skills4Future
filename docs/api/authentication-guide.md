# Authentication Guide (AICD §6)

- **Bearer JWT** (primary): `Authorization: Bearer <token>`. Validated (signature/iss/aud/exp)
  by `JWTValidator`; claims → `Principal` (subject, roles, user_id, tenant). HS256 now;
  RS256/OIDC is a seam (OI-6). Secret is **vault-injected** in prod (SIDA §5).
- **API key** (secondary): `X-API-Key` → hashed lookup in `api_keys` (Phase 2.2); roles from
  the owner's `user_roles`.
- **Dependency:** `get_current_principal` (401 on missing/invalid). JWT path is DB-free; the
  API-key path queries the DB.
- **Token issuance** (login/refresh) is a later user-management phase — this phase validates
  tokens. `sign_access_token` is a dev/test helper only.
