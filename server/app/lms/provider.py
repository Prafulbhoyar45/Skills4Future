"""LMS provider abstraction. A real LMS (Moodle/Canvas/Google Classroom) implements ``LMSProvider``;
this repo ships the ``NullLMSProvider`` as the DEFAULT — it returns nothing, so the UI shows an
honest empty state and NOTHING is fabricated. ``InMemoryLMSProvider`` exists for tests/dev only.

Selection is config-driven (``S4F_LMS_PROVIDER``); adding a real connector is additive."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.lms.contracts import (
    Announcement, Assignment, CalendarEvent, Course, Grade, ProgressSummary, Resource,
)


@runtime_checkable
class LMSProvider(Protocol):
    name: str
    configured: bool
    async def courses(self, user_key: str) -> list[Course]: ...
    async def course(self, user_key: str, course_id: str) -> Course | None: ...
    async def assignments(self, user_key: str, course_id: str | None = None) -> list[Assignment]: ...
    async def announcements(self, user_key: str, course_id: str | None = None) -> list[Announcement]: ...
    async def resources(self, user_key: str, course_id: str | None = None) -> list[Resource]: ...
    async def calendar(self, user_key: str) -> list[CalendarEvent]: ...
    async def grades(self, user_key: str, course_id: str | None = None) -> list[Grade]: ...
    async def progress(self, user_key: str, course_id: str | None = None) -> list[ProgressSummary]: ...


class NullLMSProvider:
    """No LMS connected → every query is empty. Never fabricates learning data."""

    name = "null"
    configured = False

    async def courses(self, user_key):  # noqa: D401
        return []
    async def course(self, user_key, course_id):
        return None
    async def assignments(self, user_key, course_id=None):
        return []
    async def announcements(self, user_key, course_id=None):
        return []
    async def resources(self, user_key, course_id=None):
        return []
    async def calendar(self, user_key):
        return []
    async def grades(self, user_key, course_id=None):
        return []
    async def progress(self, user_key, course_id=None):
        return []


class InMemoryLMSProvider:
    """Deterministic in-memory provider for tests/dev. Data is keyed by ``user_key`` so a user can
    NEVER see another user's records. NOT used in production (real LMS connector goes here)."""

    name = "in_memory"
    configured = True

    def __init__(self, data: dict[str, dict] | None = None):
        self._d = data or {}

    def _u(self, user_key: str) -> dict:
        return self._d.get(user_key, {})

    async def courses(self, user_key):
        return list(self._u(user_key).get("courses", []))
    async def course(self, user_key, course_id):
        return next((c for c in await self.courses(user_key) if c.id == course_id), None)
    async def assignments(self, user_key, course_id=None):
        items = self._u(user_key).get("assignments", [])
        return [a for a in items if course_id is None or a.course_id == course_id]
    async def announcements(self, user_key, course_id=None):
        items = self._u(user_key).get("announcements", [])
        return [a for a in items if course_id is None or a.course_id == course_id]
    async def resources(self, user_key, course_id=None):
        items = self._u(user_key).get("resources", [])
        return [r for r in items if course_id is None or r.course_id == course_id]
    async def calendar(self, user_key):
        return list(self._u(user_key).get("calendar", []))
    async def grades(self, user_key, course_id=None):
        items = self._u(user_key).get("grades", [])
        return [g for g in items if course_id is None or g.course_id == course_id]
    async def progress(self, user_key, course_id=None):
        items = self._u(user_key).get("progress", [])
        return [p for p in items if course_id is None or p.course_id == course_id]


def build_lms_provider(name: str | None) -> LMSProvider:
    """Config-driven selection. Only ``null`` (default) is wired here; a real connector registers
    additively without touching callers."""
    if (name or "null").lower() == "in_memory":
        return InMemoryLMSProvider()
    return NullLMSProvider()
