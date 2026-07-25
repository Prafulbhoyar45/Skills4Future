"""Provider registry, router, factory (AIEO §3).

* ``ProviderRegistry`` — holds constructed providers keyed by type.
* ``ProviderRouter`` — selects the active provider by policy and walks a **static fallback
  chain**: each provider in ``primary → fallbacks`` order is tried until one succeeds; a failure
  is logged (``ai.provider.fallback``) and the next is attempted. When the chain is exhausted it
  raises ``ProviderUnavailableError``, which the graph turns into an abstention — never a
  fabricated answer.
* ``ProviderFactory`` — constructs providers from settings (config-driven — NFR-15).

.. note::
   **Circuit breaking is implemented** (closes reliability debt R-1/H-2). The router walks a
   priority-ordered chain of ``(provider, model)`` targets; each target has an independent
   :class:`~app.ai.providers.failover.CircuitBreaker`. A target that fails repeatedly is tripped
   OPEN and short-circuited for a cooldown, so a sustained outage no longer makes every request
   pay the full retry+timeout cost before failing over. Retry/backoff for transient upstream
   errors (HTTP 429/5xx) still lives in the provider *adapters*; the breaker sits above them and
   governs failover between targets.
"""

from __future__ import annotations

from dataclasses import replace

from app.ai.contracts import Completion
from app.ai.providers.base import (
    EmbeddingProvider,
    GenerationParams,
    LLMProvider,
)
from app.ai.providers.failover import CircuitBreaker, GenerationTarget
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
    """Routes generation across a priority-ordered ``(provider, model)`` chain with per-target
    circuit breaking (AIEO §3).

    Two construction styles are supported:

    * **Explicit chain** (preferred): pass ``targets=[GenerationTarget(...), ...]``. Each target is
      a specific model on a specific provider, tried in order. This is what enables failover
      *between models* (e.g. across Groq models with independent daily caps) as well as between
      providers.
    * **Legacy provider chain** (back-compat): pass ``primary=`` + ``fallbacks=``. The chain is
      derived at call time as ``(provider, params.model)`` for each provider — identical routing to
      before, now with a breaker in front.

    On every attempt the breaker is consulted: a target whose breaker is OPEN is skipped without a
    network call. A successful generation closes the breaker; a failure records against it and the
    router advances to the next target. When no target can serve the request, it raises
    :class:`ProviderUnavailableError` — the graph converts that into an honest *service* abstention.
    """

    def __init__(
        self,
        registry: ProviderRegistry,
        *,
        primary: ProviderType | None = None,
        fallbacks: list[ProviderType] | None = None,
        targets: list[GenerationTarget] | None = None,
        breaker: CircuitBreaker | None = None,
    ) -> None:
        if targets is None and primary is None:
            raise ValueError("ProviderRouter needs either `targets` or `primary`")
        self._registry = registry
        self._primary = primary
        self._fallbacks = fallbacks or []
        self._targets = targets
        self._breaker = breaker or CircuitBreaker()

    def _resolve_targets(self, params: GenerationParams) -> list[GenerationTarget]:
        if self._targets is not None:
            return self._targets
        # Legacy derivation: one target per provider, all using the requested model.
        seen: list[ProviderType] = []
        for p in [self._primary, *self._fallbacks]:
            if p is not None and p not in seen:
                seen.append(p)
        return [GenerationTarget(p, params.model) for p in seen]

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        targets = self._resolve_targets(params)
        last_error: Exception | None = None
        for target in targets:
            if not self._breaker.allows(target.key):
                _log.info(
                    "ai.provider.circuit_open",
                    extra={"event": "ai.provider.circuit_open", "target": target.key},
                )
                continue
            provider = self._registry.llm(target.provider)
            if provider is None:
                continue
            try:
                completion = await provider.generate(prompt, replace(params, model=target.model))
                self._breaker.record_success(target.key)
                return completion
            except Exception as exc:  # noqa: BLE001 - deliberate: any failure advances the chain
                last_error = exc
                self._breaker.record_failure(target.key, error=type(exc).__name__)
                _log.warning(
                    "ai.provider.fallback",
                    extra={
                        "event": "ai.provider.fallback",
                        "target": target.key,
                        "error": type(exc).__name__,
                    },
                )
        raise ProviderUnavailableError(
            f"All generation targets failed ({[t.key for t in targets]})"
        ) from last_error

    def health_snapshot(self) -> dict[str, dict[str, object]]:
        """Per-target circuit-breaker health, for admin/health monitoring."""
        return self._breaker.snapshot()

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

        # Register the configured providers + fallbacks + every provider named in the generation
        # chain (best-effort; adapters that lack their SDK register but raise at call time, handled
        # by the router fallback + circuit breaker).
        wanted = {ai.llm_provider, *ai.fallback_providers}
        for spec in (getattr(ai, "generation_chain", "") or "").split(","):
            spec = spec.strip()
            if spec:
                wanted.add(spec.split(":", 1)[0].strip())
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
