"""Chunk validation (EDD §5). Structural checks on prepared chunk drafts. No AI."""

from __future__ import annotations

from dataclasses import dataclass

from app.knowledge.chunking.base import ChunkDraft


@dataclass(frozen=True)
class ChunkValidationResult:
    valid: bool
    errors: list[str]


class ChunkValidator:
    """Validates a chunk set before persistence (EDD §5)."""

    def __init__(self, *, max_chunk_size: int = 8000, min_chunk_size: int = 1) -> None:
        self._max = max_chunk_size
        self._min = min_chunk_size

    def validate(self, drafts: list[ChunkDraft]) -> ChunkValidationResult:
        errors: list[str] = []
        if not drafts:
            errors.append("no chunks produced")
        # Ordinals must be contiguous and unique starting at 0.
        ordinals = [d.ordinal for d in drafts]
        if ordinals != list(range(len(drafts))):
            errors.append("chunk ordinals are not contiguous from 0")
        for d in drafts:
            if not d.content.strip():
                errors.append(f"chunk {d.ordinal} is empty")
            if d.size > self._max:
                errors.append(f"chunk {d.ordinal} exceeds max size ({d.size} > {self._max})")
            if d.size < self._min:
                errors.append(f"chunk {d.ordinal} below min size")
        return ChunkValidationResult(valid=not errors, errors=errors)
