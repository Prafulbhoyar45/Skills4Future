# Runbook: Recovery (DR)

- **Trigger:** Data loss / corruption / regional failure (SIDA §12).
- **RPO/RTO:** [TBC OI-3] — ratify before go-live.

## Database
1. Assess: is forward-fix safe? If migration-induced, `alembic downgrade -1` (reversible).
2. Otherwise **PITR** to a pre-incident timestamp (WAL archiving).
3. Validate: schema version, row counts, audit hash-chain integrity, a golden smoke query.

## Regional failover
1. Promote warm standby in the secondary region; repoint DNS/health-based routing.
2. Verify replicated data freshness (RPO); reconcile in-flight work.

## Post-recovery
- Confirm observability restored; **rehearse restore quarterly** (RC-CHECKLIST).
