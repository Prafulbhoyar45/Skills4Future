"""Administration routers (AICD §4.6–§4.10). READ-ONLY status/metadata. No infra mutation.

Thin — reads config/metrics/flags/provider-status/evaluation-status. Admin-only. Health &
version live at the framework level (Phase 2.3): ``/api/v1/health``, ``/api/v1/version``.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.v1.dependencies import require_roles
from app.api.v1.schemas.admin import (
    ConfigMetadataSchema,
    EvaluationStatusSchema,
    FeatureFlagSchema,
    MetricsSummarySchema,
    ProviderStatusListSchema,
    ProviderStatusSchema,
)
from app.api.v1.security import Principal
from app.config import get_settings
from app.infrastructure.persistence.enums import RoleType
from app.observability import get_metrics

router = APIRouter(prefix="/admin", tags=["admin"])
_ADMIN = require_roles(RoleType.ADMINISTRATOR)


@router.get(
    "/config",
    response_model=ConfigMetadataSchema,
    operation_id="getConfigMetadata",
    summary="Configuration metadata",
)
async def config_metadata(principal: Annotated[Principal, Depends(_ADMIN)]) -> ConfigMetadataSchema:
    s = get_settings()
    return ConfigMetadataSchema(
        environment=s.environment.value,
        api_version=s.api_version,
        llm_provider=s.ai.llm_provider,
        embedding_provider=s.ai.embedding_provider,
        supported_formats=s.knowledge.supported_formats,
    )


@router.get(
    "/providers",
    response_model=ProviderStatusListSchema,
    operation_id="getProviderStatus",
    summary="LLM provider status",
)
async def provider_status(
    principal: Annotated[Principal, Depends(_ADMIN)],
) -> ProviderStatusListSchema:
    ai = get_settings().ai
    return ProviderStatusListSchema(
        active_provider=ai.llm_provider,
        fallbacks=ai.fallback_providers,
        providers=[
            ProviderStatusSchema(provider=p, healthy=True, detail="configured")
            for p in {ai.llm_provider, *ai.fallback_providers}
        ],
    )


@router.get(
    "/evaluation",
    response_model=EvaluationStatusSchema,
    operation_id="getEvaluationStatus",
    summary="AI evaluation status",
)
async def evaluation_status(
    principal: Annotated[Principal, Depends(_ADMIN)],
) -> EvaluationStatusSchema:
    # Runtime evaluation hooks exist; benchmark execution lives in the eval harness (AIEO §6).
    return EvaluationStatusSchema(
        golden_cases=0,
        regression_cases=0,
        note="Evaluation runs in the offline harness (release gate); thresholds TBC (OI-3).",
    )


@router.get(
    "/metrics",
    response_model=MetricsSummarySchema,
    operation_id="getMetricsSummary",
    summary="Metrics summary",
)
async def metrics_summary(principal: Annotated[Principal, Depends(_ADMIN)]) -> MetricsSummarySchema:
    snap = get_metrics().snapshot()
    return MetricsSummarySchema(counters=snap["counters"], histograms=snap["histograms"])  # type: ignore[arg-type]


@router.get(
    "/feature-flags",
    response_model=list[FeatureFlagSchema],
    operation_id="listFeatureFlags",
    summary="Feature flags",
)
async def feature_flags(
    principal: Annotated[Principal, Depends(_ADMIN)],
) -> list[FeatureFlagSchema]:
    flags = get_settings().feature_flags
    return [
        FeatureFlagSchema(flag=name, enabled=bool(getattr(flags, name)))
        for name in (
            "voice_channel",
            "whatsapp_channel",
            "email_channel",
            "live_agent_takeover",
            "notifications",
        )
    ]
