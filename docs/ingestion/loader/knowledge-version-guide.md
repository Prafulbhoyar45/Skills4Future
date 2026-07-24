# Knowledge Version Guide (Phase 3.2)

Each ingestion run creates a new **immutable** `KnowledgeBaseVersion` via the existing
`VersionManager`. Registered documents, their chunks, and embeddings are all tagged with this KB
version. The version is **inactive** during loading; the only mutable field is `is_active`, flipped
at publish (EDD §6). Answers cite the KB version in effect — provenance preserved.

Incremental runs (`incremental.detect_changes`) classify NEW / CHANGED / UNCHANGED / DELETED by
comparing manifest checksums to the prior state. **Only changed content is re-indexed**; unchanged
vectors are never regenerated.
