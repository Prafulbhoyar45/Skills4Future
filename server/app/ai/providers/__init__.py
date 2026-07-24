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
    "EmbeddingProvider",
    "GenerationParams",
    "LLMProvider",
    "MockEmbeddingProvider",
    "MockLLMProvider",
    "ProviderCapabilities",
    "ProviderFactory",
    "ProviderHealth",
    "ProviderRegistry",
    "ProviderRouter",
    "ProviderUnavailableError",
    "build_embedding_adapter",
    "build_llm_adapter",
]
