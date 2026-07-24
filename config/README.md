# config/

**Purpose (LLD §9):** environment-layered **non-secret** configuration. Loaded in a
deterministic, last-wins order and validated at startup (fail-fast).

## Structure

```
config/
├── base/       # Defaults shared by all environments
├── dev/        # Development overrides (Ollama default provider, verbose logging)
├── qa/         # QA / integration overrides
├── staging/    # Staging (prod-parity, masked data)
└── prod/       # Production overrides
```

## Loading order (LLD §9.1)

```
1. Typed defaults (in-code, safe fallbacks)
2. config/base
3. config/<env>
4. environment variables (12-Factor overrides)
5. secrets from vault (runtime injection — NEVER stored here)
        ▼
   Validated by typed settings model at startup → fail-fast on invalid/missing
```

## Hard rule

**No secrets in this directory.** Secrets are referenced by name and injected at
runtime from the vault (SIDA §5). Only non-sensitive config lives here.

## Phase discipline

- **Phase 2.1 (now):** structure + base defaults placeholder. The typed settings
  **loader** lives in `server/app/config/` (this phase). Feature-flag foundation is
  defined but flags default OFF (LLD §9, HLD §19).
