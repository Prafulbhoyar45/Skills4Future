"""Knowledge API DTOs (AICD §4.4/§4.5, §11). Delegate to Phase 2.4 services. No embedding."""

from __future__ import annotations

import base64
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

_STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterDocumentRequest(BaseModel):
    model_config = _STRICT
    title: str = Field(min_length=1, max_length=500)
    content_type: str = Field(examples=["text/plain", "application/pdf"])
    language: str = Field(default="en", max_length=16)
    role_scopes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    source_authority: str | None = None
    content_base64: str = Field(description="Base64-encoded document bytes")

    @field_validator("content_base64")
    @classmethod
    def _valid_b64(cls, v: str) -> str:
        try:
            base64.b64decode(v, validate=True)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("content_base64 is not valid base64") from exc
        return v

    def decoded(self) -> bytes:
        return base64.b64decode(self.content_base64, validate=True)


class UploadInitResponse(BaseModel):
    model_config = _STRICT
    reservation_id: uuid.UUID
    max_file_size_bytes: int
    supported_formats: list[str]


class DocumentSchema(BaseModel):
    model_config = _STRICT
    id: uuid.UUID
    title: str
    source_format: str
    storage_ref: str | None = None
    created_at: datetime


class RegistrationResultSchema(BaseModel):
    model_config = _STRICT
    status: str = Field(examples=["registered", "duplicate", "rejected"])
    document_id: uuid.UUID | None = None
    document_version_id: uuid.UUID | None = None
    errors: list[str] = Field(default_factory=list)


class DocumentVersionSchema(BaseModel):
    model_config = _STRICT
    id: uuid.UUID
    kb_version_id: uuid.UUID
    state: str
    approved_at: datetime | None = None


class KBVersionSchema(BaseModel):
    model_config = _STRICT
    id: uuid.UUID
    version_number: int
    is_active: bool
    created_at: datetime


class ApprovalActionRequest(BaseModel):
    model_config = _STRICT
    action: str = Field(examples=["submit_for_review", "approve", "reject", "archive"])
    reason: str | None = Field(default=None, max_length=1000)
