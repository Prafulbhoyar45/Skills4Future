"""Auth schemas (login). Request/response contracts only — no business logic."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

_STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)
# Lightweight email shape check (email-validator/EmailStr is not a project dependency).
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginRequest(BaseModel):
    model_config = _STRICT
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("email")
    @classmethod
    def _valid_email(cls, v: str) -> str:
        if not _EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address.")
        return v.lower()


class LoginUser(BaseModel):
    model_config = _STRICT
    id: str
    name: str
    email: str
    role: str | None = None


class LoginResponse(BaseModel):
    model_config = _STRICT
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: LoginUser


__all__ = ["LoginRequest", "LoginResponse", "LoginUser"]
