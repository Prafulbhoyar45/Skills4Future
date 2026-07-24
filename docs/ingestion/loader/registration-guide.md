# Registration Guide (Phase 3.2 §1-2)

`ManifestReader` reads `document_manifest.json` + each `content.md`/`metadata.json`, validates
**checksums** (normalized_checksum == sha256(content.md)), **paths**, **required metadata**, and
**connector version** — rejecting invalid bundles rather than proceeding.

`RegistrationLoader` maps each entry to an `UploadContext` (content.md bytes, `text/markdown`) +
`DocumentMetadata` (title, source=TEXT, role scope, language) and calls the **existing**
`DocumentRegistrationService`, which validates, computes checksum, **content-addressed dedups**,
stores bytes, and creates a DRAFT `DocumentVersion`. **Idempotent**: an unchanged re-run returns
`duplicate` and is skipped. Ownership/source/category/language/checksum are recorded by the service.
No registration/storage/dedup logic is re-implemented.
