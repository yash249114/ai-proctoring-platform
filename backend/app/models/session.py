"""Exam session model — tracks student attempts, proctoring log, answers."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field
from pymongo import ASCENDING, IndexModel


class ExamSession(Document):
    session_id: str
    student_id: str
    assessment_id: str
    company_id: str
    status: str = "active"
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
    answers: dict[str, str] = {}
    languages: dict[str, str] = {}
    code_snapshots: list[dict] = []
    proctor_log: list[dict] = []
    webcam_snapshots: list[str] = []
    violation_count: int = 0
    ai_feedback: dict = {}
    auto_submitted: bool = False
    disqualified: bool = False
    disqualify_reason: Optional[str] = None

    class Settings:
        name = "exam_sessions"
        indexes = [
            [("session_id", 1)],
            [("student_id", 1), ("assessment_id", 1)],
            [("status", 1)],
            [("company_id", 1), ("status", 1)],
            [("start_time", 1)],
            IndexModel([("end_time", ASCENDING)], expireAfterSeconds=7776000),
        ]
