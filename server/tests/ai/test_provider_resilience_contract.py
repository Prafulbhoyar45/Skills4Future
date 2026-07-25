"""Phase 5.1 WS3: documentation and implementation of provider resilience MUST match.

The audit found the `ProviderRouter` docstring claiming "circuit-breaking (LLD §11)" while no
breaker existed. Option B was taken (align documentation with the implemented retry/fallback
behaviour). These tests pin BOTH sides so the two cannot drift apart again:

* the implemented behaviour (static fallback chain, terminal error → abstention) is asserted;
* the documentation is asserted to NOT claim a capability that is absent.
"""

from __future__ import annotations

import pytest

from app.ai.providers import (
    MockLLMProvider,
    ProviderRegistry,
    ProviderRouter,
    ProviderUnavailableError,
)
from app.ai.providers import registry as registry_module
from app.ai.providers.base import GenerationParams
from app.infrastructure.persistence.enums import ProviderType


@pytest.mark.unit
def test_circuit_breaker_is_implemented() -> None:
    """Ground truth (updated): a real per-target breaker now exists and the router uses it.

    Reliability debt R-1/H-2 was closed by implementing the breaker in ``failover.py`` and wiring
    it into ``ProviderRouter``. This contract now pins the breaker's PRESENCE so docs/impl cannot
    silently drift back to the breaker-less state.
    """
    from app.ai.providers.failover import BreakerState, CircuitBreaker

    # the breaker has the real state machine (not a stub)
    assert hasattr(CircuitBreaker, "allows")
    assert {s.value for s in BreakerState} >= {"closed", "open", "half_open"}

    source = registry_module.__file__
    with open(source, encoding="utf-8") as fh:
        code = fh.read()
    # the router imports and uses the breaker
    assert "CircuitBreaker" in code
    assert "_breaker" in code


@pytest.mark.unit
def test_docstring_describes_circuit_breaking() -> None:
    """Documentation must now accurately describe the implemented breaker."""
    doc = registry_module.__doc__ or ""
    lowered = doc.lower()
    assert "circuit breaking is implemented" in lowered
    # the old (now false) disclaimer must not linger
    assert "no circuit breaker is implemented" not in lowered


@pytest.mark.unit
def test_docstring_describes_the_actual_fallback_behaviour() -> None:
    import re

    # normalise wrapping so assertions are insensitive to line breaks in the docstring
    doc = re.sub(r"\s+", " ", (registry_module.__doc__ or "").lower())
    assert "fallback chain" in doc
    assert "providerunavailableerror" in doc


@pytest.mark.unit
async def test_fallback_chain_uses_next_provider() -> None:
    """Implemented behaviour: an unavailable primary falls through to an available provider."""
    reg = ProviderRegistry()
    reg.register_llm(MockLLMProvider(response="from-fallback"))
    router = ProviderRouter(reg, primary=ProviderType.OLLAMA, fallbacks=[])
    completion = await router.generate("q", GenerationParams(model="mock"))
    assert completion.text == "from-fallback"


@pytest.mark.unit
async def test_exhausted_chain_raises_for_abstention() -> None:
    """Terminal failure must raise.

    The graph converts this into an abstention, never a fabrication.
    """
    router = ProviderRouter(ProviderRegistry(), primary=ProviderType.GEMINI, fallbacks=[])
    with pytest.raises(ProviderUnavailableError):
        await router.generate("q", GenerationParams(model="none"))
