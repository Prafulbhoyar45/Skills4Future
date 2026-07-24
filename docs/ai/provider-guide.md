# Provider Guide (AIEO §3, NFR-15)

`app/ai/providers/`. Vendor-agnostic access to LLMs/embedders.

- **Ports:** `LLMProvider` (`generate`, `health`, `capabilities`), `EmbeddingProvider`
  (`embed`, `dimension`, `health`). Nothing above this layer imports a vendor SDK.
- **Adapters:** Gemini/OpenAI/Claude/Ollama — SDK imports are **guarded**; without the
  `ai-providers` extra they raise at call time and the router falls back.
- **Router:** primary → fallback chain with circuit-style fallback (LLD §11). Terminal
  failure raises `ProviderUnavailableError`, which the graph turns into a safe abstention —
  never a fabricated answer.
- **Factory:** builds the registry from `S4F_AI_*` settings (config-driven).
- **Mock:** `MockLLMProvider` / `MockEmbeddingProvider` drive tests deterministically.

No provider-specific business logic — only request/response normalization. Streaming is
intentionally absent (no SSE this phase).
