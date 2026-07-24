# Known Issues — Login Endpoint

Honest notes on the login implementation. Scope was strictly "only login."

1. **"Existing password hashing" did not exist as a shared module.** The context listed password
   hashing as already-present, but it lived inline in the init seeder (introduced during Gemini
   initialization). It has been **centralized** to `app/security/password.py` and is now shared by the
   seeder and the login endpoint — the same PBKDF2 format, no new hashing scheme. If a different
   canonical hasher is later adopted, both callers switch in one place.

2. **Default credentials were re-aligned, not reseeded.** The three default users pre-existed with a
   prior password; their credentials were updated to the specified `Admin123!/Trainer123!/Student123!`
   (idempotent, only when not already matching). No users were created or duplicated. See Seed Report.

3. **Email validation is regex-based, not `EmailStr`.** `email-validator` is not a project dependency,
   so the request uses a lightweight `^[^@\s]+@[^@\s]+\.[^@\s]+$` check (422 on malformed). Adding
   `pydantic[email]` would give RFC-grade validation but was avoided to not add a dependency.

4. **Role in the response is the canonical system value.** `user.role` returns e.g. `administrator`
   (the `RoleType` value used by the JWT `roles` claim and RBAC), not the label `ADMIN`. This keeps the
   response consistent with the token and authorization; the frontend already reads roles from the JWT.
   First role is returned if a user somehow had multiple.

5. **Logout has no endpoint (by design/scope).** Logout is client-side (`clear()` + redirect) — correct
   for stateless JWTs and within the "only login" scope. The pre-existing `authService.logout()` POST to
   `/auth/logout` is not used by the Sign-out action and is harmless (the button calls `clear()` directly).

6. **Token lifetime / refresh unchanged.** Access token TTL is the existing
   `S4F_SECURITY_ACCESS_TOKEN_TTL_SECONDS` (3600s). No refresh tokens were added (out of scope); after
   expiry the app's 401 handler redirects to `/login`.

7. **Default passwords are dev-grade.** `Admin123!`-style passwords and the dev JWT secret are for
   local use. Rotate credentials and inject a real JWT secret from the vault before any shared/prod use.
