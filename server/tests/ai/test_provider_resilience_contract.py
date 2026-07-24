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
def test_no_circuit_breaker_is_implemented() -> None:
    """Ground truth: there is no breaker in this module."""
    source = registry_module.__file__
    with open(source, encoding="utf-8") as fh:
        code = fh.read()
    # A real breaker would need state; assert none of the usual machinery exists.
    assert "class CircuitBreaker" not in code
    assert "half_open" not in code
    assert "_failure_count" not in code


@pytest.mark.unit
def test_docstring_does_not_claim_circuit_breaking() -> None:
    """Documentation must not advertise behaviour the code does not implement."""
    doc = registry_module.__doc__ or ""
    lowered = doc.lower()
    assert (
        "no circuit breaker is implemented" in lowered
    ), "the module must state explicitly that no breaker exists"
    # the historical false claim must not reappear as an assertion of capability
    assert "manages the fallback chain + circuit-breaking" not in lowered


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
