# Go-Live Checklist — Production AI Platform v1.0

Gate to production traffic. Every item must be checked and recorded (owner + timestamp). Do not route
production traffic until all **blocking** items pass. No item may be marked pass from estimation —
only from executed verification.

## A. Infrastructure (Step 1–2) — blocking
- [ ] PostgreSQL 16 + pgvector provisioned; HA + PITR on
- [ ] `alembic upgrade head` applied; HNSW index present
- [ ] Redis (TLS) reachable; object storage bucket (versioned/SSE) ready
- [ ] Embedding + LLM providers configured; **embedding dim == `S4F_DB_EMBEDDING_DIMENSION` (1536 or OI-8-ratified)**
- [ ] Dependencies verified (sqlalchemy/psycopg/pgvector/alembic/provider SDK import OK)
- [ ] Secrets in vault; no secrets in repo/image/logs; `.env` git-ignored

## B. Knowledge pipeline & publication (Step 3–4) — blocking
- [ ] `crawl→register→approve→embed→index→verify→publish` completed
- [ ] KB v1.0 `is_active=true`; all prior versions archived
- [ ] Counts recorded: documents=16, chunks≈190, embeddings==chunks==vectors, **orphans=0/0**, dim=1536

## C. Serving verification (Step 5) — blocking
- [ ] `/health` + `/health/ready` green
- [ ] Grounded answer with citation returned (e.g. eligibility → /faqs)
- [ ] Abstention on unanswerable query (no fabricated facts)
- [ ] Role-scoped retrieval verified (no cross-role leakage)
- [ ] Multilingual retrieval verified (answer + citations preserved)

## D. Evaluation gates (Step 6) — blocking
- [ ] `golden-s4f-v1` authored + bound to real KB v1.0 doc_ids
- [ ] `release_gate` PASS on golden; regression PASS; **metrics recorded verbatim**

## E. Security (Step 8) — blocking
- [ ] RBAC, JWT, rate-limit (ON), CORS, CSRF (ON), TLS/HSTS, audit logging all validated
- [ ] No PII/auth pages in KB; PII redaction on

## F. Operations & DR (Step 7,9,10) — blocking
- [ ] Dashboards + alerts live (serving, grounding, ingestion, infra)
- [ ] Backups running; DR drills passed (DB restore, vector rebuild, publication rollback, checkpoint recovery)
- [ ] Scheduled crawl CronJob registered; approval workflow requires human approver

## G. Governance (from RC1) — blocking if open
- [ ] OI-3 thresholds ratified by Responsible-AI Board
- [ ] OI-8 embedding dimension confirmed
- [ ] Outstanding governance blockers (minors/privacy, provider DPAs) dispositioned

## Sign-off
- [ ] Engineering / SRE / Security / Responsible-AI / Product owners signed
Approver: __________  Date: __________  Result: **GO / NO-GO**
