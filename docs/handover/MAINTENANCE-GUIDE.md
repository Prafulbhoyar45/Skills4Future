# Maintenance Guide

## Routine
- **Dependencies:** Dependabot PRs → CI (arch-check + tests + scans) → merge. Exact-pin production.
- **Content:** expand KB from the content-gap report; re-run the eval gate; new KB version.
- **Prompts:** changes are versioned + reviewed + eval-gated (AIEO §4/§14); never hot-edit.
- **Secrets/keys:** rotate on schedule (SIDA §14); review audit + break-glass.

## Changing behavior safely
- Thresholds/providers/flags are **config**, not code — no deploy for content or tuning.
- Any AI-affecting change traverses the 5-gate pipeline; any architecture change requires an ACR.
- Embedding-model change ⇒ blue/green reindex + golden-set recall gate (EDD §5).

## Verifications to run before every merge
`scripts/arch_check.py` (CI enforced) · server `pytest` · client `npm run check` · `release-gate.yml`.
