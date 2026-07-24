"""Health & readiness routes (AICD §4.9, HLD §14).

* ``GET /health``       — overall health (readiness summary), public.
* ``GET /health/live``  — liveness (process up), public.
* ``GET /health/ready`` — readiness incl. dependencies (DB), internal probe.

These are the ONLY endpoints in Phase 2.3 besides version metadata. No AI health.
"""

from __future__ import annotations

from fastapi import APIRouter, Response

from app.api.dto.common import ComponentHealthSchema, HealthResponse, LivenessResponse
from app.health import ComponentStatus, check_readiness

router = APIRouter(tags=["health"])


def _to_response(report) -> HealthResponse:  # type: ignore[no-untyped-def]
    return HealthResponse(
        status=report.status.value,
        components=[
            ComponentHealthSchema(name=c.name, status=c.status.value, detail=c.detail)
            for c in report.components
        ],
    )


@router.get(
    "/health", response_model=HealthResponse, operation_id="getHealth", summary="Overall health"
)
async def health() -> HealthResponse:
    report = await check_readiness(include_database=True)
    return _to_response(report)


@router.get(
    "/health/live",
    response_model=LivenessResponse,
    operation_id="getLiveness",
    summary="Liveness probe",
)
async def liveness() -> LivenessResponse:
    # Liveness = the process can serve requests. No dependency checks (AICD §4.9).
    return LivenessResponse(status="alive")


@router.get(
    "/health/ready",
    response_model=HealthResponse,
    operation_id="getReadiness",
    summary="Readiness probe",
)
async def readiness(response: Response) -> HealthResponse:
    report = await check_readiness(include_database=True)
    # 503 when not ready so orchestrators/LB gate traffic correctly (SIDA §11).
    if report.status is ComponentStatus.DOWN:
        response.status_code = 503
    return _to_response(report)
