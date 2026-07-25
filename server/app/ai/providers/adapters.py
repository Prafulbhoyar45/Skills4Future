"""Provider adapters (AIEO §3, NFR-15).

Concrete adapters normalizing vendor SDKs to the internal ports. SDK imports are GUARDED
so the AI runtime imports without the (optional) ``ai-providers`` extra installed; an
adapter without its SDK raises at call time and the router falls back. A ``MockLLMProvider``
/ ``MockEmbeddingProvider`` drive tests deterministically (no network).

No provider-specific business logic — only request/response translation.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging

from app.ai.contracts import Completion, Usage
from app.ai.providers.base import (
    EmbeddingProvider,
    GenerationParams,
    LLMProvider,
    ProviderCapabilities,
    ProviderHealth,
)
from app.ai.providers.status import (
    ProviderRole,
    ProviderStatusRegistry,
    parse_groq_rate_limit_headers,
)
from app.infrastructure.persistence.enums import ProviderCapability, ProviderType

_log = logging.getLogger(__name__)


def _status_registry() -> ProviderStatusRegistry:
    """Late import keeps the adapter module import-light and avoids an import cycle."""
    from app.ai.providers.status import get_provider_status_registry

    return get_provider_status_registry()


def _gemini_configure():  # type: ignore[no-untyped-def]
    """Configure the Gemini SDK from the existing config layer (key never logged).

    Guarded import + config-driven key (NFR-15). Raises a descriptive error when the
    SDK or API key is missing so the provider fails fast (per initialization contract).
    """
    try:
        import google.generativeai as genai
    except Exception as exc:
        raise RuntimeError("google-generativeai not installed (ai-providers extra)") from exc
    from app.config import get_settings

    key = get_settings().ai.gemini_api_key
    if not key:
        raise RuntimeError(
            "Gemini API key not configured — set GOOGLE_API_KEY (or S4F_AI_GEMINI_API_KEY)."
        )
    genai.configure(api_key=key)
    return genai


def _model_path(model: str) -> str:
    return model if model.startswith("models/") else f"models/{model}"


class _BaseLLMAdapter:
    """Shared adapter scaffolding. Concrete adapters set provider_type + call the SDK."""

    provider_type: ProviderType

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.provider_type,
            capabilities=frozenset({ProviderCapability.CHAT}),
        )

    async def health(self) -> ProviderHealth:
        return ProviderHealth(provider=self.provider_type, healthy=True)


class GeminiLLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.GEMINI

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        genai = _gemini_configure()

        def _call() -> Completion:
            gen_cfg = {"temperature": params.temperature}
            if params.max_output_tokens:
                gen_cfg["max_output_tokens"] = params.max_output_tokens
            model = genai.GenerativeModel(
                params.model,
                system_instruction=params.system,
                generation_config=gen_cfg,
            )
            resp = model.generate_content(prompt)
            meta = getattr(resp, "usage_metadata", None)
            usage = Usage(
                tokens_in=getattr(meta, "prompt_token_count", 0) or 0,
                tokens_out=getattr(meta, "candidates_token_count", 0) or 0,
            )
            finish = "stop"
            with contextlib.suppress(Exception):
                finish = str(resp.candidates[0].finish_reason.name).lower()
            # Robust text extraction: `resp.text` raises when no text Part is returned
            # (e.g. MAX_TOKENS/SAFETY); fall back to joining parts, else empty string.
            text = ""
            try:
                text = resp.text or ""
            except Exception:
                try:
                    parts = resp.candidates[0].content.parts
                    text = "".join(getattr(p, "text", "") for p in parts)
                except Exception:
                    text = ""
            return Completion(
                text=text,
                usage=usage,
                model=params.model,
                provider=self.provider_type.value,
                finish_reason=finish,
            )

        # SDK is blocking; keep the event loop free.
        return await asyncio.to_thread(_call)

    async def health(self) -> ProviderHealth:
        try:
            _gemini_configure()
            return ProviderHealth(provider=self.provider_type, healthy=True)
        except Exception as exc:
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc))


class GrokLLMAdapter(_BaseLLMAdapter):
    """xAI Grok adapter (OpenAI-compatible Chat Completions). Config-driven base_url lets the
    SAME adapter target xAI (api.x.ai) or any OpenAI-compatible endpoint (e.g. Groq Cloud) —
    no second abstraction. Supports system prompt, temperature, max_tokens, retry, timeout,
    and structured errors. Uses stdlib-free httpx (already a dependency); no new SDK.
    """

    provider_type = ProviderType.GROK

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        import asyncio

        import httpx

        from app.config import get_settings

        ai = get_settings().ai
        key = ai.grok_api_key
        if not key:
            raise RuntimeError(
                "Grok/xAI API key not configured — set XAI_API_KEY (or S4F_AI_GROK_API_KEY)."
            )
        base = ai.grok_base_url.rstrip("/")

        messages: list[dict[str, str]] = []
        if params.system:
            messages.append({"role": "system", "content": params.system})
        messages.append({"role": "user", "content": prompt})
        body: dict[str, object] = {
            "model": params.model,
            "messages": messages,
            "temperature": params.temperature,
        }
        if params.max_output_tokens:
            body["max_tokens"] = params.max_output_tokens
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

        last: str | None = None
        attempts = max(1, ai.max_retries)
        for attempt in range(attempts):
            try:
                async with httpx.AsyncClient(timeout=ai.request_timeout_seconds) as client:
                    resp = await client.post(f"{base}/chat/completions", headers=headers, json=body)
                if resp.status_code == 200:
                    data = resp.json()
                    choice = data["choices"][0]
                    usage = data.get("usage") or {}
                    # Record the provider's OWN rate-limit headers (never inferred).
                    _status_registry().record_success(
                        ProviderRole.GENERATION,
                        self.provider_type.value,
                        model=params.model,
                        rate_limit=parse_groq_rate_limit_headers(resp.headers),
                    )
                    return Completion(
                        text=(choice.get("message", {}).get("content") or ""),
                        usage=Usage(
                            tokens_in=int(usage.get("prompt_tokens", 0) or 0),
                            tokens_out=int(usage.get("completion_tokens", 0) or 0),
                        ),
                        model=params.model,
                        provider=self.provider_type.value,
                        finish_reason=str(choice.get("finish_reason") or "stop"),
                    )
                # Retryable: rate limit / transient upstream. Others → structured, non-retryable.
                if resp.status_code in (429, 500, 502, 503, 504):
                    last = f"HTTP {resp.status_code}: {resp.text[:180]}"
                    await asyncio.sleep(min(0.5 * 2**attempt, 8.0))
                    continue
                raise RuntimeError(f"Grok API error HTTP {resp.status_code}: {resp.text[:200]}")
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last = f"{type(exc).__name__}: {exc}"
                await asyncio.sleep(min(0.5 * 2**attempt, 8.0))
        exhausted = RuntimeError(f"Grok API unavailable after {attempts} attempts ({last})")
        _status_registry().record_exception(
            ProviderRole.GENERATION, self.provider_type.value, exhausted, model=params.model
        )
        raise exhausted

    async def health(self) -> ProviderHealth:
        try:
            from app.config import get_settings

            if not get_settings().ai.grok_api_key:
                return ProviderHealth(
                    provider=self.provider_type, healthy=False, detail="no API key"
                )
            return ProviderHealth(provider=self.provider_type, healthy=True)
        except Exception as exc:
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc))


class OpenAILLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.OPENAI

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import openai  # noqa: F401  (guarded)
        except Exception as exc:
            raise RuntimeError("openai not installed (ai-providers extra)") from exc
        raise NotImplementedError("OpenAI call wiring is finalized in the deployment env")


class ClaudeLLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.CLAUDE

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import anthropic  # noqa: F401  (guarded)
        except Exception as exc:
            raise RuntimeError("anthropic not installed (ai-providers extra)") from exc
        raise NotImplementedError("Claude call wiring is finalized in the deployment env")


class OllamaLLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.OLLAMA

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import ollama  # noqa: F401  (guarded)
        except Exception as exc:
            raise RuntimeError("ollama not installed (ai-providers extra)") from exc
        raise NotImplementedError("Ollama call wiring is finalized in the deployment env")


class MockLLMProvider(_BaseLLMAdapter):
    """Deterministic mock for tests — returns a grounded answer derived from the prompt."""

    provider_type = ProviderType.OLLAMA

    def __init__(self, response: str = "Grounded answer based on the provided context.") -> None:
        self._response = response

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        return Completion(
            text=self._response,
            usage=Usage(tokens_in=len(prompt) // 4, tokens_out=len(self._response) // 4),
            model=params.model,
            provider="mock",
            finish_reason="stop",
        )


class GeminiEmbeddingAdapter:
    """Gemini embedder (finalizes the deferred deployment wiring anticipated in
    ``build_embedding_adapter``). Emits fixed-dimension vectors matching the DB schema
    (EDD §5) via Matryoshka ``output_dimensionality`` so no schema change is needed.
    """

    provider_type = ProviderType.GEMINI

    def __init__(self, dim: int) -> None:
        self._dim = dim

    async def embed(self, texts: list[str], *, model: str) -> list[list[float]]:
        genai = _gemini_configure()
        mp = _model_path(model)
        dim = self._dim

        def _call() -> list[list[float]]:
            out: list[list[float]] = []
            for t in texts:  # per-item keeps task_type + dim explicit and robust
                r = genai.embed_content(
                    model=mp,
                    content=t,
                    task_type="retrieval_document",
                    output_dimensionality=dim,
                )
                out.append(_l2_normalize(list(r["embedding"])))
            return out

        # Outcome is recorded so readiness reflects reality: a quota-rejected embedder
        # must not be reported READY (the 2026-07-24 outage was invisible to health).
        # Gemini reports no rate-limit headers, so no budget figures are recorded here.
        try:
            vectors = await asyncio.to_thread(_call)
        except BaseException as exc:
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, exc, model=model
            )
            raise
        _status_registry().record_success(
            ProviderRole.EMBEDDING, self.provider_type.value, model=model
        )
        return vectors

    def dimension(self, model: str) -> int:
        return self._dim

    async def health(self) -> ProviderHealth:
        try:
            _gemini_configure()
            return ProviderHealth(provider=self.provider_type, healthy=True)
        except Exception as exc:
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc))


def _l2_normalize(v: list[float]) -> list[float]:
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


class OpenAIEmbeddingAdapter:
    """OpenAI embeddings via the REST API (ADR-015 procurement readiness).

    Implemented ahead of procurement so that adopting OpenAI is a configuration change plus
    a KB rebuild — never an application code change. **Not active**: reachable only when
    ``S4F_AI_EMBEDDING_PROVIDER=openai`` is set explicitly.

    ``dimensions`` is sent on every request rather than relying on the model default, so the
    vectors returned always match the ``vector(N)`` column. ``text-embedding-3-small`` is
    natively 1536, and both v3 models accept the parameter, so the same adapter serves either
    without a schema change.

    Uses httpx (already a dependency) rather than the OpenAI SDK — no new supply-chain
    surface for one endpoint.

    NOTE: not exercised against the live API in this environment (no credential). Its
    construction, dimension contract and failure classification are unit-tested; a live call
    is part of Gate 0 of the migration plan.
    """

    provider_type = ProviderType.OPENAI

    def __init__(self, dim: int) -> None:
        self._dim = dim

    async def embed(self, texts: list[str], *, model: str) -> list[list[float]]:
        import httpx

        from app.config import get_settings

        ai = get_settings().ai
        key = ai.openai_api_key
        if not key:
            raise RuntimeError(
                "OpenAI API key not configured — set OPENAI_API_KEY (or S4F_AI_OPENAI_API_KEY)."
            )
        base = ai.openai_base_url.rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=ai.request_timeout_seconds) as client:
                resp = await client.post(
                    f"{base}/embeddings",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": model, "input": texts, "dimensions": self._dim},
                )
        except Exception as exc:
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, exc, model=model
            )
            raise
        if resp.status_code != 200:
            error = RuntimeError(
                f"OpenAI embeddings error HTTP {resp.status_code}: {resp.text[:200]}"
            )
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, error, model=model
            )
            raise error

        data = sorted(resp.json()["data"], key=lambda d: d["index"])
        vectors = [_l2_normalize(list(item["embedding"])) for item in data]
        for vector in vectors:
            if len(vector) != self._dim:
                raise RuntimeError(
                    f"OpenAI returned {len(vector)} dimensions, expected {self._dim} — "
                    f"refusing to store vectors in the wrong embedding space."
                )
        _status_registry().record_success(
            ProviderRole.EMBEDDING,
            self.provider_type.value,
            model=model,
            rate_limit=parse_groq_rate_limit_headers(resp.headers),
        )
        return vectors

    def dimension(self, model: str) -> int:
        return self._dim

    async def health(self) -> ProviderHealth:
        from app.config import get_settings

        if not get_settings().ai.openai_api_key:
            return ProviderHealth(provider=self.provider_type, healthy=False, detail="no API key")
        return ProviderHealth(provider=self.provider_type, healthy=True)


class OllamaEmbeddingAdapter:
    """Self-hosted embeddings via Ollama (Embedding Space Contract v2).

    Removes the platform's dependency on a cloud embedding API: requests go to an Ollama
    service deployed alongside the application, so embedding throughput is bounded by
    deployed infrastructure rather than by a vendor's daily quota.

    **Dimension is detected from the model, not hardcoded.** The first successful call
    caches the observed width, and every subsequent response is checked against it — a
    model swap that silently changes dimension is rejected rather than written into the
    vector column. ``dimension()`` falls back to the configured value only before the first
    call, because the ORM needs a width at import time.

    Uses httpx against Ollama's native ``/api/embed`` (no new SDK dependency). bge-m3
    returns L2-normalized vectors; normalization is applied regardless so the value is
    guaranteed for cosine distance rather than assumed.
    """

    provider_type = ProviderType.OLLAMA

    def __init__(self, dim: int) -> None:
        self._configured_dim = dim
        self._detected_dim: int | None = None

    async def embed(self, texts: list[str], *, model: str) -> list[list[float]]:
        import httpx

        from app.config import get_settings

        ai = get_settings().ai
        base = ai.ollama_base_url.rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=ai.embedding_timeout_seconds) as client:
                resp = await client.post(f"{base}/api/embed", json={"model": model, "input": texts})
        except Exception as exc:
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, exc, model=model
            )
            raise
        if resp.status_code != 200:
            error = RuntimeError(
                f"Ollama embeddings error HTTP {resp.status_code}: {resp.text[:200]}"
            )
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, error, model=model
            )
            raise error

        raw = resp.json().get("embeddings")
        if not raw:
            error = RuntimeError(f"Ollama returned no embeddings for model '{model}'")
            _status_registry().record_exception(
                ProviderRole.EMBEDDING, self.provider_type.value, error, model=model
            )
            raise error

        vectors = [_l2_normalize(list(v)) for v in raw]
        observed = len(vectors[0])
        if self._detected_dim is None:
            self._detected_dim = observed
            _log.info(
                "ai.embedding.dimension_detected",
                extra={
                    "event": "ai.embedding.dimension_detected",
                    "provider": self.provider_type.value,
                    "model": model,
                    "dimension": observed,
                },
            )
        for vector in vectors:
            if len(vector) != self._detected_dim:
                raise RuntimeError(
                    f"Ollama model '{model}' returned {len(vector)} dimensions but "
                    f"{self._detected_dim} was detected earlier — refusing to mix widths "
                    f"within one embedding space."
                )
        _status_registry().record_success(
            ProviderRole.EMBEDDING, self.provider_type.value, model=model
        )
        return vectors

    def dimension(self, model: str) -> int:
        return self._detected_dim or self._configured_dim

    async def detect_dimension(self, model: str) -> int:
        """Probe the model once to learn its true output width."""
        await self.embed(["dimension detection probe"], model=model)
        assert self._detected_dim is not None
        return self._detected_dim

    async def health(self) -> ProviderHealth:
        import httpx

        from app.config import get_settings

        try:
            resp = httpx.get(
                f"{get_settings().ai.ollama_base_url.rstrip('/')}/api/tags", timeout=10.0
            )
        except Exception as exc:
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc)[:120])
        healthy = resp.status_code == 200
        return ProviderHealth(
            provider=self.provider_type,
            healthy=healthy,
            detail=None if healthy else f"HTTP {resp.status_code}",
        )


class MockEmbeddingProvider:
    """Deterministic mock embedder — hashes text into a fixed-dimension vector (no network)."""

    provider_type = ProviderType.OLLAMA

    def __init__(self, dim: int = 8) -> None:
        self._dim = dim

    async def embed(self, texts: list[str], *, model: str) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            seed = sum(ord(c) for c in text) or 1
            vectors.append([((seed * (i + 1)) % 97) / 97.0 for i in range(self._dim)])
        return vectors

    def dimension(self, model: str) -> int:
        return self._dim

    async def health(self) -> ProviderHealth:
        return ProviderHealth(provider=self.provider_type, healthy=True)


_LLM_ADAPTERS: dict[ProviderType, type[_BaseLLMAdapter]] = {
    ProviderType.GEMINI: GeminiLLMAdapter,
    ProviderType.GROK: GrokLLMAdapter,
    ProviderType.OPENAI: OpenAILLMAdapter,
    ProviderType.CLAUDE: ClaudeLLMAdapter,
    ProviderType.OLLAMA: OllamaLLMAdapter,
}


def build_llm_adapter(provider_type: ProviderType) -> LLMProvider:
    adapter_cls = _LLM_ADAPTERS.get(provider_type)
    if adapter_cls is None:
        raise ValueError(f"No LLM adapter for '{provider_type.value}'")
    return adapter_cls()  # type: ignore[return-value]


def build_embedding_adapter(provider_type: ProviderType) -> EmbeddingProvider:
    # Real embedding adapters mirror the LLM adapters (guarded SDK). Dimension comes from
    # config (EDD §5) to match the DB schema.
    #
    # Only Gemini has a real embedder today. Silently substituting the deterministic mock
    # for any other configured provider is NOT safe: the mock's vectors occupy a different
    # space from the stored ones, so retrieval returns arbitrary chunks with high apparent
    # similarity — the model then answers confidently from the wrong context instead of
    # abstaining. The same factory feeds the ingestion loader, so a mis-set provider would
    # also write mock vectors into the embeddings table. Fail fast instead; the mock stays
    # reachable for tests/offline via an explicit opt-in.
    from app.config import get_settings

    if provider_type == ProviderType.GEMINI:
        return GeminiEmbeddingAdapter(get_settings().database.embedding_dimension)
    if provider_type == ProviderType.OPENAI:
        return OpenAIEmbeddingAdapter(get_settings().database.embedding_dimension)
    if provider_type == ProviderType.OLLAMA:
        # Embedding Space Contract v2 — self-hosted. The configured dimension seeds the
        # adapter; the true width is detected from the model on the first call.
        return OllamaEmbeddingAdapter(get_settings().database.embedding_dimension)
    if get_settings().ai.allow_mock_embeddings:
        _log.warning(
            "ai.embedding.mock_provider",
            extra={"event": "ai.embedding.mock_provider", "provider": provider_type.value},
        )
        return MockEmbeddingProvider()  # type: ignore[return-value]
    raise ValueError(
        f"No embedding adapter for provider '{provider_type.value}'. Refusing to fall back "
        "to deterministic mock vectors — they would silently corrupt retrieval and any "
        "embeddings written by the ingestion loader. Set S4F_AI_EMBEDDING_PROVIDER=gemini, "
        "or opt into mocks explicitly with S4F_AI_ALLOW_MOCK_EMBEDDINGS=true (never in "
        "production)."
    )
