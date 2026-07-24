"""Health framework (AICD §4.9, HLD §14). Aggregates dependency health for readiness.

No AI health here (AI phase, AIEO §12).
"""

from app.health.checks import (
    ComponentHealth,
    ComponentStatus,
    HealthReport,
    check_configuration,
    check_readiness,
)

# ComponentHealth is part of the public surface (HealthReport.components is list[ComponentHealth]);
# exporting it is additive and backward compatible.
__all__ = [
    "ComponentHealth",
    "ComponentStatus",
    "HealthReport",
    "check_configuration",
    "check_readiness",
]
