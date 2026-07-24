"""Provider abstraction (AIEO §3, NFR-15)."""

from app.ai.providers.adapters import (
    MockEmbeddingProvider,
    MockLLMProvider,
    build_embedding_adapter,
    build_llm_adapter,
)
from app.ai.providers.base import (
    EmbeddingProvider,
    GenerationParams,
    LLMProvider,
    ProviderCapabilities,
    ProviderHealth,
)
from app.ai.providers.registry import (
    ProviderFactory,
    ProviderRegistry,
    ProviderRouter,
    ProviderUnavailableError,
)

__all__ = [
    "LLMProvider",
    "EmbeddingProvider",
    "GenerationParams",
    "ProviderCapabilities",
    "ProviderHealth",
    "ProviderRegistry",
    "ProviderRouter",
    "ProviderFactory",
    "ProviderUnavailableError",
    "MockLLMProvider",
    "MockEmbeddingProvider",
    "build_llm_adapter",
    "build_embedding_adapter",
]
