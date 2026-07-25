# Final Enterprise Certification

**Date:** 2026-07-24 · **Board:** Enterprise Release Board · Deployment Qualification gate.

---

# ⚠️ **READY WITH CONDITIONS**

Certification is **not** upgraded to ENTERPRISE CERTIFIED.

---

## Applying the certification rule

> *"If deployment succeeds twice from a clean Linux server with only `git clone` +
> `docker compose up -d` then upgrade certification to ENTERPRISE CERTIFIED. Otherwise
> READY WITH CONDITIONS."*

Deployment **did not succeed once**, so it cannot have succeeded twice. The rule resolves to
**READY WITH CONDITIONS**, and I apply it without discretion.

## What the qualification proved

Three previously **NOT VERIFIED** claims now have execution evidence — and one of them was the
outstanding blocker from the last cycle:

| Claim | Evidence |
|-------|----------|
| **bge-m3 becomes available automatically; end users install nothing** | `ollama-init`: `pulling 1.2 GB … success … bge-m3 ready`, `Exited (0)`; `ollama list` shows `bge-m3:latest` in-container |
| Both application images build from source on a clean environment | `skills4future-client:latest` 1.86 GB, `skills4future-server:latest` 688 MB |
| Health-check gating works | `ollama` healthy **only after** the model was pulled; `server` waited on db + cache + ollama `service_healthy` |

Four of six services reached healthy on a fully clean environment (all images deleted, all volumes
destroyed). Network, volumes and dependency ordering all behaved correctly.

## What blocked qualification

| ID | Finding | Severity |
|----|---------|:--------:|
| **D-1** | No `alembic upgrade head` anywhere in the compose flow or image → **0 tables** on a clean volume | BLOCKING |
| **D-2** | No KB bootstrap; `.knowledge-store` git-ignored with **0 tracked files** → a clone cannot reconstitute the knowledge base | BLOCKING |
| **D-3** | Backend refuses to start without a generation credential — `.env.example` has 0 credential lines | **INHERENT** |
| **D-4** | Client host port `3000` hard-bound, no override → fails on any host already using 3000 | MINOR |
| **D-5** | Recovery runbook's `docker cp` step is shell-fragile; a restore can appear to run and restore nothing | MEDIUM |

## The finding that matters most

**The certification rule's premise is unachievable for this platform, by design.**

The backend calls a paid generation API. A working credential cannot be committed to a repository —
`.env.example` correctly contains none, and boot validation correctly refuses to start without one:

```
BootValidationError: generation provider 'grok' has no API credential configured
ERROR:    Application startup failed. Exiting.
```

That is not a deployment defect. It is the security control working. **Any enterprise platform
depending on a commercial LLM would fail this rule as written**, including a perfectly engineered
one. The honest minimum is:

```bash
git clone <repo> && cd skills4future-chat-agent
cp server/.env.example server/.env
echo "GROK_API_KEY=<your key>" >> server/.env     # unavoidable
docker compose --profile app up -d
```

**Recommendation:** amend the criterion to *"`git clone` + supply provider credentials +
`docker compose up -d`"*. Under that criterion, closing D-1 and D-2 would make the platform
qualifiable — and both are tractable.

## Why I did not implement all the fixes

The brief permits fixing deployment defects. I fixed none, and the reason is substantive for D-2:

* **D-1** is a straightforward deployment fix (an init service running `alembic upgrade head`, gated
  on `db: service_healthy`).
* **D-2 is a governance decision, not an engineering one.** Closing it means choosing between
  committing a ~4 MB KB seed dump, committing the deliberately-ignored `.knowledge-store`, or
  accepting an empty KB plus an operator-run ingestion step. Each changes where the knowledge base's
  source of truth and provenance live — precisely what ADR-015/016 exist to protect. Making that
  choice silently, badged as "a deployment fix", would be a data-governance decision taken under
  cover of a packaging change. It belongs to this Board.
* **D-3** cannot be fixed without committing a secret.

## Cumulative certification position

| Gate | Status |
|------|:------:|
| Architecture, RAG, LangGraph, retrieval, prompting | ✅ frozen, verified |
| Embedding Space Contract v2 (self-hosted) | ✅ verified by execution |
| KB v4 migration (content checksum identical) | ✅ verified |
| Live end-to-end EN/HI/GU (host Ollama) | ✅ 12/13 answered, 6 citations each |
| Concurrency 1→100 with real bge-m3 | ✅ 0% errors |
| Negative validation | ✅ 11/11, 0 unsafe |
| Rollback v4→v3→v4 | ✅ 9/9 |
| Benchmark isolation | ✅ verified |
| Observability, secret hygiene | ✅ 0 secrets logged |
| **Deployment Qualification** | ❌ **NOT QUALIFIED** |
| **Disaster recovery from total data loss** | ✅ **verified by real incident** (34 tables, both spaces, serving again) |

## Conditions to reach ENTERPRISE CERTIFIED

1. **Close D-1** — run migrations as part of deployment. *(P0, straightforward)*
2. **Decide and implement D-2** — Board chooses the KB bootstrap mechanism. *(P0, governance decision)*
3. **Amend the qualification criterion** to permit operator-supplied credentials. *(P0, unblocks D-3)*
4. **Close D-4** — make the client host port configurable. *(P2)*
5. **Correct D-5** in the recovery runbook; add an automated, off-host backup schedule. *(P1 — currently the KB's **only** recovery path is a manual dump)*
6. **Re-run qualification twice**, then re-convene.

---

## Would I approve production deployment?

## **NO**

Evidence only:

1. **A clean deployment produces an empty database.** `0 tables`; `relation "kb_versions" does not
   exist`. The platform cannot answer anything after a clean install.
2. **The backend does not complete startup on a clean install** — no credential, by correct design.
   Deployment therefore requires an undocumented manual step.
3. **The knowledge base is recoverable only from a database backup**, and no automated backup exists.
   Recovery succeeded during this exercise solely because I took a manual dump first. Had I not,
   KB v4 would have been permanently lost.

Point 3 is the one I would put my name to as the reason. Everything else on this platform is well
built — self-hosted embeddings, immutable KB versioning, a runtime guard that refuses cross-space
serving, rollback proven 9/9, zero secrets in logs. But a production system whose only recovery path
is a manual, unscheduled, single-copy, host-local dump is one operator mistake away from losing its
knowledge base irrecoverably.

**What I would approve once conditions 1, 2, 3 and 5 are met:** production deployment. The
application is ready; the packaging and the backup regime are not.
