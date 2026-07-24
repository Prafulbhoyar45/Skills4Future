"""Framework response DTOs (AICD §11). Health + version only in Phase 2.3."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LivenessResponse(BaseModel):
    status: str = Field(default="alive", examples=["alive"])


class ComponentHealthSchema(BaseModel):
    name: str = Field(examples=["database"])
    status: str = Field(examples=["up", "down", "degraded"])
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str = Field(examples=["up", "degraded", "down"])
    components: list[ComponentHealthSchema] = Field(default_factory=list)


class VersionResponse(BaseModel):
    name: str = Field(examples=["skills4future-chat-agent"])
    version: str = Field(examples=["0.1.0"])
    api_version: str = Field(examples=["v1"])
    environment: str = Field(examples=["development"])
