"""Pre-flight incident detection — catch provider failures before users do.

Every check below corresponds to a failure mode that actually occurred on 2026-07-24 or
that the post-incident audit proved was reachable. Run it as a deploy gate and on a
schedule; a non-zero exit means users would be affected (or soon will be).

    python -m scripts.preflight_check            # full run
    python -m scripts.preflight_check --no-quota # skip checks that spend quota

Exit codes: 0 = all clear · 1 = FAIL (user impact) · 2 = WARN only.

Quota cost: one embedding request and ~40 generation tokens, unless --no-quota is given.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"


class Results:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []

    def add(self, check: str, status: str, detail: str = "") -> None:
        self.rows.append((check, status, detail))

    @property
    def failed(self) -> list[tuple[str, str, str]]:
        return [r for r in self.rows if r[1] == FAIL]

    @property
    def warned(self) -> list[tuple[str, str, str]]:
        return [r for r in self.rows if r[1] == WARN]


async def check_configuration(res: Results) -> None:
    """Mock provider enabled · provider mismatch · credential profile."""
    from app.config import CredentialProfile, Environment, get_settings

    s = get_settings()
    ai = s.ai

    if ai.allow_mock_embeddings:
        status = FAIL if s.environment is Environment.PRODUCTION else WARN
        res.add(
            "mock_provider_enabled",
            status,
            f"S4F_AI_ALLOW_MOCK_EMBEDDINGS=true (environment={s.environment.value})",
        )
    else:
        res.add("mock_provider_enabled", PASS, "disabled")

    from app.core.boot_validation import (
        SUPPORTED_EMBEDDING_PROVIDERS,
        SUPPORTED_GENERATION_PROVIDERS,
    )

    res.add(
        "embedding_provider_supported",
        PASS if ai.embedding_provider in SUPPORTED_EMBEDDING_PROVIDERS else FAIL,
        ai.embedding_provider,
    )
    res.add(
        "generation_provider_supported",
        PASS if ai.llm_provider in SUPPORTED_GENERATION_PROVIDERS else FAIL,
        ai.llm_provider,
    )
    if s.environment is Environment.PRODUCTION:
        ok = ai.credential_profile is CredentialProfile.PRODUCTION
        res.add(
            "credential_profile_matches_environment",
            PASS if ok else FAIL,
            ai.credential_profile.value,
        )
    else:
        res.add(
            "credential_profile_matches_environment",
            PASS,
            f"{s.environment.value}/{ai.credential_profile.value}",
        )


async def check_vector_space(res: Results) -> None:
    """Embedding provider/model mismatch against the stored vectors."""
    from app.core.boot_validation import BootValidationResult, validate_vector_space_compatibility

    tmp = BootValidationResult()
    await validate_vector_space_compatibility(tmp)
    name, status, detail = tmp.checks[-1]
    res.add(
        "vector_space_compatible", {"pass": PASS, "fail": FAIL, "skip": WARN}[status], detail or ""
    )


async def check_embedding_endpoint_exists(res: Results) -> None:
    """Missing embedding endpoint — the Groq case: a chat provider has no embeddings."""
    from app.config import get_settings

    ai = get_settings().ai
    if ai.embedding_provider == "grok":
        res.add(
            "embedding_endpoint_exists",
            FAIL,
            "Groq/xAI exposes no embeddings endpoint (verified 404 model_not_found)",
        )
        return
    res.add("embedding_endpoint_exists", PASS, f"{ai.embedding_provider} provides embeddings")


async def check_provider_reachability(res: Results) -> None:
    """Provider unavailable / credential invalid — quota-free probes."""
    from app.health.providers import probe_embedding_capability, probe_generation_capability

    for label, probe in (
        ("embedding_provider_reachable", probe_embedding_capability),
        ("generation_provider_reachable", probe_generation_capability),
    ):
        ok, detail = probe()
        res.add(label, PASS if ok else FAIL, detail or "reachable; configured model offered")


async def check_quota(res: Results) -> None:
    """Gemini and Groq quota exhaustion — requires one real call each."""
    from app.core.boot_validation import (
        BootValidationResult,
        verify_embedding_capability,
        verify_generation_capability,
    )

    for label, fn in (
        ("gemini_embedding_quota", verify_embedding_capability),
        ("groq_generation_quota", verify_generation_capability),
    ):
        tmp = BootValidationResult()
        await fn(tmp)
        _, status, detail = tmp.checks[-1]
        res.add(label, {"pass": PASS, "warn": FAIL, "fail": FAIL}[status], detail or "available")


async def check_readiness_truthfulness(res: Results) -> None:
    """Readiness lying — READY must never coexist with a DOWN dependency."""
    from app.health import ComponentStatus, check_readiness

    report = await check_readiness()
    down = [c.name for c in report.components if c.status is ComponentStatus.DOWN]
    if report.is_ready and down:
        res.add("readiness_truthful", FAIL, f"reports READY while these are DOWN: {down}")
        return
    res.add("readiness_truthful", PASS, f"overall={report.status.value}; down={down or 'none'}")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-quota", action="store_true", help="skip checks that consume provider quota"
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()

    res = Results()
    await check_configuration(res)
    await check_embedding_endpoint_exists(res)
    await check_vector_space(res)
    await check_provider_reachability(res)
    if not args.no_quota:
        await check_quota(res)
    await check_readiness_truthfulness(res)

    if args.json:
        print(
            json.dumps([{"check": c, "status": s, "detail": d} for c, s, d in res.rows], indent=2)
        )
    else:
        print(f"{'CHECK':38} {'STATUS':6} DETAIL")
        print("-" * 100)
        for check, status, detail in res.rows:
            print(f"{check:38} {status:6} {detail[:56]}")
        print("-" * 100)
        print(f"{len(res.rows)} checks · {len(res.failed)} FAIL · {len(res.warned)} WARN")

    if res.failed:
        return 1
    return 2 if res.warned else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
