"""Storage abstraction (EDD §2 object storage; LLD §18 ports/adapters).

Raw document bytes are stored OUTSIDE the relational database (EDD §2) and referenced
by a ``storage_ref``. This defines the port + value objects; concrete providers are
``LocalStorageProvider`` (dev) and an ``ObjectStorageProvider`` placeholder (S3/GCS).

No upload API here — storage is invoked by the registration service / workers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.knowledge.storage.checksum import sha256_bytes


@dataclass(frozen=True)
class UploadContext:
    """Everything needed to store a document's bytes (no HTTP coupling)."""

    filename: str
    content_type: str
    data: bytes
    owner_id: str | None = None
    source: str | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def size_bytes(self) -> int:
        return len(self.data)

    def checksum(self) -> str:
        return sha256_bytes(self.data)


@dataclass(frozen=True)
class StorageMetadata:
    """Result of a successful store operation."""

    storage_ref: str            # opaque reference used to retrieve the object later
    size_bytes: int
    checksum: str
    content_type: str


@runtime_checkable
class StorageProvider(Protocol):
    """Port for blob storage (EDD §2). Adapters implement this."""

    async def put(self, context: UploadContext) -> StorageMetadata:
        """Persist bytes and return a reference + integrity metadata."""
        ...

    async def get(self, storage_ref: str) -> bytes:
        """Retrieve bytes by reference (used by parsing workers, later)."""
        ...

    async def exists(self, storage_ref: str) -> bool: ...

    async def delete(self, storage_ref: str) -> None:
        """Delete bytes (governed — retention/DSR only)."""
        ...
