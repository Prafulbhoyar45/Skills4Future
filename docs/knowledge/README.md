# Knowledge Management Guide (Phase 2.4)

A governed, versioned knowledge repository — the **content system of record** the AI
Layer (Phase 2.5) will embed and retrieve from. Built on the Phase 2.2 persistence
models and the Phase 2.3 framework. Lives in `server/app/knowledge/` (a bounded context).

**No AI here:** no embeddings, vector search, retriever, LangGraph, prompts, LLM calls,
chat, or upload endpoints.

## Module map (`app/knowledge/`)

| Subpackage | Purpose |
|------------|---------|
| `storage/` | Blob storage abstraction + local/object providers + checksum |
| `documents/` | Document registration service |
| `parsers/` | Parser framework + normalization (text/HTML real; PDF/DOCX placeholders) |
| `chunking/` | Chunking framework (fixed working; semantic/recursive placeholders) — no embeddings |
| `metadata/` | Metadata value objects (document/chunk/classification/language/retention…) |
| `validation/` | Deterministic validators (size/type/checksum/integrity/metadata/schema/duplicate) |
| `versioning/` | Immutable KB/document versions + change tracking + rollback metadata |
| `workflow/` | Explicit, audited approval state machine |
| `approval/` | Approval service façade over the workflow engine |
| `repositories/` | Business repositories (Document/Version/Knowledge/Chunk/Metadata) |
| `workers/` | Knowledge workers (registration/validation/version; parsing/normalization placeholders) |
| `events/` | Knowledge domain events |
| `policies/` | Governance policies (supported types, size limits, precedence placeholder) |

## Lifecycle (maps to frozen EDD enum — no new DB enum)

```
DRAFT ──submit_for_review──▶ PENDING_APPROVAL ──approve──▶ APPROVED ──supersede──▶ SUPERSEDED
  ▲                              │ reject                     │ archive
  └──────────────────────────────┘                            ▼
                                                            EXPIRED (archived)
```
Requested verbs → frozen states: Review = `PENDING_APPROVAL`, Rejected = audited return
to `DRAFT`, Archived = `EXPIRED`. Every transition is explicit and audited (EDD §6/§10).

## Guides
- [Storage](storage-guide.md) · [Parsers](parser-guide.md) · [Chunking](chunking-guide.md)
- [Versioning](versioning-guide.md) · [Approval Workflow](approval-workflow-guide.md) · [Metadata](metadata-guide.md)

## Invariants preserved
- **Immutable versions** (KB versions never mutated except the publish flag — a later phase).
- **Auditable**: registration, transitions, and version changes write immutable `AuditLog` records.
- **No new tables**: reuses Phase 2.2 entities; approval records are `AuditLog` admin-actions.
