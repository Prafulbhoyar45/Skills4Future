"""Checksum utilities (EDD §13 data integrity).

Deterministic content hashing used for integrity verification and duplicate detection
(EDD §6). SHA-256 over raw bytes; no AI, no external services.
"""

from __future__ import annotations

import hashlib

_CHUNK = 1024 * 1024  # 1 MiB streaming window


def sha256_bytes(data: bytes) -> str:
    """Return the hex SHA-256 of a byte string."""
    return hashlib.sha256(data).hexdigest()


def sha256_stream(chunks: "list[bytes] | tuple[bytes, ...]") -> str:
    """Return the hex SHA-256 over an iterable of byte chunks (memory-bounded)."""
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(chunk)
    return digest.hexdigest()
