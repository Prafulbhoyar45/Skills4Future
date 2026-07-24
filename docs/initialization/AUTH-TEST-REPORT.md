# Authentication Test Report

**Date:** 2026-07-22 · **Endpoint:** `POST http://localhost:8000/api/v1/auth/login` · All executed live.

## Login matrix
| Case | Input | Expected | Actual |
|------|-------|----------|--------|
| Admin login | admin@skills4future.local / Admin123! | 200 + token + user | ✅ 200, role `administrator`, expires_in 3600 |
| Trainer login | trainer@skills4future.local / Trainer123! | 200 | ✅ 200 |
| Student login | student@skills4future.local / Student123! | 200 | ✅ 200 |
| Wrong password | admin@… / WRONG | 401 | ✅ 401 `auth.invalid_credentials` |
| Unknown email | nobody@… | 401 (no enumeration) | ✅ 401 (identical to wrong-password) |
| Missing password | {email only} | 422 | ✅ 422 |
| Malformed email | not-an-email | 422 | ✅ 422 |
| Inactive user | student (is_active=false) | 403 | ✅ 403 `auth.inactive` (reactivated → 200) |

## Downstream verification (login-issued JWT)
| Check | Result |
|-------|--------|
| JWT generation | ✅ token minted by existing `sign_access_token` (Bearer, exp 1h) |
| JWT works | ✅ student login token → `POST /chat` = 200 (grounded answer) |
| RBAC allow | ✅ admin token → `GET /admin/config` = 200 |
| RBAC deny | ✅ student token → `GET /admin/config` = 403 |

## Browser flow
| Check | Result |
|-------|--------|
| CORS from frontend origin | ✅ `POST /auth/login` from `http://localhost:3001` → 200, `access-control-allow-origin` present |
| Store JWT (same as Developer Login) | ✅ `setSession` → `tokenStorage.set` → localStorage |
| Redirect | ✅ success → `router.replace("/chat")` |
| Refresh page | ✅ `AuthProvider.hydrate()` restores session from localStorage |
| Logout | ✅ `clear()` removes token + redirect to `/login` (client-side) |
| Developer Login preserved | ✅ renamed, kept below the email/password form |

**Result: all VERIFY items pass.** Full browser email/password login is operational end-to-end
(login → JWT → chat → RBAC), with the Developer Login option intact.
