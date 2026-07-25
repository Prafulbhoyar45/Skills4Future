"""LMS service — role-scoped access over an ``LMSProvider``. The user key is ALWAYS derived from the
authenticated principal (never a client-supplied id), so a student can only ever see their own data;
a trainer sees the courses the provider returns for them; an admin sees their own My-Learning view.
No AI logic here — AI questions reuse the existing orchestrator in the router."""
from __future__ import annotations

from dataclasses import dataclass

from app.lms.provider import LMSProvider


@dataclass
class LMSService:
    provider: LMSProvider

    @staticmethod
    def _key(principal) -> str:  # type: ignore[no-untyped-def]
        # Identity is the authenticated user's id — NEVER accepted from the request body/query.
        return str(getattr(principal, "user_id", "") or "anonymous")

    async def my_courses(self, principal):
        return await self.provider.courses(self._key(principal))

    async def course(self, principal, course_id: str):
        return await self.provider.course(self._key(principal), course_id)

    async def assignments(self, principal, course_id: str | None = None):
        return await self.provider.assignments(self._key(principal), course_id)

    async def announcements(self, principal, course_id: str | None = None):
        return await self.provider.announcements(self._key(principal), course_id)

    async def resources(self, principal, course_id: str | None = None):
        return await self.provider.resources(self._key(principal), course_id)

    async def calendar(self, principal):
        return await self.provider.calendar(self._key(principal))

    async def grades(self, principal, course_id: str | None = None):
        # Read-only projection; the assistant can never modify these.
        return await self.provider.grades(self._key(principal), course_id)

    async def progress(self, principal, course_id: str | None = None):
        return await self.provider.progress(self._key(principal), course_id)

    async def search(self, principal, query: str) -> dict:
        q = (query or "").strip().lower()
        key = self._key(principal)
        if not q:
            return {"courses": [], "assignments": [], "announcements": [], "resources": [], "calendar": []}

        def _m(*fields) -> bool:
            return any(q in (f or "").lower() for f in fields)

        courses = [c for c in await self.provider.courses(key) if _m(c.title, c.code, c.description)]
        assigns = [a for a in await self.provider.assignments(key) if _m(a.title, a.description)]
        anns = [a for a in await self.provider.announcements(key) if _m(a.title, a.body)]
        res = [r for r in await self.provider.resources(key) if _m(r.title, r.kind)]
        cal = [e for e in await self.provider.calendar(key) if _m(e.title, e.kind)]
        return {"courses": courses, "assignments": assigns, "announcements": anns,
                "resources": res, "calendar": cal}

    async def ai_context(self, principal, *, course_id: str | None, assignment_id: str | None) -> str | None:
        """Fetch REAL LMS text (course/assignment) to ground an AI question. None if no data —
        the AI then answers purely from the Knowledge Base (the same pipeline)."""
        key = self._key(principal)
        if assignment_id:
            a = next((x for x in await self.provider.assignments(key)
                      if x.id == assignment_id), None)
            if a:
                return f"Assignment '{a.title}': {a.description}".strip()
        if course_id:
            c = await self.provider.course(key, course_id)
            if c:
                mods = ", ".join(c.modules)
                return f"Course '{c.title}' ({c.code}). {c.description} Modules: {mods}".strip()
        return None
