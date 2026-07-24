# Security Guide & Validation (Step 8)

Verifies the platform's existing security controls in production. Configuration/validation only — no
code changes. Each control has a **validation** you must run and record (pass/fail) before go-live.

| Control | Config / mechanism | Validation |
|---------|-------------------|-----------|
| **RBAC** | Role-scoped retrieval; `role_scopes` on documents (STUDENT/TRAINER/ADMINISTRATOR/STAKEHOLDER) | Query as each role → responses only cite docs in that role's scope; cross-role leakage = fail |
| **JWT** | `S4F_SECURITY_JWT_*` (issuer/audience/alg/TTL); secret vault-injected | Reject unsigned/expired/wrong-audience tokens (401); accept valid; TTL enforced |
| **API keys** | Provider keys `S4F_AI_*_API_KEY` → vault only | No key in image/logs/repo; rotation restarts pods cleanly |
| **Rate limiting** | `S4F_SECURITY_RATE_LIMIT_ENABLED=true`, per-minute+burst, Redis-backed | Exceed limit → 429; confirm counters in Redis (was a placeholder pre-prod — **must be ON** in prod) |
| **CORS** | `S4F_SECURITY_CORS_ALLOW_ORIGINS` = prod frontend only | Disallowed origin blocked; credentials only for allowed origin |
| **CSRF** | `S4F_SECURITY_CSRF_PROTECTION_ENABLED=true` | State-changing routes require token (verify in prod; placeholder pre-prod) |
| **TLS** | Managed cert at ingress; `ENABLE_HSTS=true`; app behind proxy | HTTPS enforced; HSTS header present; HTTP→HTTPS redirect |
| **Secret management** | Managed vault (SIDA §5); only `*.example` committed | Repo scan shows no secrets; `.env` git-ignored; runtime injection verified |
| **Audit logging** | Immutable, hash-chained audit (e.g. `knowledge.version.published`) | Publish/approve/auth events recorded with actor+timestamp; chain verifies |
| **PII/exclusions** | Crawl excludes login/registration/student-data; `S4F_REDACT_PII=true` | Confirm no PII/auth pages in KB (Phase 3.3 rejected 5 form pages); logs redacted |

## Hardening checklist
- Least-privilege DB app role (no runtime DDL); migrations via separate role.
- Object-store SSE + versioning; workload-identity creds (no static keys).
- Network policy: API↔DB/Redis private; only ingress public.
- Dependency/image scanning in CI; SBOM from RC1 maintained.
- Enable rate-limit + CSRF (both shipped disabled as placeholders in earlier phases — **flip on and validate** for production).

## Sign-off
Record each validation's result in the [PRODUCTION-READINESS-REPORT](PRODUCTION-READINESS-REPORT.md).
Any control failing validation is a go-live blocker.
