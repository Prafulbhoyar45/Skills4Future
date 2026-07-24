"""API key authentication (AICD §6, §13).

Validates an ``X-API-Key`` against the hashed ``api_keys`` table (Phase 2.2). Keys are stored
hashed (never raw); the incoming key is hashed and looked up. Requires a DB session (so this
path is only exercised in DB-backed tests). Roles are resolved from the key owner's roles.
"""

from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.security.principal import Principal
from app.exceptions.errors import AuthenticationError
from app.infrastructure.persistence.enums import ApiKeyStatus, RoleType
from app.infrastructure.persistence.models import ApiKey, UserRole


def _hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class ApiKeyValidator:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def validate(self, raw_key: str) -> Principal:
        key_hash = _hash_key(raw_key)
        stmt = select(ApiKey).where(
            ApiKey.key_hash == key_hash, ApiKey.status == ApiKeyStatus.ACTIVE
        )
        api_key = (await self._session.execute(stmt)).scalars().first()
        if api_key is None:
            raise AuthenticationError("Invalid API key.", code="auth.invalid_api_key")

        role_rows = (
            (
                await self._session.execute(
                    select(UserRole.role_id).where(UserRole.user_id == api_key.user_id)
                )
            )
            .scalars()
            .all()
        )
        roles = await self._resolve_roles(role_rows)
        return Principal(
            subject=str(api_key.user_id),
            roles=roles or [RoleType.STUDENT],
            user_id=api_key.user_id,
            auth_method="api_key",
        )

    async def _resolve_roles(self, role_ids: list) -> list[RoleType]:  # type: ignore[type-arg]
        from app.infrastructure.persistence.models import Role

        if not role_ids:
            return []
        rows = (
            (await self._session.execute(select(Role.key).where(Role.id.in_(role_ids))))
            .scalars()
            .all()
        )
        return list(rows)
