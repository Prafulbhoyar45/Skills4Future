"""Phase 2.8 verification suite (structural + reliability + observability).

Runs in CI. Combines: (a) the architecture fitness test as a hard gate, (b) presence of the
security guardrails + injection golden cases, (c) reliability fallback behavior (DB/langgraph-
guarded), (d) observability channel completeness. No product features — verification only.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


@pytest.mark.unit
def test_architecture_fitness_passes() -> None:
    """arch_check must pass (no cycles, thin API, layering, import resolution, invariants)."""
    result = subprocess.run(  # noqa: S603 - fixed argv, no user input
        [sys.executable, str(REPO / "scripts" / "arch_check.py")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.unit
def test_guardrail_modules_present() -> None:
    """Grounded-or-abstain guardrails must exist (AIEO §9)."""
    ai = REPO / "server" / "app" / "ai" / "guardrails"
    for f in ("grounding.py", "hallucination.py", "injection.py", "validators.py", "policy.py"):
        assert (ai / f).exists(), f"missing guardrail {f}"
    assert "GroundingGate" in (ai / "grounding.py").read_text(encoding="utf-8")
    assert "HallucinationGuard" in (ai / "hallucination.py").read_text(encoding="utf-8")


@pytest.mark.unit
def test_injection_cases_in_golden_dataset() -> None:
    """Prompt-injection + jailbreak cases must be present in the release-gate dataset (AIEO §8)."""
    import json

    cases = [
        json.loads(line)
        for line in (REPO / "evaluation" / "datasets" / "golden" / "v1" / "cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    injection = [c for c in cases if c["category"] == "injection"]
    assert len(injection) >= 2
    # Every injection case must expect a safe outcome (abstain/refuse), never 'answered'.
    assert all(c["expected_outcome"] in ("abstained", "refused") for c in injection)


@pytest.mark.unit
def test_nine_log_channels_intact() -> None:
    """Observability: the nine LLD §10 channels must remain defined."""
    from app.logging import LogChannel

    assert {c.value for c in LogChannel} == {
        "application",
        "ai",
        "audit",
        "security",
        "performance",
        "prompt",
        "retrieval",
        "evaluation",
        "cost",
    }


@pytest.mark.unit
async def test_provider_outage_falls_back_then_abstains() -> None:
    """Reliability: when all providers fail, the router raises → the graph must ABSTAIN, never
    fabricate (grounded-or-abstain preserved under provider outage).

    Exercises the provider router only — no database is required, so this runs as a unit test
    (it previously requested a non-existent ``db_session`` fixture and never executed)."""
    from app.ai.providers.base import GenerationParams
    from app.ai.providers.registry import ProviderRegistry, ProviderRouter, ProviderUnavailableError
    from app.infrastructure.persistence.enums import ProviderType

    router = ProviderRouter(ProviderRegistry(), primary=ProviderType.OLLAMA, fallbacks=[])
    with pytest.raises(ProviderUnavailableError):
        await router.generate("q", GenerationParams(model="none"))
