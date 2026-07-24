# Operations Manual — Production AI Platform v1.0

Day-2 operations for the running platform. Pairs with [MONITORING-GUIDE](MONITORING-GUIDE.md),
[INCIDENT-RESPONSE-GUIDE](INCIDENT-RESPONSE-GUIDE.md), [BACKUP-RESTORE-GUIDE](BACKUP-RESTORE-GUIDE.md).

## 1. Services & responsibilities
| Service | Role | Scale signal |
|---------|------|--------------|
| API + AI Runtime (FastAPI) | serve chat, retrieval, auth; thin API | retrieval p95 latency, RPS |
| PostgreSQL + pgvector | knowledge, vectors, audit, versions | connections, CPU, vector index size |
| Redis | cache + rate-limit | hit rate, memory |
| Object storage | knowledge blobs, backups | bucket size |
| Ingestion CronJob | crawl→publish lifecycle | job duration, docs delta |

## 2. Routine operations
- **Deploy new app version:** migrations Job (`alembic upgrade head`) → rolling API rollout → smoke test `/health/ready` + one grounded query. Roll back the Deployment on probe failure.
- **Refresh knowledge:** see [KNOWLEDGE-OPERATIONS-GUIDE](KNOWLEDGE-OPERATIONS-GUIDE.md) (scheduled/incremental).
- **Rotate secrets:** update vault → restart pods (secrets injected at boot). JWT secret rotation supports overlap via issuer/audience.
- **Scale:** API is stateless → scale horizontally. DB → read replica for retrieval; vector index memory grows with corpus.

## 3. Health & SLOs (targets; measure, don't assume)
| SLO | Target | Source |
|-----|--------|--------|
| API availability | 99.9% | ingress/health |
| Retrieval p95 latency | ≤ 6000 ms (gate-v1) | OTel spans |
| Grounded-or-abstain correctness | gates in §Eval | release_gate |
| Ingestion success | publish gate passes | pipeline logs |

## 4. Routine checks (daily/weekly)
- Daily: error rate, p95 latency, failed logins, pipeline job status, backup success.
- Weekly: vector index size trend, DB bloat/vacuum, provider spend/quota, audit-log integrity spot-check.

## 5. Common tasks
- **Re-publish after content change:** run pipeline; `publish` activates new immutable version, archives prior.
- **Rollback knowledge:** re-publish prior `kb_version_id` (flag flip).
- **Investigate a bad answer:** trace by request id → retrieved chunks + citations + KB version (all logged/audited).

## 6. Escalation
Sev-1 (serving down / wrong-grounding at scale) → on-call + Responsible-AI owner. See Incident Response Guide.
