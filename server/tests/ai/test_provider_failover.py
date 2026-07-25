"""Provider failover + circuit breaker (AIEO §3, reliability debt R-1/H-2).

Covers: target parsing, breaker open/half-open/close transitions, chain failover between
(provider, model) targets, per-target model override, open-circuit skipping, and the
all-targets-down -> ProviderUnavailableError path (which the graph turns into an honest service
abstention — never a KB-miss).
"""

from __future__ import annotations

import pytest

from app.ai.contracts import Completion
from app.ai.providers.base import GenerationParams, ProviderCapabilities, ProviderHealth
from app.ai.providers.failover import BreakerState, CircuitBreaker, GenerationTarget
from app.ai.providers.registry import (
    ProviderRegistry,
    ProviderRouter,
    ProviderUnavailableError,
)
from app.infrastructure.persistence.enums import ProviderCapability, ProviderType


# ----------------------------- fakes -----------------------------
class _FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class _FakeLLM:
    """Records the model it was asked for; fails a configurable number of times, then succeeds."""

    def __init__(self, provider: ProviderType, *, fail_times: int = 0, always_fail: bool = False):
        self.provider_type = provider
        self._fail_times = fail_times
        self._always_fail = always_fail
        self.calls: list[str] = []

    async def generate(self, prompt: str, params: GenerationParams) -> Completion:
        self.calls.append(params.model)
        if self._always_fail or self._fail_times > 0:
            self._fail_times -= 1
            raise RuntimeError("simulated provider failure (e.g. 429 quota)")
        return Completion(text=f"ok:{params.model}", provider=self.provider_type.value,
                          model=params.model)

    async def health(self) -> ProviderHealth:  # pragma: no cover - not exercised
        return ProviderHealth(provider=self.provider_type, healthy=True)

    def capabilities(self) -> ProviderCapabilities:  # pragma: no cover
        return ProviderCapabilities(provider=self.provider_type,
                                    capabilities=frozenset({ProviderCapability.GENERATION}))


def _params(model: str = "m0") -> GenerationParams:
    return GenerationParams(model=model, system="s")


# ----------------------------- target parsing -----------------------------
def test_target_parse_roundtrip():
    t = GenerationTarget.parse("grok:llama-3.1-8b-instant")
    assert t.provider is ProviderType.GROK
    assert t.model == "llama-3.1-8b-instant"
    assert t.key == "grok:llama-3.1-8b-instant"


def test_target_parse_model_with_slash():
    t = GenerationTarget.parse("grok:openai/gpt-oss-120b")
    assert t.model == "openai/gpt-oss-120b"


@pytest.mark.parametrize("bad", ["", "grok", "grok:", ":model", "   "])
def test_target_parse_rejects_invalid(bad):
    with pytest.raises(ValueError):
        GenerationTarget.parse(bad)


# ----------------------------- circuit breaker -----------------------------
def test_breaker_opens_after_threshold_then_half_opens_after_cooldown():
    clock = _FakeClock()
    cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=30.0, _clock=clock)
    k = "grok:m"
    assert cb.state(k) is BreakerState.CLOSED and cb.allows(k)
    cb.record_failure(k, "429")
    assert cb.state(k) is BreakerState.CLOSED  # 1 < threshold
    cb.record_failure(k, "429")
    assert cb.state(k) is BreakerState.OPEN and not cb.allows(k)  # tripped
    clock.advance(29)
    assert cb.state(k) is BreakerState.OPEN  # still cooling down
    clock.advance(2)
    assert cb.state(k) is BreakerState.HALF_OPEN and cb.allows(k)  # probe allowed


def test_breaker_success_closes():
    clock = _FakeClock()
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=10.0, _clock=clock)
    k = "grok:m"
    cb.record_failure(k)
    assert cb.state(k) is BreakerState.OPEN
    clock.advance(11)  # half-open
    cb.record_success(k)  # probe succeeds
    assert cb.state(k) is BreakerState.CLOSED and cb.allows(k)


def test_breaker_failed_probe_reopens():
    clock = _FakeClock()
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=10.0, _clock=clock)
    k = "grok:m"
    cb.record_failure(k)
    clock.advance(11)
    assert cb.state(k) is BreakerState.HALF_OPEN
    cb.record_failure(k)  # probe fails -> reopen, restart cooldown
    assert cb.state(k) is BreakerState.OPEN


