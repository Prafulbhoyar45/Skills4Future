# Versioning Guide (EDD §6)

`app/knowledge/versioning/`. Immutable, monotonically-numbered KB versions and
per-document versions, with change tracking via the immutable audit log.

## `VersionManager`
- `create_kb_version(notes)` → new `KnowledgeBaseVersion` (next number, **inactive**);
  dispatches `KnowledgeVersionCreated`.
- `create_document_version(document_id, kb_version_id)` → DRAFT `DocumentVersion`;
  dispatches `DocumentVersionCreated`.
- `prepare_rollback(target_kb_version_id, reason)` → records rollback **metadata** to the
  audit log. Does **not** activate/publish.

## Immutability (EDD §6)
A `KnowledgeBaseVersion` is never mutated after creation except the `is_active` flag,
which is flipped during **publishing** — and **publishing is a later phase** (per the
Phase 2.4 spec "No publishing workflow yet"). Answers will cite the exact version in effect.

## Change tracking
All create/rollback actions write immutable `AuditLog` admin-action records (EDD §10) with
the correlation id, so version history is fully traceable.
