# Runbooks

Operational procedures (SIDA §12, §14). This directory establishes the **structure**
in Phase 2.1; concrete runbooks are authored as the corresponding capabilities ship.

## Structure

```
runbooks/
├── README.md                 (this file)
├── _template.md              standard runbook shape
├── local-development.md      ✅ Phase 2.1 — start/stop local platform
└── (later phases)
    ├── incident-response.md      (SIDA §14)
    ├── database-failover.md      (SIDA §12)
    ├── provider-outage.md        (LLM fallback — AIEO §3)
    ├── region-failover.md        (SIDA §12)
    ├── key-compromise.md         (SIDA §5, §14)
    └── restore-validation.md     (SIDA §12 — restore rehearsals)
```

## Runbook standard

Every runbook uses [`_template.md`](_template.md): trigger, severity, pre-checks,
step-by-step actions, verification, rollback, escalation contacts.
