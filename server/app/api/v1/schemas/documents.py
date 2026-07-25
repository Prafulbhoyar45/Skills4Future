"""Document Intelligence API DTOs (Pydantic v2, strict). Thin transport types over the
already-verified document engine — no logic here."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

_STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DocumentUploadResponse(BaseModel):
    model_config = _STRICT
    document_id: uuid.UUID
    filename: str
    format: str
    pages: int
    chunks: int
    size_bytes: int
    language: str | None = None
    status: str = "ready"
    scanned_image_only: bool = False
    processing_time_ms: int


class DocumentListItem(BaseModel):
    model_config = _STRICT
    document_id: uuid.UUID
    name: str
    format: str
    pages: int
    chunks: int
    status: str
    scanned_image_only: bool


class DocumentListResponse(BaseModel):
    model_config = _STRICT
    documents: list[DocumentListItem] = Field(default_factory=list)


class DocumentCitationSchema(BaseModel):
    model_config = _STRICT
    doc_name: str
    page: int | None = None
    section: str | None = None
    chunk_ref: str
    score: float


class KbCitationSchema(BaseModel):
    model_config = _STRICT
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    kb_version_id: uuid.UUID | None = None


class DocumentChatRequest(BaseModel):
    model_config = _STRICT
    question: str = Field(min_length=1, max_length=8000)
    document_ids: list[uuid.UUID] | None = None   # None = every doc in the session
    language: str | None = Field(default=None, max_length=8)
    include_knowledge_base: bool = False          # true = combined KB + document mode
    stream: bool = False

    @field_validator("language")
    @classmethod
    def _lang(cls, v: str | None) -> str | None:
        if v and v.lower() not in ("en", "hi", "gu"):
            raise ValueError("language must be one of en, hi, gu")
        return v.lower() if v else v


class DocumentChatResponse(BaseModel):
    model_config = _STRICT
    answer: str
    source: str                    # uploaded_document | combined
    grounded: bool
    abstained: bool
    confidence: float
    language: str
    abstention_reason: str | None = None
    citations: list[DocumentCitationSchema] = Field(default_factory=list)
    kb_citations: list[KbCitationSchema] = Field(default_factory=list)
    provider: str | None = None
    model: str | None = None


class DocumentSummarizeRequest(BaseModel):
    model_config = _STRICT
    document_ids: list[uuid.UUID] | None = None
    language: str | None = Field(default=None, max_length=8)
    style: str = Field(default="executive")  # executive | key_points | action_items

    @field_validator("style")
    @classmethod
    def _style(cls, v: str) -> str:
        if v not in ("executive", "key_points", "action_items"):
            raise ValueError("style must be executive, key_points, or action_items")
        return v
