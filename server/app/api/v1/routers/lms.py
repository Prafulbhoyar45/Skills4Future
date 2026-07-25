"""LMS Integration API (AICD §4) — ADDITIVE, read-only over the LMS. Every endpoint is scoped to the
authenticated user (students see only their own data). AI questions reuse the EXACT same orchestrator
pipeline (Hybrid RAG → Runtime Guard → grounding → citations → failover) — no second chatbot.

With the default (Null) provider there is no LMS data, so lists come back empty → the UI shows
"No learning data available." Nothing is fabricated.
"""
from __future__ import annotations

import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.ai.contracts import AnswerRequest
from app.ai.orchestrator import build_orchestrator
from app.api.deps import SessionDep
from app.api.v1.dependencies import require_permissions
from app.api.v1.dependencies.services import (
    get_embedding_provider,
    get_lms_service,
    get_provider_router,
)
from app.api.v1.security import Principal

router = APIRouter(prefix="/lms", tags=["lms"])
_User = Annotated[Principal, Depends(require_permissions("chat.ask"))]  # any authenticated chat user


def _rows(items):
    return [asdict(i) for i in items]


@router.get("/courses", summary="My enrolled courses")
async def my_courses(principal: _User):
    return {"courses": _rows(await get_lms_service().my_courses(principal))}


@router.get("/courses/{course_id}", summary="Course details")
async def course(principal: _User, course_id: str):
    c = await get_lms_service().course(principal, course_id)
    return {"course": asdict(c) if c else None}


@router.get("/assignments", summary="Assignments (read-only)")
async def assignments(principal: _User, course_id: str | None = Query(default=None)):
    return {"assignments": _rows(await get_lms_service().assignments(principal, course_id))}


@router.get("/announcements", summary="Announcements")
async def announcements(principal: _User, course_id: str | None = Query(default=None)):
    return {"announcements": _rows(await get_lms_service().announcements(principal, course_id))}


@router.get("/resources", summary="Learning resources")
async def resources(principal: _User, course_id: str | None = Query(default=None)):
    return {"resources": _rows(await get_lms_service().resources(principal, course_id))}


@router.get("/calendar", summary="Course calendar")
async def calendar(principal: _User):
    return {"events": _rows(await get_lms_service().calendar(principal))}


@router.get("/grades", summary="Grades (READ ONLY)")
async def grades(principal: _User, course_id: str | None = Query(default=None)):
    # Read-only projection. There is no write path; the AI can never modify grades.
    return {"grades": _rows(await get_lms_service().grades(principal, course_id))}


@router.get("/progress", summary="Progress (real stored data only)")
async def progress(principal: _User, course_id: str | None = Query(default=None)):
    return {"progress": _rows(await get_lms_service().progress(principal, course_id))}


@router.get("/search", summary="Unified LMS search")
async def search(principal: _User, q: Annotated[str, Query(min_length=1, max_length=200)]):
    res = await get_lms_service().search(principal, q)
    return {k: _rows(v) for k, v in res.items()}


class LmsAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=8000)
    course_id: str | None = None
    assignment_id: str | None = None
    language: str | None = None


@router.post("/ask", summary="Ask about a course/assignment/announcement (reuses the AI pipeline)")
async def ask(principal: _User, body: LmsAskRequest, session: SessionDep):
    svc = get_lms_service()
    # Ground the question with REAL LMS text when available; else the KB answers it. Same pipeline.
    ctx = await svc.ai_context(principal, course_id=body.course_id, assignment_id=body.assignment_id)
    query = f"{ctx}\n\nQuestion: {body.question}" if ctx else body.question
    orch = build_orchestrator(session, provider_router=get_provider_router(),
                              embedding_provider=get_embedding_provider())
    r = await orch.answer(AnswerRequest(
        query=query, role=principal.primary_role, user_id=principal.user_id or uuid.uuid4(),
        session_id=uuid.uuid4(), language=body.language))
    return {
        "answer": r.answer, "answer_source": r.answer_source.value, "outcome": r.outcome.value,
        "confidence": r.confidence, "citations": len(r.citations),
        "lms_context_used": ctx is not None,
    }
