"""Reference-data seeds (EDD §9 seed foundation).

Seeds ONLY non-sensitive reference data required for the system to operate:
system roles, base permissions, the RBAC map (SRS §9), the default language,
the approved-provider registry, structural config defaults, and feature flags (OFF).

**No demo users** and no sensitive data (per phase constraints). Seeding is
**idempotent** — safe to run repeatedly (checks existence before insert).

The RBAC map encodes the SRS §9 permission matrix. Content authorization (role-scoped
retrieval) is enforced later via chunk metadata + RLS — this only seeds action-level
RBAC (EDD §8). Numeric AI thresholds are TBC (ARB OI-3); config defaults here are
structural placeholders clearly marked.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import (
    ConfigValueType,
    ProviderType,
    RoleType,
)
from app.infrastructure.persistence.models.governance import SystemConfiguration
from app.infrastructure.persistence.models.identity import Permission, Role, RolePermission
from app.infrastructure.persistence.models.language import LanguageMetadata

# --- Base permissions (action-level; EDD §8) ---
PERMISSIONS: dict[str, str] = {
    "chat.ask": "Ask questions to the assistant",
    "chat.rate": "Rate an answer / give feedback",
    "escalation.create": "Create an escalation",
    "escalation.handle": "Receive/handle escalations",
    "kb.read": "Read approved knowledge base content (via retrieval)",
    "kb.manage": "Ingest, approve, version, and expire KB content",
    "users.manage": "Manage users and role assignments",
    "analytics.view_detailed": "View detailed analytics (may include PII)",
    "analytics.view_aggregate": "View aggregate, PII-free analytics",
    "config.manage": "Manage feature flags and system configuration",
}

# --- RBAC map (SRS §9 permission matrix) ---
ROLE_PERMISSIONS: dict[RoleType, list[str]] = {
    RoleType.STUDENT: ["chat.ask", "chat.rate", "escalation.create", "kb.read"],
    RoleType.TRAINER: [
        "chat.ask",
        "chat.rate",
        "escalation.create",
        "kb.read",
        "analytics.view_aggregate",
    ],
    RoleType.ADMINISTRATOR: list(PERMISSIONS.keys()),  # all
    RoleType.STAKEHOLDER: ["chat.ask", "chat.rate", "analytics.view_aggregate"],
    RoleType.SUPPORT_AGENT: [  # reserved (ARB OI-7)
        "chat.ask",
        "kb.read",
        "escalation.handle",
    ],
}

# --- Languages (OI-1 TBC): seed the default only; others added when the set is ratified ---
LANGUAGES: list[tuple[str, str, bool]] = [
    ("en", "English", True),  # (code, name, is_default)
]

# --- Approved-provider registry (AIEO §10) — stored as config (no separate entity) ---
APPROVED_PROVIDERS = [p.value for p in ProviderType]

# --- Structural config defaults. Numeric AI thresholds are TBC (OI-3). ---
CONFIG_DEFAULTS: list[tuple[str, ConfigValueType, str, str]] = [
    # (key, type, value, description)
    (
        "ai.approved_providers",
        ConfigValueType.JSON,
        str(APPROVED_PROVIDERS).replace("'", '"'),
        "Approved LLM providers (AIEO §10)",
    ),
    ("ai.default_language", ConfigValueType.STRING, "en", "Default/fallback language (EDD §15)"),
    # Placeholders — MUST be ratified before the AI phase (ARB OI-3).
    (
        "ai.confidence_threshold",
        ConfigValueType.FLOAT,
        "0.0",
        "[TBC OI-3] Abstention confidence threshold — placeholder, not ratified",
    ),
    (
        "ai.retrieval_top_k",
        ConfigValueType.INTEGER,
        "0",
        "[TBC OI-3] Retrieval top-k — placeholder, not ratified",
    ),
]

# --- Feature flags (persisted mirror; all OFF — HLD §19) ---
FEATURE_FLAGS_OFF = [
    "voice_channel",
    "whatsapp_channel",
    "email_channel",
    "live_agent_takeover",
    "notifications",
]


async def seed_reference_data(session: AsyncSession) -> None:
    """Idempotently seed all reference data. Safe to run multiple times."""
    await _seed_permissions(session)
    await _seed_roles_and_map(session)
    await _seed_languages(session)
    await _seed_config_defaults(session)
    # Feature flags are also mirrored in config storage in a later step; the runtime
    # source of truth remains typed settings (LLD §9), all default OFF.


async def _seed_permissions(session: AsyncSession) -> None:
    existing = set((await session.execute(select(Permission.code))).scalars().all())
    for code, desc in PERMISSIONS.items():
        if code not in existing:
            session.add(Permission(code=code, description=desc))
    await session.flush()


async def _seed_roles_and_map(session: AsyncSession) -> None:
    roles = {r.key: r for r in (await session.execute(select(Role))).scalars().all()}
    perms = {p.code: p for p in (await session.execute(select(Permission))).scalars().all()}

    for role_key in RoleType:
        if role_key not in roles:
            role = Role(key=role_key, description=f"{role_key.value} role")
            session.add(role)
            roles[role_key] = role
    await session.flush()

    # Map role→permission (idempotent).
    existing_pairs = {
        (rp.role_id, rp.permission_id)
        for rp in (await session.execute(select(RolePermission))).scalars().all()
    }
    for role_key, codes in ROLE_PERMISSIONS.items():
        role = roles[role_key]
        for code in codes:
            perm = perms.get(code)
            if perm is None:
                continue
            if (role.id, perm.id) not in existing_pairs:
                session.add(RolePermission(role_id=role.id, permission_id=perm.id))
    await session.flush()


async def _seed_languages(session: AsyncSession) -> None:
    existing = set((await session.execute(select(LanguageMetadata.code))).scalars().all())
    for code, name, is_default in LANGUAGES:
        if code not in existing:
            session.add(
                LanguageMetadata(code=code, name=name, is_active=True, is_default=is_default)
            )
    await session.flush()


async def _seed_config_defaults(session: AsyncSession) -> None:
    existing = set((await session.execute(select(SystemConfiguration.key))).scalars().all())
    for key, vtype, value, desc in CONFIG_DEFAULTS:
        if key not in existing:
            session.add(
                SystemConfiguration(
                    key=key,
                    version=1,
                    value_type=vtype,
                    value=value,
                    is_active=True,
                    description=desc,
                )
            )
    await session.flush()
