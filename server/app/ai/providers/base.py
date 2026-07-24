"""Provider abstraction ports (AICD §7, AIEO §3, NFR-15).

The stable internal ports that isolate the entire AI runtime from vendor SDKs. Concrete
adapters (Gemini/OpenAI/Claude/Ollama) implement these; nothing above this layer imports a
vendor SDK. No provider-specific business logic — only normalization to these contracts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from app.ai.contracts import Completion
from app.infrastructure.persistence.enums import ProviderCapability, ProviderType


@dataclass(frozen=True)
class ProviderCapabilities:
    """What a provider/model can do (routing metadata — AIEO §3)."""

    provider: ProviderType
    capabilities: frozenset[ProviderCapability]
    languages: frozenset[str] | None = None      # None = unrestricted
    max_context_tokens: int | None = None

    def supports(self, capability: ProviderCapability) -> bool:
        return capability in self.capabilities


@dataclass(frozen=True)
class ProviderHealth:
    """Health snapshot for circuit-breaking / routing (AIEO §3, SIDA §11)."""

    provider: ProviderType
    healthy: bool
    detail: str | None = None


@dataclass(frozen=True)
class GenerationParams:
    """Provider-independent generation parameters."""

    model: str
    temperature: float = 0.0                     # deterministic default (grounded answers)
    max_output_tokens: int | None = None
    system: str | None = None


@runtime_checkable
class LLMProvider(Protocol):
    """Port for chat/generation (AICD §7). Streaming is intentionally absent in Phase 2.5
    (no SSE/streaming APIs — added with the API layer)."""

    provider_type: ProviderType

    async def generate(self, prompt: str, params: GenerationParams) -> Completion: ...

    async def health(self) -> ProviderHealth: ...

    def capabilities(self) -> ProviderCapabilities: ...


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Port for embeddings (AICD §7). Returns fixed-dimension vectors (EDD §5)."""

    provider_type: ProviderType

    async def embed(self, texts: list[str], *, model: str) -> list[list[float]]: ...

    def dimension(self, model: str) -> int: ...

    async def health(self) -> ProviderHealth: ...
