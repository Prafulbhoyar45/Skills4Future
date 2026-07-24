# Login Implementation Report

**Date:** 2026-07-22 · **Scope:** complete the missing `POST /api/v1/auth/login` endpoint only.
**Result:** ✅ email/password login works from the browser; Developer Login preserved. arch_check green.

## 1. What was added (minimal; reuses existing services)
| File | Purpose |
|------|---------|
| `app/api/v1/routers/auth.py` | The login endpoint (thin: lookup → verify → mint JWT → return) |
| `app/api/v1/schemas/auth.py` | `LoginRequest` / `LoginResponse` / `LoginUser` contracts |
| `app/security/password.py` | Centralizes the credential hashing the seeder already used (`hash_password` / `verify_password`, constant-time) — reused by both seeder and endpoint |
| `app/api/v1/routers/__init__.py` | Registers `auth.router` alongside existing routers |
| `scripts/init_seed.py` | Uses the shared hasher + the specified default passwords (idempotent) |
| `client/features/auth/LoginForm.tsx` | Renamed dev section → **Developer Login** (kept below); failure toast updated |

**Not changed:** JWT service, RBAC, User schema, existing routers/use-cases. No OAuth, refresh
tokens, registration, forgot-password, email verification, or logout endpoint were added.

## 2. Endpoint behavior — `POST /api/v1/auth/login`
Flow (exactly as specified): find user by email → verify password (existing hasher) → check active →
mint existing JWT (`sign_access_token`) → return.

**Request:** `{ "email": "...", "password": "..." }`
**200 response:**
```json
{ "access_token": "…", "token_type": "Bearer", "expires_in": 3600,
  "user": { "id": "…", "name": "…", "email": "…", "role": "administrator" } }
```
**Failures:** invalid credentials → **401** (`auth.invalid_credentials`); inactive user → **403**
(`auth.inactive`); malformed/missing fields → **422** (Pydantic). Status codes come from the existing
`AppError` → HTTP mapping (AUTHENTICATION→401, AUTHORIZATION→403), not new handling.

## 3. Security
- **Reuses** existing JWT (`sign_access_token`, HS256, iss/aud/exp) and RBAC (roles carried in the JWT
  `roles` claim exactly as before).
- **Password hashing** centralized (PBKDF2-HMAC-SHA256, stdlib) and **shared** by seeder + endpoint.
- **Constant-time** comparison via `hmac.compare_digest`.
- **No enumeration:** unknown email and wrong password both return the same 401; a dummy-hash verify
  runs even when the user is absent (uniform work/timing).
- **Never** returns or logs the password hash; passwords are never logged.

## 4. Frontend
The existing `authService.login` **already** posted to `/auth/login` with `{email,password}` and the
LoginForm already stored the returned token via `setSession` (the same `tokenStorage`/localStorage path
as Developer Login) and redirected to `/chat`. So no wiring change was needed — only:
- Renamed the developer section to **“Developer Login”** (kept **below** the normal login form).
- Updated the failure toast to an invalid-credentials message.

Session lifecycle (all pre-existing, verified): redirect → `router.replace("/chat")`; refresh →
`AuthProvider.hydrate()` restores the token from localStorage; logout → `clear()` removes it and
redirects to `/login` (client-side; no logout endpoint, per scope).
