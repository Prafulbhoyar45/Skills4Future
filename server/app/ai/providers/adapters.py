"""Provider adapters (AIEO §3, NFR-15).

Concrete adapters normalizing vendor SDKs to the internal ports. SDK imports are GUARDED
so the AI runtime imports without the (optional) ``ai-providers`` extra installed; an
adapter without its SDK raises at call time and the router falls back. A ``MockLLMProvider``
/ ``MockEmbeddingProvider`` drive tests deterministically (no network).

No provider-specific business logic — only request/response translation.
"""

from __future__ import annotations

import asyncio

from app.ai.contracts import Completion, Usage
from app.ai.providers.base import (
    EmbeddingProvider,
    GenerationParams,
    LLMProvider,
    ProviderCapabilities,
    ProviderHealth,
)
from app.infrastructure.persistence.enums import ProviderCapability, ProviderType


def _gemini_configure():  # type: ignore[no-untyped-def]
    """Configure the Gemini SDK from the existing config layer (key never logged).

    Guarded import + config-driven key (NFR-15). Raises a descriptive error when the
    SDK or API key is missing so the provider fails fast (per initialization contract).
    """
    try:
        import google.generativeai as genai
    except Exception as exc:  # noqa: BLE001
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
            try:
                finish = str(resp.candidates[0].finish_reason.name).lower()
            except Exception:  # noqa: BLE001
                pass
            # Robust text extraction: `resp.text` raises when no text Part is returned
            # (e.g. MAX_TOKENS/SAFETY); fall back to joining parts, else empty string.
            text = ""
            try:
                text = resp.text or ""
            except Exception:  # noqa: BLE001
                try:
                    parts = resp.candidates[0].content.parts
                    text = "".join(getattr(p, "text", "") for p in parts)
                except Exception:  # noqa: BLE001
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
        except Exception as exc:  # noqa: BLE001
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
            raise RuntimeError("Grok/xAI API key not configured — set XAI_API_KEY (or S4F_AI_GROK_API_KEY).")
        base = ai.grok_base_url.rstrip("/")

        messages: list[dict[str, str]] = []
        if params.system:
            messages.append({"role": "system", "content": params.system})
        messages.append({"role": "user", "content": prompt})
        body: dict = {"model": params.model, "messages": messages, "temperature": params.temperature}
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
                    await asyncio.sleep(min(0.5 * 2 ** attempt, 8.0))
                    continue
                raise RuntimeError(f"Grok API error HTTP {resp.status_code}: {resp.text[:200]}")
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last = f"{type(exc).__name__}: {exc}"
                await asyncio.sleep(min(0.5 * 2 ** attempt, 8.0))
        raise RuntimeError(f"Grok API unavailable after {attempts} attempts ({last})")

    async def health(self) -> ProviderHealth:
        try:
            from app.config import get_settings

            if not get_settings().ai.grok_api_key:
                return ProviderHealth(provider=self.provider_type, healthy=False, detail="no API key")
            return ProviderHealth(provider=self.provider_type, healthy=True)
        except Exception as exc:  # noqa: BLE001
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc))


class OpenAILLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.OPENAI

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import openai  # noqa: F401  (guarded)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("openai not installed (ai-providers extra)") from exc
        raise NotImplementedError("OpenAI call wiring is finalized in the deployment env")


class ClaudeLLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.CLAUDE

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import anthropic  # noqa: F401  (guarded)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("anthropic not installed (ai-providers extra)") from exc
        raise NotImplementedError("Claude call wiring is finalized in the deployment env")


class OllamaLLMAdapter(_BaseLLMAdapter):
    provider_type = ProviderType.OLLAMA

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        try:
            import ollama  # noqa: F401  (guarded)
        except Exception as exc:  # noqa: BLE001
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
                    model=mp, content=t,
                    task_type="retrieval_document", output_dimensionality=dim,
                )
                out.append(_l2_normalize(list(r["embedding"])))
            return out

        return await asyncio.to_thread(_call)

    def dimension(self, model: str) -> int:
        return self._dim

    async def health(self) -> ProviderHealth:
        try:
            _gemini_configure()
            return ProviderHealth(provider=self.provider_type, healthy=True)
        except Exception as exc:  # noqa: BLE001
            return ProviderHealth(provider=self.provider_type, healthy=False, detail=str(exc))


def _l2_normalize(v: list[float]) -> list[float]:
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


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
    # Real embedding adapters mirror the LLM adapters (guarded SDK). The deterministic
    # mock remains the default (tests/offline); the provider embedder is wired here in
    # the deployment env. Dimension comes from config (EDD §5) to match the DB schema.
    if provider_type == ProviderType.GEMINI:
        from app.config import get_settings

        return GeminiEmbeddingAdapter(get_settings().database.embedding_dimension)  # type: ignore[return-value]
    return MockEmbeddingProvider()  # type: ignore[return-value]
