"""Provider registry, router, factory (AIEO §3).

* ``ProviderRegistry`` — holds constructed providers keyed by type.
* ``ProviderRouter`` — selects the active provider by policy and walks a **static fallback
  chain**: each provider in ``primary → fallbacks`` order is tried until one succeeds; a failure
  is logged (``ai.provider.fallback``) and the next is attempted. When the chain is exhausted it
  raises ``ProviderUnavailableError``, which the graph turns into an abstention — never a
  fabricated answer.
* ``ProviderFactory`` — constructs providers from settings (config-driven — NFR-15).

.. note::
   **No circuit breaker is implemented.** Earlier revisions of this docstring claimed
   "circuit-breaking (LLD §11)"; that behaviour does not exist in the code and the claim was
   removed (Phase 5.1 hardening, audit finding R-1/H-2). Retry/backoff for transient upstream
   errors (HTTP 429/5xx) lives in the provider *adapters*, not here, and per-request timeouts are
   applied by the adapter's HTTP client.

   Consequence to be aware of operationally: because there is no breaker, a sustained upstream
   outage makes **every** request traverse the full retry + timeout chain before abstaining
   (measured: ~4.4 s per request during a provider rate-limit incident, versus ~1.0–2.6 s
   normally). Adding a breaker is tracked as reliability debt — it is deliberately NOT implemented
   here so that documentation and implementation match exactly.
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
            except Exception as exc:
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
        from app.ai.providers.adapters import build_embedding_adapter, build_llm_adapter
        from app.config import get_settings

        ai = get_settings().ai
        registry = ProviderRegistry()

        # Register the configured providers + fallbacks (best-effort; adapters that lack
        # their SDK register but raise at call time, handled by the router fallback).
        wanted = {ai.llm_provider, *ai.fallback_providers}
        for name in wanted:
            try:
                registry.register_llm(build_llm_adapter(ProviderType(name)))
            except Exception:
                _log.warning("ai.provider.register_failed", extra={"provider": name})
        try:
            registry.register_embedder(build_embedding_adapter(ProviderType(ai.embedding_provider)))
        except Exception:
            _log.warning("ai.embedder.register_failed", extra={"provider": ai.embedding_provider})
        return registry
