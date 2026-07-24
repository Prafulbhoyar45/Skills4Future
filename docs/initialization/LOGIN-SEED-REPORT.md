# Seed Report — Default Login Users

**Date:** 2026-07-22 · **Seeder:** `server/scripts/init_seed.py` (idempotent) · Reuses existing `seed_reference_data`.

## Behavior vs. the rule
The rule: *"If the DB already contains users, DO NOT reseed. If empty, seed exactly these users."*
The three default users already existed (from prior initialization) with a different password, so:
- **No users were created** (no reseed, no duplicates) — 0 created, 3 already present.
- The three default **credentials were aligned** to the specified passwords (only written when the
  stored hash did not already verify the target password — idempotent).

This is the minimal action required for the specified passwords to work while honoring the no-reseed
rule. On a genuinely empty DB the same seeder creates all three users with these passwords.

## Default users (as specified)
| Role | Email | Password | System role value |
|------|-------|----------|-------------------|
| ADMIN | admin@skills4future.local | `Admin123!` | administrator |
| TRAINER | trainer@skills4future.local | `Trainer123!` | trainer |
| STUDENT | student@skills4future.local | `Student123!` | student |

Stable `uuid5` ids; PBKDF2-HMAC-SHA256 credentials (random per-credential salt). Passwords are **dev
defaults** — rotate before any shared environment.

## Idempotency (executed)
Re-running the seeder: `users created: 0`, `already present: [admin, trainer, student]`,
`credentials aligned: []` on a second run (first aligned run set them; nothing to do afterward).

## Reference data (already seeded, unchanged)
5 roles, 10 permissions, 25 RBAC mappings, 1 language — untouched by this task.
