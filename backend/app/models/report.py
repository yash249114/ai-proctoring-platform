"""Issue report model from platform users."""

from datetime import datetime

from beanie import Document
from pydantic import Field


class Report(Document):
    email: str
    issue_type: str
    description: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "reports"
        indexes = [
            [("issue_type", 1)],
            [("created_at", -1)],
        ]
