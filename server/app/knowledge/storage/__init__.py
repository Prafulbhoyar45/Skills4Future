"""Document storage abstraction (EDD §2). Interfaces + local/object providers."""

from app.knowledge.storage.base import (
    StorageMetadata,
    StorageProvider,
    UploadContext,
)
from app.knowledge.storage.checksum import sha256_bytes, sha256_stream
from app.knowledge.storage.local import LocalStorageProvider
from app.knowledge.storage.object_storage import ObjectStorageProvider


def build_storage_provider() -> StorageProvider:
    """Factory selecting the provider from settings (LLD §12)."""
    from app.config import get_settings

    kb = get_settings().knowledge
    if kb.storage_backend == "object":
        return ObjectStorageProvider(kb.object_storage_bucket)
    return LocalStorageProvider(kb.local_storage_path)


__all__ = [
    "LocalStorageProvider",
    "ObjectStorageProvider",
    "StorageMetadata",
    "StorageProvider",
    "UploadContext",
    "build_storage_provider",
    "sha256_bytes",
    "sha256_stream",
]
