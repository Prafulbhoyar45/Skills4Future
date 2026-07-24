"""Common API schemas (AICD §11). Envelope + pagination meta. Errors reuse ErrorEnvelope."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

_STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PageMeta(BaseModel):
    model_config = _STRICT
    next_cursor: str | None = None
    total: int | None = None
    limit: int = Field(default=50, ge=1, le=200)


class PrincipalSchema(BaseModel):
    model_config = _STRICT
    subject: str
    roles: list[str]
    auth_method: str
