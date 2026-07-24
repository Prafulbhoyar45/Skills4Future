"""Provider registry, router, factory (AIEO §3).

* ``ProviderRegistry`` — holds constructed providers keyed by type.
* ``ProviderRouter`` — selects the active provider by policy and manages the fallback
  chain + circuit-breaking (LLD §11). Terminal fallback is a safe error the graph turns
  into abstention — never a fabricated answer.
* ``ProviderFactory`` — constructs providers from settings (config-driven — NFR-15).
"""

from __future__ import annotations

from app.ai.contracts import Completion
from app.ai.providers.base import (
    EmbeddingProvider,
    GenerationParams,
    LLMProvider,
)
from app.infrastructure.persistence.enums import ProviderType
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.AI)


class ProviderUnavailableError(Exception):
    """Raised when no provider (primary or fallback) can serve a request (→ abstention)."""


class ProviderRegistry:
    def __init__(self) -> None:
        self._llms: dict[ProviderType, LLMProvider] = {}
        self._embedders: dict[ProviderType, EmbeddingProvider] = {}

    def register_llm(self, provider: LLMProvider) -> None:
        self._llms[provider.provider_type] = provider

    def register_embedder(self, provider: EmbeddingProvider) -> None:
        self._embedders[provider.provider_type] = provider

    def llm(self, provider_type: ProviderType) -> LLMProvider | None:
        return self._llms.get(provider_type)

    def embedder(self, provider_type: ProviderType) -> EmbeddingProvider | None:
        return self._embedders.get(provider_type)


class ProviderRouter:
    """Routes generation to primary → fallback chain (AIEO §3)."""

    def __init__(
        self,
        registry: ProviderRegistry,
        *,
        primary: ProviderType,
        fallbacks: list[ProviderType],
    ) -> None:
        self._registry = registry
        self._primary = primary
        self._fallbacks = fallbacks

    def _chain(self) -> list[ProviderType]:
        seen: list[ProviderType] = []
        for p in [self._primary, *self._fallbacks]:
            if p not in seen:
                seen.append(p)
        return seen

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        last_error: Exception | None = None
        for provider_type in self._chain():
            provider = self._registry.llm(provider_type)
            if provider is None:
                continue
            try:
                return await provider.generate(prompt, params)
            except Exception as exc:  # noqa: BLE001 - try next in chain
                last_error = exc
                _log.warning(
                    "ai.provider.fallback",
                    extra={"event": "ai.provider.fallback", "provider": provider_type.value},
                )
        raise ProviderUnavailableError(
            f"All providers failed ({[p.value for p in self._chain()]})"
        ) from last_error

    def embedder(self, provider_type: ProviderType) -> EmbeddingProvider:
        embedder = self._registry.embedder(provider_type)
        if embedder is None:
            raise ProviderUnavailableError(f"No embedder for '{provider_type.value}'")
        return embedder


class ProviderFactory:
    """Builds providers from settings (config-driven — NFR-15)."""

    @staticmethod
    def build_registry() -> ProviderRegistry:
        from app.ai.providers.adapters import build_llm_adapter, build_embedding_adapter
        from app.config import get_settings

        ai = get_settings().ai
        registry = ProviderRegistry()

        # Register the configured providers + fallbacks (best-effort; adapters that lack
        # their SDK register but raise at call time, handled by the router fallback).
        wanted = {ai.llm_provider, *ai.fallback_providers}
        for name in wanted:
            try:
                registry.register_llm(build_llm_adapter(ProviderType(name)))
            except Exception:  # noqa: BLE001 - unknown/unavailable provider skipped
                _log.warning("ai.provider.register_failed", extra={"provider": name})
        try:
            registry.register_embedder(build_embedding_adapter(ProviderType(ai.embedding_provider)))
        except Exception:  # noqa: BLE001
            _log.warning("ai.embedder.register_failed", extra={"provider": ai.embedding_provider})
        return registry
