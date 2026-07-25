# C-2 · Runtime Embedding-Space Guard Validation

**Date:** 2026-07-24 · **Status: CLOSED** · Verified by automated tests.

## The blocker

The audit found the runtime guard at **44% coverage** with `check()` — the cache load, the mismatch
comparison and the `raise` — entirely uncovered. No test referenced `EmbeddingSpaceGuard`. The
component that prevents cross-space serving had only ever been demonstrated on its happy path; the
rejection path, its entire reason for existing, had never executed.

## Coverage

| | Before | After |
|---|:------:|:-----:|
| `app/ai/embeddings/space_guard.py` | **44%** (28 of 55 statements missed) | **98%** (1 missed) |
| Uncovered | `53-54, 57-62, 70-77, 87-114, 121` | `121` (module-level accessor) |
| Tests referencing the guard | **0** | **11** |

## Rejection paths — every one exercised

`tests/ai/test_embedding_space_guard.py` — **11 passed**.

| # | Rejection cause | Test | Result |
|---|-----------------|------|:------:|
| 1 | Wrong **provider** (`openai` vs `gemini`) | `test_rejects_wrong_provider` | raises |
| 2 | Wrong **model** (`text-embedding-3-small` vs `gemini-embedding-001`) | `test_rejects_wrong_model` | raises |
| 3 | Wrong **dimension** (1024 vs 1536) | `test_rejects_wrong_dimension` | raises |
| 4 | Wrong **distance metric** (L2 vs cosine) | `test_rejects_wrong_distance_metric` | raises |
| 5 | Wrong **normalization** (none vs L2) | `test_rejects_wrong_normalization` | raises |
| 6 | **Missing space metadata** (indeterminate KB) | `test_rejects_missing_space_metadata` | raises |
| 7 | **Multiple active KB attempt** | covered structurally by C-1 — the database now rejects the write, so the guard can never observe the state | `IntegrityError` |
| 8 | Error message names both spaces | `test_rejection_message_names_both_spaces` | asserted |

Case 7 deserves the explicit note: it is no longer a *guard* concern. C-1 makes the two-active state
impossible to commit, so the correct place to prove it is the database constraint test, not a guard
unit test. Testing it at the guard would assert behaviour for a state that can no longer exist.

## Acceptance paths — where the guard must NOT reject

Equally important, because an over-eager guard converts a healthy system into an outage:

| Condition | Expected | Test |
|-----------|----------|------|
| Identical space | pass, return runtime space | `test_accepts_identical_space` |
| **No active KB version** | pass through — retrieval resolves the version itself and abstains safely | `test_passes_through_when_no_active_kb` |
| **Database unreachable** | pass through with a logged warning — a transient blip must not become a hard 500 | `test_database_failure_does_not_become_a_hard_error` |

## Cache behaviour

`test_cache_is_used_within_ttl` asserts the guard queries the database **once** across three
consecutive checks within the TTL, and that `invalidate()` forces a refresh. This pins the claim
that steady-state cost is zero database work — previously asserted in documentation but unmeasured.

## Residual gaps, stated plainly

| Gap | Class |
|-----|-------|
| Guard behaviour under an **actual live mismatch in a running service** (not a unit fixture) | **NOT VERIFIED** — requires a second embedding space, which requires KB v4, which requires C-3 |
| Readiness `_embedding_space_problem` mismatch path | **NOT VERIFIED** — still uncovered; the guard and startup paths now carry the enforcement |
| Line 121 (`get_embedding_space_guard` accessor) | Not covered; a one-line singleton returner |

The first is the honest one: every rejection is proven at unit level against a real
`ActiveKnowledgeBase`, but no process has ever refused a request because of a genuine cross-space
production state. That state cannot be manufactured without a second embedding space.

## Verification classification

| Claim | Class |
|-------|-------|
| All six rejection causes raise | **Verified by automated tests** |
| Guard does not reject on no-KB / DB failure | **Verified by automated tests** |
| TTL cache avoids per-request queries | **Verified by automated tests** |
| Multiple-active-KB state unreachable | **Verified by execution** (C-1) |
| Live production mismatch refusal | **NOT VERIFIED** |
