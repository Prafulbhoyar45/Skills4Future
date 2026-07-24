"""Configuration foundation (LLD §9).

Exposes the typed settings object and the deterministic loader. Configuration is
loaded ONCE at the composition root, validated (fail-fast), then injected — no
module reads environment variables ad hoc (LLD §9.1, §12).
"""

from app.config.settings import (
    AISettings,
    DatabaseSettings,
    KnowledgeSettings,
    ObservabilitySettings,
    SecuritySettings,
    ServerSettings,
    Settings,
    get_settings,
)

__all__ = [
    "Settings",
    "DatabaseSettings",
    "ServerSettings",
    "SecuritySettings",
    "ObservabilitySettings",
    "KnowledgeSettings",
    "AISettings",
    "get_settings",
]