# ----------------------------- router chain failover -----------------------------
@pytest.mark.asyncio
async def test_failover_to_next_target_on_failure():
    reg = ProviderRegistry()
    grok = _FakeLLM(ProviderType.GROK, always_fail=True)
    ollama = _FakeLLM(ProviderType.OLLAMA)
    reg.register_llm(grok)
    reg.register_llm(ollama)
    router = ProviderRouter(reg, targets=[
        GenerationTarget(ProviderType.GROK, "llama-3.3-70b-versatile"),
        GenerationTarget(ProviderType.OLLAMA, "llama3.2"),
    ])
    out = await router.generate("hi", _params())
    assert out.provider == "ollama" and out.model == "llama3.2"
    # each target was called with ITS OWN model, not the caller's params.model
    assert grok.calls == ["llama-3.3-70b-versatile"]
    assert ollama.calls == ["llama3.2"]


@pytest.mark.asyncio
async def test_failover_between_models_same_provider():
    reg = ProviderRegistry()
    grok = _FakeLLM(ProviderType.GROK, fail_times=1)  # first model fails, second (same provider) ok
    reg.register_llm(grok)
    router = ProviderRouter(reg, targets=[
        GenerationTarget(ProviderType.GROK, "openai/gpt-oss-120b"),   # capped
        GenerationTarget(ProviderType.GROK, "llama-3.1-8b-instant"),  # healthy
    ])
    out = await router.generate("hi", _params())
    assert out.model == "llama-3.1-8b-instant"
    assert grok.calls == ["openai/gpt-oss-120b", "llama-3.1-8b-instant"]


@pytest.mark.asyncio
async def test_all_targets_down_raises_provider_unavailable():
    reg = ProviderRegistry()
    reg.register_llm(_FakeLLM(ProviderType.GROK, always_fail=True))
    router = ProviderRouter(reg, targets=[
        GenerationTarget(ProviderType.GROK, "m1"),
        GenerationTarget(ProviderType.GROK, "m2"),
    ])
    with pytest.raises(ProviderUnavailableError):
        await router.generate("hi", _params())


@pytest.mark.asyncio
async def test_open_circuit_skips_target_without_calling():
    clock = _FakeClock()
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=60.0, _clock=clock)
    reg = ProviderRegistry()
    grok = _FakeLLM(ProviderType.GROK, always_fail=True)
    ollama = _FakeLLM(ProviderType.OLLAMA)
    reg.register_llm(grok)
    reg.register_llm(ollama)
    router = ProviderRouter(reg, breaker=cb, targets=[
        GenerationTarget(ProviderType.GROK, "m1"),
        GenerationTarget(ProviderType.OLLAMA, "m2"),
    ])
    # first call trips grok's breaker (1 failure), succeeds via ollama
    await router.generate("hi", _params())
    assert grok.calls == ["m1"]
    # second call: grok breaker OPEN -> skipped without a network call; ollama serves directly
    await router.generate("hi", _params())
    assert grok.calls == ["m1"]  # unchanged — not called again
    assert ollama.calls == ["m2", "m2"]


@pytest.mark.asyncio
async def test_legacy_provider_chain_still_works():
    """Back-compat: primary+fallbacks construction uses params.model for every provider."""
    reg = ProviderRegistry()
    reg.register_llm(_FakeLLM(ProviderType.GROK, always_fail=True))
    reg.register_llm(_FakeLLM(ProviderType.OLLAMA))
    router = ProviderRouter(reg, primary=ProviderType.GROK,
                            fallbacks=[ProviderType.OLLAMA])
    out = await router.generate("hi", _params("shared-model"))
    assert out.provider == "ollama" and out.model == "shared-model"


def test_health_snapshot_reports_targets():
    cb = CircuitBreaker(failure_threshold=1)
    cb.record_failure("grok:m1", "429")
    cb.record_success("grok:m2")
    reg = ProviderRegistry()
    router = ProviderRouter(reg, targets=[GenerationTarget(ProviderType.GROK, "m1")], breaker=cb)
    snap = router.health_snapshot()
    assert snap["grok:m1"]["state"] == "open"
    assert snap["grok:m2"]["state"] == "closed"
    assert snap["grok:m1"]["last_error"] == "429"
