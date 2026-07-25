# PAT-5 · Rollback Acceptance

**Date:** 2026-07-24 · **Status: ⚠️ PARTIAL** — the mechanism is verified; the KB v4 scenario is not.

## Requirement

Activate **KB v4** → validate → roll back to **v3** → validate. Confirm no mixed vector spaces, no
stale provider, no orphan metadata, no broken citations.

## Why the specified scenario could not be run

**KB v4 does not exist.** Building it requires embedding 131 chunks with a real provider, and no
usable embedding credential exists (PAT-1). Creating a v4 row without vectors would be a fabricated
artefact, not a migration.

| PAT-5 step | Status |
|------------|:------:|
| Activate KB v4 | **NOT VERIFIED** — v4 does not exist |
| Validate on v4 | **NOT VERIFIED** |
| Roll back to v3 | mechanism verified on v1↔v3 (below) |
| Validate after rollback | **NOT VERIFIED** end-to-end (embeddings unavailable) |

## What was verified — the rollback mechanism itself

**Verified by execution and automated test.** Both KB versions share the same embedding space
(`e5f577f324510cd7`), which is the condition under which rollback is a flag flip.

```
rollback preserved     PASS   v3 -> v1 -> v3 within one transaction (v1 retains its 204 vectors)
final state restored   PASS   active=v3, 335 embeddings
```

`tests/migrations/test_single_active_kb_version.py::test_activation_swap_within_one_transaction_still_works`
— passes against live PostgreSQL, and specifically confirms the new C-1 uniqueness constraint did
**not** break the documented atomic cutover.

## Confirmations required by PAT-5

| Confirmation | Status | Evidence |
|--------------|:------:|----------|
| **No mixed vector spaces** | ✅ Verified by execution | Exactly one active version is now enforced by `uq_kb_versions_single_active_per_tenant`; a second activation raises `IntegrityError`. Cross-space activation is additionally refused at startup and by the runtime guard (PAT-4 cases 3, 4) |
| **No stale provider** | ✅ Verified by execution | A process whose configured space differs from the active KB refuses to start (PAT-4 case 3) and refuses per query (case 4). A half-completed rollback is loud, not silent |
| **No orphan metadata** | ✅ Verified by execution | After downgrade → re-upgrade of the space-provenance migration, all 335 embeddings survived and `embedding_space_id` was restored identically (v1 and v3 = `e5f577f324510cd7`; v2, which holds no vectors, correctly stayed NULL rather than being guessed) |
| **No broken citations** | ❌ **NOT VERIFIED** | Citations require a served answer; no answer can be produced without embeddings |

## Limitation of the mechanism test, stated plainly

The v3→v1→v3 swap ran **inside a single transaction**, so no intermediate state was ever committed
and **no process served traffic against the rolled-back version**. The SQL and the constraint
interaction are proven; the operational sequence — commit the swap, restart, confirm readiness
recovers, serve from the previous version — has not been performed.

| Claim | Class |
|-------|-------|
| Single-active-version invariant survives rollback | **Verified by automated test** |
| v1 retains its 204 vectors, v3 its 131 | **Verified by execution** |
| Space metadata survives migration round-trip | **Verified by execution** |
| Cross-space / stale-provider rollback refused | **Verified by execution** |
| KB v4 activation and rollback | **NOT VERIFIED** |
| Post-rollback serving and citations | **NOT VERIFIED** |
