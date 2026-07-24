# Secrets Management Architecture

Implements SIDA §5 (Identity & Access Management) and §6 (Secrets/Vault) at the
engineering-platform level. **Secrets are never exposed in the repository.**

## Principles (SIDA §5)

1. **No secrets in code, config files, images, or logs.** Enforced by `.gitignore`,
   `gitleaks` (pre-commit + CI), and central log redaction (LLD §10).
2. **Least privilege** — every identity/service account is minimally scoped.
3. **Short-lived credentials** — CI/CD authenticates to cloud via **OIDC**, not static keys.
4. **Rotation** — provider keys, DB creds, and signing keys rotate on schedule and
   on compromise; envelope encryption allows rotation without re-encrypting data.

## Secret domains & sources

| Domain | Local Dev | CI/CD | Production |
|--------|-----------|-------|------------|
| App/provider keys | `.env` (git-ignored), dummy/Ollama | GitHub **Encrypted Secrets** / OIDC | Managed **Secrets Manager / Vault** |
| DB credentials | docker-compose service defaults (non-prod) | ephemeral test creds | Vault, rotated |
| Signing keys (JWT) | local dev key (throwaway) | test key | Vault (KMS-backed) |
| Cloud access | — | **OIDC federation** (no static keys) | Workload identity |

> Local dev values are **non-sensitive** by construction (throwaway, local-only).
> Real secrets never leave the vault (SIDA §5).

## Loading model (LLD §9.1)

```
defaults  →  config/<env>  →  environment variables  →  vault-injected env (runtime)
                                                          ▲
                                          Secrets are injected as env vars at
                                          container start; the app reads them via
                                          typed Settings — it never calls the vault
                                          directly in Phase 2.1.
```

## Access control

- Vault access is role-scoped; humans use SSO + MFA (SIDA §5).
- **Break-glass** accounts are sealed, MFA-hardened, alerted-on-use, and audited.
- Secret access is logged (security channel, LLD §10) — audited on cadence (SIDA §14).

## Rotation policy

| Secret | Rotation cadence | Mechanism |
|--------|------------------|-----------|
| LLM provider keys | Per provider policy / on compromise | Vault rotation + Provider Router reload |
| DB credentials | Scheduled | Vault dynamic creds where supported |
| JWT signing keys | Scheduled + reuse-detection triggers | KMS envelope, key id in JWT header |
| TLS certificates | Auto-renew before expiry | Managed certificates (SIDA §6) |

## Phase 2.1 scope

Establishes the **model, conventions, and guardrails** (git-ignore, secret scanning,
`.env.example` with no real secrets). Live vault integration and rotation automation
are implemented in the Infrastructure/Backend phases per SIDA §5.

## Verification

- `gitleaks` runs in pre-commit and CI; a leaked secret fails the pipeline.
- `.env` is never committed (`.gitignore` + `.gitattributes`).
- CI uses repository/organization encrypted secrets and OIDC only.
