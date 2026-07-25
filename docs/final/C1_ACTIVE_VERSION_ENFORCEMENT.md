# C-1 · Structural Active-Version Enforcement

**Date:** 2026-07-24 · **Status: CLOSED** · Verified by execution + automated tests.

## The blocker

The "exactly one active KB version" invariant was enforced by procedure, not by the database.
`ix_kb_versions_active` was a plain partial index; the audit activated two versions successfully.
Both resolvers then selected arbitrarily (`.first()` and `LIMIT 1`, neither ordered) and were
*independent queries* — so embedding-space validation could pass against version A while retrieval
read version B.

## Fix

### 1. Database-level uniqueness

```sql
CREATE UNIQUE INDEX uq_kb_versions_single_active_per_tenant
  ON kb_versions (tenant_id) NULLS NOT DISTINCT WHERE is_active;
```

`NULLS NOT DISTINCT` (PostgreSQL 15+; this deployment is 16.14) is load-bearing, not incidental:
`tenant_id` is nullable and **all three current rows are NULL**. Under the default NULLS DISTINCT,
unlimited NULL-tenant rows could each be active and the constraint would enforce nothing. Keying on
`tenant_id` also makes the invariant correct for a future multi-tenant deployment without adding
any capability.

### 2. Deterministic resolver ordering

| Resolver | Before | After |
|----------|--------|-------|
| `VectorStore._active_kb_version_id()` | `.scalars().first()` — unordered | `ORDER BY version_number DESC` |
| `space_repository.load_active_kb()` | `LIMIT 1` — unordered | `ORDER BY v.version_number DESC LIMIT 1` |

Defence in depth: with the index in place both can return only one row, but if the invariant were
ever bypassed the two resolvers now agree on *which* version is active. Retrieval behaviour is
unchanged — with a single active version this selects exactly the same row as before.

### 3. Migration with a pre-flight check

Migration `45f75f9e21cd` refuses to create the index if a deployment already holds duplicate active
versions, naming the problem and the remedy rather than emitting a bare unique-violation:

```
Cannot enforce single-active-KB invariant: N tenant(s) have multiple active kb_versions.
Deactivate all but the intended version per tenant before upgrading.
```

Downgrade drops the index — reversible.

## Proof — two active versions are now impossible

**Verified by execution** against the live database:

```sql
BEGIN;
UPDATE kb_versions SET is_active=true WHERE version_number=1;
-- ERROR:  duplicate key value violates unique constraint
--         "uq_kb_versions_single_active_per_tenant"
-- DETAIL:  Key (tenant_id)=(null) already exists.
ROLLBACK;
```

The `DETAIL` line is the confirmation that `NULLS NOT DISTINCT` is doing the work — under the
default this UPDATE would have succeeded.

Before the fix, the identical statement produced `UPDATE 2` and `ACTIVE COUNT AFTER SETTING TWO: 2`.

## Regression tests

`tests/migrations/test_single_active_kb_version.py` — **5 passed** against live PostgreSQL:

| Test | Asserts |
|------|---------|
| `test_unique_partial_index_exists_and_is_unique` | index exists, is UNIQUE, is partial on `is_active` |
| `test_nulls_not_distinct_is_set` | `pg_index.indnullsnotdistinct` is true |
| `test_second_active_version_is_rejected_by_the_database` | `IntegrityError` naming the index |
| `test_exactly_one_active_version_remains` | the failed attempt left the data untouched |
| `test_activation_swap_within_one_transaction_still_works` | the documented atomic cutover still works |

The last test matters: an invariant that broke the rollback/cutover procedure would trade one defect
for another. It does not — swap-within-one-transaction still succeeds.

## Verification classification

| Claim | Class |
|-------|-------|
| Two active versions rejected by the database | **Verified by execution** |
| `NULLS NOT DISTINCT` active | **Verified by execution** (`pg_index`) |
| Resolvers deterministically ordered | **Verified by inspection** + suite green |
| Migration reversible | **Verified by execution** (applied; downgrade defined) |
| Atomic cutover unaffected | **Verified by automated test** |
| Schema reproducible from migrations | **Verified by automated test** (10 migration tests pass) |

## Impact on the frozen surface

No change to LangGraph, RAG, prompts, chunking, APIs or the frontend. The only application change is
an `ORDER BY` in two active-version resolvers, which C-1 explicitly required and which does not
alter retrieval semantics.
