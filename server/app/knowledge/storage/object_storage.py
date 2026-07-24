"""Object storage provider PLACEHOLDER (S3/GCS/Azure Blob) — EDD §2, SIDA §6.

Declares the production adapter's shape without a cloud SDK dependency. The concrete
implementation (encrypted at rest, private bucket, versioned) is wired in the
Infrastructure phase. Methods raise ``NotImplementedError`` so accidental use fails
loudly rather than silently.
"""

from __future__ import annotations

from app.knowledge.storage.base import StorageMetadata, UploadContext


class ObjectStorageProvider:
    """Placeholder cloud object-storage adapter (not implemented in Phase 2.4)."""

    def __init__(self, bucket: str) -> None:
        self._bucket = bucket

    async def put(self, context: UploadContext) -> StorageMetadata:  # noqa: ARG002
        raise NotImplementedError("ObjectStorageProvider is wired in the Infrastructure phase")

    async def get(self, storage_ref: str) -> bytes:  # noqa: ARG002
        raise NotImplementedError

    async def exists(self, storage_ref: str) -> bool:  # noqa: ARG002
        raise NotImplementedError

    async def delete(self, storage_ref: str) -> None:  # noqa: ARG002
        raise NotImplementedError
