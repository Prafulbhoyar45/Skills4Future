"""Chunking framework base (EDD §5 chunking).

Defines the chunk strategy contract and the chunk draft value object. Chunk *drafts* are
in-memory structures produced from normalized content; they carry ordinal + text +
metadata spec and are later persisted as ``Chunk`` rows and (in the AI phase) embedded.

**No embeddings are generated here** — chunking only splits text (EDD §5).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.knowledge.metadata.schemas import ChunkMetadataSpec


@dataclass(frozen=True)
class ChunkDraft:
    """A prepared chunk prior to persistence/embedding (EDD §5)."""

    ordinal: int
    content: str
    metadata: ChunkMetadataSpec = field(default_factory=ChunkMetadataSpec)

    @property
    def size(self) -> int:
        return len(self.content)


@dataclass(frozen=True)
class ChunkingConfig:
    """Chunking parameters (structure only). Tuning is finalized in the AI phase."""

    chunk_size: int = 1000       # characters (fixed strategy)
    overlap: int = 150
    respect_blocks: bool = True  # avoid splitting mid-heading/code where possible


class ChunkStrategy(ABC):
    """Abstract chunking strategy (Strategy pattern — LLD §7)."""

    name: str

    @abstractmethod
    def chunk(
        self,
        text: str,
        *,
        config: ChunkingConfig,
        metadata: ChunkMetadataSpec | None = None,
    ) -> list[ChunkDraft]:
        """Split text into ordered chunk drafts. No embeddings."""
