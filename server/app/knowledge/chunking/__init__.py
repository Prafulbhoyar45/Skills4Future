"""Chunking framework (EDD §5). Framework + strategies. No embeddings."""

from app.knowledge.chunking.base import ChunkDraft, ChunkingConfig, ChunkStrategy
from app.knowledge.chunking.strategies import (
    FixedSizeChunkStrategy,
    RecursiveChunkStrategy,
    SemanticChunkStrategy,
)
from app.knowledge.chunking.validation import ChunkValidationResult, ChunkValidator


class ChunkStrategyRegistry:
    """Registry of chunk strategies (Strategy selection by name — LLD §7)."""

    def __init__(self) -> None:
        self._strategies: dict[str, ChunkStrategy] = {}

    def register(self, strategy: ChunkStrategy) -> None:
        self._strategies[strategy.name] = strategy

    def get(self, name: str) -> ChunkStrategy:
        if name not in self._strategies:
            raise KeyError(f"No chunk strategy '{name}'")
        return self._strategies[name]

    @property
    def names(self) -> list[str]:
        return list(self._strategies)


def build_default_chunk_registry() -> ChunkStrategyRegistry:
    """Register the fixed strategy (working) + semantic/recursive placeholders."""
    registry = ChunkStrategyRegistry()
    registry.register(FixedSizeChunkStrategy())
    registry.register(SemanticChunkStrategy())
    registry.register(RecursiveChunkStrategy())
    return registry


__all__ = [
    "ChunkStrategy",
    "ChunkDraft",
    "ChunkingConfig",
    "FixedSizeChunkStrategy",
    "SemanticChunkStrategy",
    "RecursiveChunkStrategy",
    "ChunkValidator",
    "ChunkValidationResult",
    "ChunkStrategyRegistry",
    "build_default_chunk_registry",
]
