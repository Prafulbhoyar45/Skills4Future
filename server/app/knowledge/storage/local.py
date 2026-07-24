"""Local filesystem storage provider (dev/test). Implements ``StorageProvider``.

Content-addressed layout: bytes are stored under ``<root>/<checksum[:2]>/<checksum>`` so
identical content dedupes naturally and the ref is verifiable. Production uses the
object-storage adapter (encrypted at rest — SIDA §6); this is for local development.
"""

from __future__ import annotations

from pathlib import Path

from app.knowledge.storage.base import StorageMetadata, UploadContext


class LocalStorageProvider:
    """Filesystem-backed blob store for local development."""

    def __init__(self, root_path: str) -> None:
        self._root = Path(root_path)

    def _path_for(self, checksum: str) -> Path:
        return self._root / checksum[:2] / checksum

    async def put(self, context: UploadContext) -> StorageMetadata:
        checksum = context.checksum()
        target = self._path_for(checksum)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():  # content-addressed → idempotent write
            target.write_bytes(context.data)
        return StorageMetadata(
            storage_ref=f"local://{checksum}",
            size_bytes=context.size_bytes,
            checksum=checksum,
            content_type=context.content_type,
        )

    async def get(self, storage_ref: str) -> bytes:
        checksum = storage_ref.removeprefix("local://")
        return self._path_for(checksum).read_bytes()

    async def exists(self, storage_ref: str) -> bool:
        checksum = storage_ref.removeprefix("local://")
        return self._path_for(checksum).exists()

    async def delete(self, storage_ref: str) -> None:
        checksum = storage_ref.removeprefix("local://")
        path = self._path_for(checksum)
        if path.exists():
            path.unlink()
