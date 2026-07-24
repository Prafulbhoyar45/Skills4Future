"""JWT validation + signing (AICD §6).

Validates Bearer JWTs (signature, issuer, audience, expiry) and maps claims → Principal.
HS256 by default; RS256/OIDC federation is a [TBC] seam (OI-6) behind the same validator
interface. A signing helper is provided for dev/tests to mint tokens — token issuance
endpoints (login) belong to a later user-management phase (not this phase).

Secrets are vault-injected in production (SIDA §5) — never in code/logs.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.api.v1.security.principal import Principal
from app.config import get_settings
from app.exceptions.errors import AuthenticationError
from app.infrastructure.persistence.enums import RoleType


class JWTValidator:
    """Verifies a JWT and builds a Principal from its claims."""

    def validate(self, token: str) -> Principal:
        sec = get_settings().security
        try:
            claims = jwt.decode(
                token,
                sec.jwt_secret,
                algorithms=[sec.jwt_algorithm],
                audience=sec.jwt_audience,
                issuer=sec.jwt_issuer,
                options={"require": ["exp", "sub"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationError("Token expired.", code="auth.token_expired") from exc
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError("Invalid token.", code="auth.invalid_token") from exc

        roles = _parse_roles(claims.get("roles", []))
        if not roles:
            raise AuthenticationError("Token has no valid roles.", code="auth.no_roles")
        return Principal(
            subject=str(claims["sub"]),
            roles=roles,
            user_id=_as_uuid(claims.get("uid")),
            tenant_id=_as_uuid(claims.get("tid")),
            auth_method="jwt",
            scopes=frozenset(claims.get("scopes", [])),
        )


def sign_access_token(
    *,
    subject: str,
    roles: list[RoleType],
    user_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
    scopes: list[str] | None = None,
) -> str:
    """Mint an access token (dev/test helper; production issuance is a later phase)."""
    sec = get_settings().security
    now = datetime.now(timezone.utc)
    claims = {
        "sub": subject,
        "iss": sec.jwt_issuer,
        "aud": sec.jwt_audience,
        "iat": now,
        "exp": now + timedelta(seconds=sec.access_token_ttl_seconds),
        "roles": [r.value for r in roles],
        "uid": str(user_id) if user_id else None,
        "tid": str(tenant_id) if tenant_id else None,
        "scopes": scopes or [],
    }
    return jwt.encode(claims, sec.jwt_secret, algorithm=sec.jwt_algorithm)


def _parse_roles(raw: object) -> list[RoleType]:
    roles: list[RoleType] = []
    if isinstance(raw, list):
        for item in raw:
            try:
                roles.append(RoleType(item))
            except ValueError:
                continue
    return roles


def _as_uuid(value: object) -> uuid.UUID | None:
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None
