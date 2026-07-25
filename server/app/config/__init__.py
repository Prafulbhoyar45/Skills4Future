"""Configuration foundation (LLD §9).

Exposes the typed settings object and the deterministic loader. Configuration is
loaded ONCE at the composition root, validated (fail-fast), then injected — no
module reads environment variables ad hoc (LLD §9.1, §12).
"""

from app.config.settings import (
    AISettings,
    CredentialProfile,
    DatabaseSettings,
    Environment,
    KnowledgeSettings,
    ObservabilitySettings,
    SecuritySettings,
    ServerSettings,
    Settings,
    credential_fingerprint,
    get_settings,
)

__all__ = [
    "AISettings",
    "CredentialProfile",
    "DatabaseSettings",
    "Environment",
    "KnowledgeSettings",
    "ObservabilitySettings",
    "SecuritySettings",
    "ServerSettings",
    "Settings",
    "credential_fingerprint",
    "get_settings",
]
