# Storage Guide (EDD §2)

Raw document bytes live **outside** the relational database (EDD §2), referenced by an
opaque `storage_ref`. `app/knowledge/storage/`.

## Contracts
- `StorageProvider` (Protocol): `put`, `get`, `exists`, `delete`.
- `UploadContext`: filename, content_type, bytes, owner, source, metadata; `checksum()` (SHA-256).
- `StorageMetadata`: `storage_ref`, size, checksum, content_type.

## Providers
- **`LocalStorageProvider`** (dev): content-addressed layout `<root>/<cs[:2]>/<cs>` — identical
  content dedupes; refs are `local://<checksum>` and verifiable. Path via `S4F_KB_LOCAL_STORAGE_PATH`.
- **`ObjectStorageProvider`** (placeholder): S3/GCS/Azure adapter shape; raises `NotImplementedError`
  until the Infrastructure phase (encrypted at rest, private, versioned — SIDA §6).

`build_storage_provider()` selects by `S4F_KB_STORAGE_BACKEND` (`local` | `object`).

## Duplicate detection
Content-addressed refs mean duplicate detection needs no extra column: the registration
service queries `Document.storage_ref == local://<checksum>` (no schema change).
