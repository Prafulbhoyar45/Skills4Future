"""Framework DTOs / response schemas (AICD §11). Phase 2.3: health + meta only.

Business DTOs live here in later phases. The canonical error envelope lives in
``app.exceptions.error_response`` (AICD §12) and is reused, not redefined.
"""

from app.api.dto.common import (
    ComponentHealthSchema,
    HealthResponse,
    LivenessResponse,
    VersionResponse,
)

__all__ = [
    "ComponentHealthSchema",
    "HealthResponse",
    "LivenessResponse",
    "VersionResponse",
]
