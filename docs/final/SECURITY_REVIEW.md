# Security Review

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

## Overall: **5.0 / 10** — strong application security, unsafe supply chain

## CRITICAL

### S-1 Vulnerable Python dependencies (9 packages)
```
pyjwt 2.10.1        PYSEC-2026-176              -> 2.12.1
starlette 0.41.3    PYSEC-2026-161, -248, -249, -1941, -1942, -2280, -2281
langgraph / langgraph-checkpoint / langgraph-sdk / langchain-core / langsmith / pytest / pip
```
`pyjwt` signs and validates **every** access token; `starlette` terminates **every** HTTP request.
**Priority P0 · Effort 1–3 days.**

### S-2 Frontend: 1 critical + 2 high (production dependencies)
`npm audit --omit=dev` → `3 vulnerabilities (2 high, 1 critical)`; remediation requires
`next@15.5.21` (outside the current range). **Priority P0 · Effort 2–4 days.**

## HIGH / MEDIUM

| ID | Finding | Evidence | Recommendation |
|----|---------|----------|----------------|
| S-3 | Indirect prompt injection unmitigated | RC3 screens the user query only; retrieved content defended solely by prompt delimiting | screen retrieved chunks; treat sources as untrusted |
| S-4 | DB password default ungated in production | `settings.py:86` `"s4f_local_dev"`; the fail-fast validator covers only `jwt_secret` | extend the production validator to all credentials |
| S-5 | HS256 symmetric JWT | `jwt_algorithm = "HS256"`; RS256/OIDC documented as an unimplemented seam | move to asymmetric keys for multi-service trust |

## Verified controls (PASS)

| Control | Evidence |
|---------|----------|
| No hardcoded secrets | `S105` triage: 5 hits, **all false positives or guarded local defaults**; 0 secrets across 944 tracked files |
| Password storage | PBKDF2-SHA256 @ **240,000** iterations + constant-time dummy-hash comparison |
| Production secret hygiene | fail-fast validator rejects the dev JWT default and <32-char secrets (6 tests) |
| Runtime prompt-injection enforcement | blocked **pre-retrieval**; live: `refused / unsafe / 0 citations`; audit event records rule + severity but **not** raw user text |
| AuthZ | RBAC enforced across API modules; role-aware UI restored |
| Input validation | Pydantic `extra="forbid"` on API schemas |
| Transport/headers | security-headers + body-limit middleware |
| Secret exclusion from VCS | `.env`, `.venv`, `node_modules` ignored; verified at commit time |

## OWASP Top 10 (2021) posture
A01 Broken Access Control — RBAC + server-authoritative checks ✅ · A02 Cryptographic Failures —
PBKDF2 strong; HS256 acceptable but symmetric ⚠ · A03 Injection — SQLAlchemy parameterised; prompt
injection enforced for queries, **not** for retrieved content ⚠ · A05 Security Misconfiguration —
JWT guarded, **DB credential not** ⚠ · **A06 Vulnerable & Outdated Components — FAILING (S-1, S-2)** ❌ ·
A07 Identification & Auth — PBKDF2 + JWT + timing-safe compare ✅ · A09 Logging Failures — structured
logs with correlation ids, but **no alerting** ⚠ · A10 SSRF — no user-controlled outbound fetch in the
request path ✅.
