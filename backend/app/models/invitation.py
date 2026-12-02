"""Assessment invitations sent by a company to a registered student."""

from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class Invitation(Document):
    company_id: str
    company_name: str
    student_id: str
    albus_id: str
    assessment_id: str
    assessment_title: str
    email_sent: bool = False
    sent_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "invitations"
        indexes = [[("student_id", 1)], [("company_id", 1)], [("assessment_id", 1)]]
