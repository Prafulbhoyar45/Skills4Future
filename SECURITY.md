# Security Policy

Security is designed in from the edge inward (HLD §10, SIDA §6). This document
covers the engineering-platform security posture for Phase 2.1 and how to report
vulnerabilities.

## Reporting a vulnerability

- **Do not** open a public issue for security vulnerabilities.
- Email **security@logicrest.ai** _(address to be confirmed — ARB Open Issues Register)_ with:
  - A description of the issue and its impact.
  - Steps to reproduce (proof of concept if available).
  - Affected components/versions.
- You will receive an acknowledgment within a defined SLA _(SLA [TBC] — ARB OI-3)_.
- Please allow coordinated disclosure before any public discussion.

## Supported scope (Phase 2.1)

This phase ships the **engineering platform only** — no runtime business logic,
database, AI, or public API. Security controls established now:

| Control | Implementation | Reference |
|---------|----------------|-----------|
| Secret hygiene | `.env` git-ignored; `.env.example` only; secret scanning in CI & pre-commit | SIDA §5, §7 |
| Dependency security | Pinned deps; SCA scan (pip-audit / npm audit); Dependabot | SIDA §7 |
| Supply chain | Signed commits (recommended); SBOM generation stub; least-privilege CI (OIDC) | SIDA §7 |
| Secure defaults | No secrets in images; non-root containers; read-only where possible | SIDA §6 |
| Branch protection | Required reviews, green CI, no direct pushes to protected branches | SIDA §7 |
| Static analysis | Ruff/mypy (Python), ESLint (TS), CodeQL-ready workflow | SIDA §7 |

## Secrets — hard rules

1. Never commit secrets. The `.gitignore` and `gitleaks` pre-commit hook enforce this.
2. Local development uses `.env` files (ignored). Real secrets never leave the vault.
3. CI/CD authenticates to cloud via **OIDC short-lived tokens** — no static keys (SIDA §5).
4. Production secrets come from the managed secrets manager only (SIDA §5).

## What is intentionally NOT here yet

Per phase discipline (ARB §13), the following are implemented in later phases and
are therefore out of scope for Phase 2.1 security review:

- Authentication / JWT / session handling (AICD §6) — Phase for Backend.
- RBAC & retrieval scoping (EDD §8) — Phase for AI/DB.
- Prompt-injection & AI guardrails (AIEO §9) — Phase for AI Layer.
- WAF / DDoS / network zones (SIDA §4, §6) — Infrastructure phase.

## Compliance alignment (design-level)

Aligns with OWASP ASVS/Top 10, OWASP LLM Top 10, NIST CSF, NIST AI RMF (per SIDA §6
and ARB §9). This is architectural alignment, not certification.
