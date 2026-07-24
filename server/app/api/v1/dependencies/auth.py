"""Authentication dependency (AICD §6).

Extracts and validates the caller from a Bearer JWT (primary) or ``X-API-Key`` (secondary),
producing a :class:`Principal`. JWT validation is DB-free; the API-key path queries the DB.
No business authorization here — only identity establishment (that is authz.py).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SessionDep
from app.api.v1.security import ApiKeyValidator, JWTValidator, Principal
from app.exceptions.errors import AuthenticationError

# Declared for OpenAPI (documents the schemes); enforcement is in the dependency below.
_bearer = HTTPBearer(auto_error=False, scheme_name="bearerAuth")
_api_key = APIKeyHeader(name="X-API-Key", auto_error=False, scheme_name="apiKey")


async def get_current_principal(
    request: Request,
    session: SessionDep,
) -> Principal:
    """Resolve the authenticated principal (401 if absent/invalid)."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        return JWTValidator().validate(token)

    api_key = request.headers.get("x-api-key")
    if api_key:
        return await ApiKeyValidator(session).validate(api_key)

    raise AuthenticationError("Authentication required.", code="auth.missing_credentials")


PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
