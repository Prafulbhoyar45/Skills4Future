# Rollback Checklist (SIDA §8/§12)

Trigger: SLO breach, elevated error/abstention anomaly, failed smoke, security incident.

1. [ ] Freeze promotions; announce in incident channel.
2. [ ] Client: revert Vercel deployment to previous production build (instant).
3. [ ] Server: switch blue/green slot to prior signed image (one action).
4. [ ] Database: prefer forward-fix; if migration is at fault, `alembic downgrade -1` (verified
       reversible) or restore PITR to pre-deploy timestamp (RPO-bounded).
5. [ ] Verify `/health/ready` + a golden smoke query returns grounded/abstain correctly.
6. [ ] Confirm audit + correlation ids intact; no data loss.
7. [ ] Postmortem (blameless); add regression case if a defect shipped.
