# Runbook: Operations Guide

## Daily
- Watch dashboards: availability, p95 latency, **abstention-rate** (quality signal), cost/tokens,
  provider health, error budget.
- Triage escalations + content-gap report (unanswered questions → KB expansion).

## Releases
- All changes traverse the **release gate** (arch-check → eval → server/client tests → security).
- AI-affecting changes additionally pass the 5-gate AI pipeline (AIEO §14) before promotion.
- Blue/green + canary; rollback via ROLLBACK-CHECKLIST.

## Routine
- Rotate secrets/keys on schedule (SIDA §14); review audit logs + break-glass use.
- Dependency updates via Dependabot PRs through CI.
- Expand golden dataset from confirmed content-gaps; re-run eval gate.

## Config
- Feature flags default OFF; thresholds/providers config-driven (no code deploy for content).
