# tests/ (cross-cutting)

**Purpose:** end-to-end, integration, and **contract** test suites that span tiers
(client ↔ server ↔ data). Per-layer unit tests live inside `server/tests/` and
`client/` co-located tests.

## Structure (populated in later phases)

```
tests/
├── e2e/          # Full user-journey tests (Playwright) — Integration/Testing phase
├── integration/  # Cross-service integration tests
└── contract/     # Consumer-driven contract tests vs. shared-contracts (AICD §16)
```

## Phase discipline

- **Phase 2.1 (now):** placeholder. A minimal foundation smoke test lives in
  `server/tests/` so CI has something green to run.
- **Later:** streaming (SSE) tests, AI contract tests against the golden eval set
  (AICD §16, AIEO §6) gate CI.
