"""Version / metadata route (AICD §4.10). Public, cacheable reference data."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.api.dto.common import VersionResponse

router = APIRouter(tags=["meta"])


@router.get(
    "/version", response_model=VersionResponse, operation_id="getVersion", summary="Service version"
)
async def version(settings: SettingsDep) -> VersionResponse:
    return VersionResponse(
        name=settings.app_name,
        version=settings.app_version,
        api_version=settings.api_version,
        environment=settings.environment.value,
    )
