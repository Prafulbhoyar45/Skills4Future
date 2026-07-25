"""LMS Integration Layer — connects the assistant to an external LMS WITHOUT being an LMS. A
provider abstraction normalizes any LMS (Moodle/Canvas/Classroom) into shared contracts; the
default provider returns nothing (honest "No learning data available") until a real LMS is wired.
AI questions reuse the ONE existing pipeline (orchestrator) — no second chatbot."""
from app.lms.contracts import (
    Announcement, Assignment, CalendarEvent, Course, Grade, ProgressSummary, Resource,
)
from app.lms.provider import InMemoryLMSProvider, LMSProvider, NullLMSProvider, build_lms_provider
from app.lms.service import LMSService

__all__ = [
    "Announcement", "Assignment", "CalendarEvent", "Course", "Grade", "ProgressSummary",
    "Resource", "InMemoryLMSProvider", "LMSProvider", "NullLMSProvider", "LMSService",
    "build_lms_provider",
]
