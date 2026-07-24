# Administrator Guide

Administrators use the **Knowledge** and **Administration** areas (role-gated).

## Knowledge management
- **Register a document:** Knowledge → Register (title, type, language, role scope, file). The backend
  validates, dedups, stores, and creates a DRAFT version. No embeddings occur at registration.
- **Approval workflow:** Document lookup → version → transition (submit → approve / reject / archive).
  Only APPROVED content becomes retrievable. Every transition is audited.
- **KB versions:** create a new working version; publishing/activation is governed (later step).

## Administration (read-only)
Health, LLM provider status, evaluation status, configuration, feature flags, metrics.

## Governance responsibilities
- Keep the knowledge base current (content-gap report drives expansion).
- Never bypass approval; approved-only content is served (grounded-or-abstain depends on it).
- Feature flags default OFF; change via config, not code.
