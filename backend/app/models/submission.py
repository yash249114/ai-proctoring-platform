"""Submission model — evaluated exam results with scores."""

from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class Submission(Document):
    session_id: str
    student_id: str
    assessment_id: str
    company_id: str
    submitted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_score: float = 0.0
    per_question_scores: dict = {}
    time_taken_minutes: int = 0
    proctoring_summary: dict = {}

    class Settings:
        name = "submissions"
        indexes = [
            [("session_id", 1)],
            [("student_id", 1), ("assessment_id", 1)],
            [("company_id", 1), ("assessment_id", 1)],
            [("total_score", -1)],
            [("submitted_at", -1)],
        ]
