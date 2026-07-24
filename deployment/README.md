# deployment/

**Purpose (SIDA §8):** CI/CD pipeline definitions and environment-promotion
configuration. Client and server deploy **independently** (HLD, SIDA §8).

## Structure (populated in later phases)

```
deployment/
├── pipelines/       # Pipeline-as-code beyond CI (release, promotion)
├── environments/    # Per-env deploy config (dev → qa → staging → prod)
└── release/         # Blue/green + canary + rollback definitions (SIDA §8)
```

## Phase discipline

- **Phase 2.1 (now):** **No deployment implemented** (explicitly deferred per the prompt).
  CI workflows that *build and validate* live in `.github/workflows/` and stop short of deploy.
- **Later:** Vercel (client) + Railway/Render (server) per the approved stack, with
  blue/green, canary, and feature-flagged releases.

> Same signed artifact is promoted across environments — build once, deploy many (SIDA §7).
