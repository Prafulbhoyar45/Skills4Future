# AI Operational Guide (AIEO §12, SIDA §10)

- **Config** (`S4F_AI_*`): provider/model selection, fallback chain, top-k, thresholds,
  timeouts/retries. Provider API keys are vault-injected secrets (SIDA §5) — never in config.
- **Cost** (`app/ai/cost/`): token accounting + budget hooks; per-call usage feeds `ProviderUsage`.
- **Telemetry** (`app/ai/telemetry/`): AI metrics (turns, abstention rate, retrieval candidates,
  confidence, latency) + per-node tracing spans. Quality regressions are alarmed like outages.
- **Providers**: primary + fallback; self-hosted Ollama for dev/low-stakes. Selection is
  config-driven; DPAs for external providers are a compliance gate (OI-9).
- **Determinism**: temperature defaults to 0 for grounded answers; prompts are versioned;
  every answer records kb/prompt/model version → reproducible.
