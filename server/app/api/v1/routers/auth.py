"""Auth router — the login endpoint (AICD §6).

THIN: find user by email → verify password (existing hasher) → mint the existing JWT
(``sign_access_token``) → return. No new auth abstraction, JWT, or RBAC. Reuses the existing
User table, password hashing, and JWT service. Never returns or logs the password hash.
"""
from __future__ import annotations

from sqlalchemy import select

from fastapi import APIRouter

from app.api.deps import SessionDep
from app.api.v1.schemas.auth import LoginRequest, LoginResponse, LoginUser
from app.api.v1.security import sign_access_token
from app.config import get_settings
from app.exceptions.errors import AuthenticationError, AuthorizationError
from app.infrastructure.persistence.models.identity import User
from app.security.password import verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# Dummy hash so an unknown email costs the same work as a real one (reduces user enumeration
# via timing / response differences). Value is irrelevant; it never matches.
_DUMMY_HASH = "pbkdf2_sha256$240000$" + "00" * 16 + "$" + "00" * 32


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, session: SessionDep) -> LoginResponse:
    user = (
        await session.execute(select(User).where(User.email == body.email))
    ).scalar_one_or_none()

    stored = user.credential.password_hash if user and user.credential else None
    # Always verify (dummy hash when no user) → constant-time-ish, same 401 for both cases.
    if not verify_password(body.password, stored or _DUMMY_HASH) or user is None:
        raise AuthenticationError("Invalid email or password.", code="auth.invalid_credentials")

    if not user.is_active:
        raise AuthorizationError("User account is inactive.", code="auth.inactive")

    roles = [ur.role.key for ur in user.roles]
    if not roles:
        raise AuthorizationError("User has no assigned role.", code="auth.no_roles")

    token = sign_access_token(subject=user.email, roles=roles, user_id=user.id)
    return LoginResponse(
        access_token=token,
        token_type="Bearer",
        expires_in=get_settings().security.access_token_ttl_seconds,
        user=LoginUser(
            id=str(user.id),
            name=user.display_name or user.email,
            email=user.email,
            role=roles[0].value if roles else None,
        ),
    )
