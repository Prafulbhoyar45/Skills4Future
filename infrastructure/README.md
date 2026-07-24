# infrastructure/

**Purpose (SIDA):** Infrastructure-as-Code and platform manifests — network,
compute, database, cache, queue, secrets, observability. Provider-agnostic modules.

## Structure (populated in the Infrastructure phase)

```
infrastructure/
├── modules/         # Reusable IaC modules (network, db, cache, service, observability)
├── environments/    # dev / qa / staging / prod compositions (SIDA §2, §15)
└── policy/          # Policy-as-code guardrails (no public DB, encryption, tagging) — SIDA §9
```

## Phase discipline

- **Phase 2.1 (now):** placeholder only. **No Terraform / Kubernetes YAML** authored
  (explicitly out of scope for the foundation phase per the prompt and ARB §13).
- Local development infrastructure lives in the root `docker-compose.yml` (SIDA §3).

> IaC stores **references** to secrets only, never secret values (SIDA §5, §9).
