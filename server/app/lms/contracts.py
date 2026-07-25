"""Normalized LMS domain contracts (provider-independent). Read-only projections; the assistant
never writes to the LMS and never invents these."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Course:
    id: str
    code: str
    title: str
    description: str = ""
    instructor: str | None = None
    schedule: str | None = None
    modules: list[str] = field(default_factory=list)


@dataclass
class Assignment:
    id: str
    course_id: str
    title: str
    description: str = ""
    due_date: datetime | None = None
    status: str = "open"              # open | closed
    submission_status: str = "not_submitted"   # not_submitted | submitted | late


@dataclass
class Announcement:
    id: str
    course_id: str
    title: str
    body: str
    posted_at: datetime | None = None


@dataclass
class Resource:
    id: str
    course_id: str
    title: str
    kind: str                          # notes | pdf | slides | video | reference
    ref: str | None = None             # url or opaque ref (video = metadata only)


@dataclass
class CalendarEvent:
    id: str
    title: str
    kind: str                          # assignment | exam | class | event | session
    start: datetime | None = None
    course_id: str | None = None


@dataclass
class Grade:
    assessment: str
    marks: float | None
    max_marks: float | None
    percentage: float | None
    status: str                        # graded | pending
    course_id: str | None = None


@dataclass
class ProgressSummary:
    course_id: str
    completed_modules: int
    total_modules: int
    course_progress_pct: float
    assignment_completion_pct: float
    learning_streak_days: int
