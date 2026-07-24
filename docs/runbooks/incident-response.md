# Runbook: Incident Response

- **Trigger:** SEV1/2 alert — availability, latency SLO breach, security event, quality anomaly
  (abstention-rate spike / faithfulness drop).
- **Severity:** SEV1 (outage / data risk) · SEV2 (degraded) · SEV3 (minor).
- **Owner:** On-call SRE (+ Security for security events; + AI for quality anomalies).

## Steps
1. Acknowledge alert; open incident channel; assign IC.
2. Assess blast radius via dashboards + correlation-id traces (client→server→AI→DB).
3. Contain: for AI quality anomalies, prefer **feature-flag kill-switch** / rollback over patching.
4. Mitigate per the specific runbook (provider outage / DB failover / rollback).
5. Verify recovery: `/health/ready` + golden smoke query (grounded/abstain correct).
6. Communicate status; close; **blameless postmortem** within 48h; add a regression case if a
   defect shipped (AIEO §6).

## Escalation
Security → CISO; privacy/minors → DPO; provider/contract → Program Lead.
