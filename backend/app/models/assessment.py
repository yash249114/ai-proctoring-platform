"""Assessment model — exam blueprint with question references."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


class Assessment(Document):
    company_id: str
    title: str
    description: str = ""
    question_ids: list[str] = []
    duration_minutes: int = 60
    status: str = "draft"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    scheduled_at: Optional[datetime] = None
    question_types: list[str] = []

    class Settings:
        name = "assessments"
        indexes = [
            [("company_id", 1)],
            [("company_id", 1), ("status", 1)],
            [("status", 1)],
            [("scheduled_at", 1)],
        ]
