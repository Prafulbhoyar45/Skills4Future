"""Chat DTOs (AICD §4.3, §5, §11). Pydantic v2, strict."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

_STRICT = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChatRequest(BaseModel):
    model_config = _STRICT
    content: str = Field(min_length=1, max_length=8000, examples=["How do I enroll?"])
    language: str | None = Field(default=None, max_length=16, examples=["en"])
    conversation_id: uuid.UUID | None = None
    client_message_id: str = Field(min_length=1, max_length=128, description="Idempotency key")

    @field_validator("language")
    @classmethod
    def _lang_code(cls, v: str | None) -> str | None:
        if v and not v.replace("-", "").isalpha():
            raise ValueError("language must be an ISO code")
        return v.lower() if v else v


class CitationSchema(BaseModel):
    model_config = _STRICT
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    kb_version_id: uuid.UUID
    rank: int | None = None


class ChatResponse(BaseModel):
    model_config = _STRICT
    outcome: str = Field(examples=["answered", "abstained", "refused"])
    answer: str
    language: str
    confidence: float
    # Hybrid Chat Mode: where an ANSWERED response came from. "knowledge_base" answers carry
    # citations; "general_ai" answers never do. Lets the UI badge the two distinctly.
    answer_source: str = Field(default="knowledge_base", examples=["knowledge_base", "general_ai"])
    citations: list[CitationSchema] = Field(default_factory=list)
    kb_version_id: uuid.UUID | None = None
    prompt_version: str | None = None
    model: str | None = None
    provider: str | None = None
    abstained: bool = False
    abstention_reason: str | None = None
    conversation_id: uuid.UUID | None = None
    message_id: uuid.UUID | None = None
    correlation_id: str | None = None


class ChatFeedbackRequest(BaseModel):
    model_config = _STRICT
    message_id: uuid.UUID
    rating: str = Field(examples=["up", "down"])
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("rating")
    @classmethod
    def _rating(cls, v: str) -> str:
        if v not in ("up", "down"):
            raise ValueError("rating must be 'up' or 'down'")
        return v


class FeedbackResponse(BaseModel):
    model_config = _STRICT
    status: str = "recorded"
