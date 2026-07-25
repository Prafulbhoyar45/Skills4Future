"""Workload governance — production credentials must never fund bulk work (ADR-015, TASK 8).

Incident record, 2026-07-24: a 295-question benchmark run on the serving credentials
exhausted the daily embedding quota (1000 requests) and every user query abstained for the
rest of the day. A second, independent exhaustion hit the generation provider the same way.
Neither was caused by user traffic.

Provider quotas are metered per project/key, so **credential separation is the only control
that actually works**. Scheduling, rate limiting and reviewer discipline all share the same
meter and therefore cannot prevent this.

This module makes that control executable rather than advisory: a bulk workload declares
itself, and the guard refuses to proceed on a production credential profile. It is enforced
at call time, so it protects any caller — script, cron job, notebook or future service —
not just the scripts that remembered to ask.
"""

from __future__ import annotations

from enum import Enum

from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)


class BulkWorkload(str, Enum):
    """Workloads whose volume can exhaust a provider quota."""

    BENCHMARK = "benchmark"
    BULK_INGESTION = "bulk_ingestion"
    MASS_EMBEDDING = "mass_embedding"
    REGRESSION_EVALUATION = "regression_evaluation"

    @property
    def description(self) -> str:
        return {
            BulkWorkload.BENCHMARK: "question-set benchmarking",
            BulkWorkload.BULK_INGESTION: "bulk document ingestion",
            BulkWorkload.MASS_EMBEDDING: "mass embedding / KB rebuild",
            BulkWorkload.REGRESSION_EVALUATION: "regression evaluation",
        }[self]


class ProductionQuotaProtectionError(RuntimeError):
    """Raised when a bulk workload attempts to spend the serving quota."""


def require_non_production_credentials(workload: BulkWorkload) -> None:
    """Refuse to run ``workload`` on production credentials.

    Raises ``ProductionQuotaProtectionError`` when the active credential profile is
    ``production``. The error names the exact variables to set, because the failure mode it
    prevents is a day-long outage and the remedy should not require reading source.
    """
    from app.config import CredentialProfile, get_settings

    settings = get_settings()
    profile = settings.ai.credential_profile

    if profile is not CredentialProfile.PRODUCTION:
        _log.info(
            "ai.workload.bulk_allowed",
            extra={
                "event": "ai.workload.bulk_allowed",
                "workload": workload.value,
                "credential_profile": profile.value,
            },
        )
        return

    _log.error(
        "ai.workload.blocked_on_production_credentials",
        extra={
            "event": "ai.workload.blocked_on_production_credentials",
            "workload": workload.value,
            "credential_profile": profile.value,
        },
    )
    raise ProductionQuotaProtectionError(
        f"REFUSING to run {workload.description} on the 'production' credential profile.\n"
        f"\n"
        f"On 2026-07-24 this exact pattern exhausted the daily embedding quota and took the\n"
        f"assistant offline for a day. Provider quotas are metered per key, so bulk work must\n"
        f"spend a different one.\n"
        f"\n"
        f"Run it with dedicated credentials:\n"
        f"  export S4F_AI_CREDENTIAL_PROFILE=benchmark\n"
        f"  export S4F_AI_BENCHMARK_GEMINI_API_KEY=...   # a SEPARATE provider project\n"
        f"  export S4F_AI_BENCHMARK_GROK_API_KEY=...\n"
    )


def assert_bulk_workload_allowed(workload: BulkWorkload) -> None:
    """Alias reading naturally at a call site inside library code."""
    require_non_production_credentials(workload)


__all__ = [
    "BulkWorkload",
    "ProductionQuotaProtectionError",
    "assert_bulk_workload_allowed",
    "require_non_production_credentials",
]
