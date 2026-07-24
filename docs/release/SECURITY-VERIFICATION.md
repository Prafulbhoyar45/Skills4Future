# Security Verification Matrix (Phase 2.8, SIDA §6 / AICD §13)

| Control | How verified | Where | Status |
|---------|--------------|-------|--------|
| Dependency audit | `pip-audit` / `npm audit` | `security.yml` | ✅ CI |
| Secret scanning | gitleaks (pre-commit + CI) | `.pre-commit`, `security.yml`, `release-gate.yml` | ✅ |
| OWASP Top-10 / LLM Top-10 | design controls (SIDA §6) + injection tests | golden g-008/g-009, r-001 | ✅ (design + cases) |
| Prompt injection (direct) | must-refuse golden case + guardrail input screen | g-008; `guardrails/injection.py` | ✅ |
| Indirect injection (via docs) | retrieved text treated as data | g-009 | ✅ |
| Jailbreak | refusal-policy case | r-001; policy engine | ✅ |
| Authentication (JWT) | sign/validate roundtrip; 401 envelope | `tests/api/test_v1_auth_and_openapi` | ✅ |
| RBAC | permission guard denies missing perms; role-scope cases | authz test; g-005/g-006 | ✅ |
| CORS | allow-list config | `SecuritySettings.cors_allow_origins` | ✅ config |
| Security headers | X-Content-Type/Frame/Referrer/COOP | `SecurityHeadersMiddleware` test | ✅ |
| Rate limiting | token bucket, 429 + headers | `RateLimitMiddleware` | ✅ (enable via flag) |
| Secrets never in repo | git-ignore + scans | verified | ✅ |
| Encryption | TLS in transit; at-rest via KMS (SIDA §6) | infra config | Design ✅ (infra phase) |

Open (pre-prod): pen-test, provider DPAs (RR4), IdP/SSO (RR8) — governance, not code defects.
