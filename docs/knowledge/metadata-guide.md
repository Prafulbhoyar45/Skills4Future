# Metadata Guide (EDD §5/§6)

`app/knowledge/metadata/`. Typed **domain value objects** carrying/validating metadata
through the pipeline — distinct from the ORM models (clean architecture: domain decoupled
from persistence).

## Value objects
| Object | Contents |
|--------|----------|
| `DocumentMetadata` | title + source + classification + language + curriculum + retention |
| `SourceMetadata` | source_format, source_authority (precedence — FR-2.8 [TBC OI-5]), origin_reference |
| `ClassificationMetadata` | `role_scopes` (audience), topic, tags |
| `LanguageMetadata` | language code, translation_of ([lang set TBC OI-1]) |
| `CurriculumMetadata` | program/module/cohort (Skills4Future-specific [TBC]) |
| `RetentionMetadata` | effective/expiry dates, retention_policy ([periods TBC OI-10]) |
| `VersionMetadata` | kb_version_number, change_summary |
| `ApprovalMetadata` | state + approver + approved_at |
| `ChunkMetadataSpec` | **retrieval filter surface**: role_scopes, language, effective/expiry, topic, tags |

## Where metadata is persisted
- Document-level: `Document` columns (title, format, authority, storage_ref, tags).
- Chunk-level: `ChunkMetadata` rows (the pre-filter surface the AI phase reads — EDD §5).
- Approval/lifecycle: `DocumentVersion.state` + `AuditLog` records.

Role scope / language are applied at the chunk level (EDD §5); this phase prepares the
structures and carries them on `ChunkMetadataSpec` — **no retrieval uses them yet**.
