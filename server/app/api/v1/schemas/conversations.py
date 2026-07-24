"""Conversation / interaction DTOs (AICD §4.3, §11)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

_STRICT = ConfigDict(extra="forbid")


class ConversationSchema(BaseModel):
    model_config = _STRICT
    id: uuid.UUID
    title: str | None = None
    language: str | None = None
    status: str
    created_at: datetime


class MessageSchema(BaseModel):
    model_config = _STRICT
    id: uuid.UUID
    role: str
    content: str
    sequence: int
    outcome: str | None = None
    confidence: float | None = None
    created_at: datetime
