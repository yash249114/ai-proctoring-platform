"""Company model — employer accounts."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field

from app.models.mfa import MFAFields


class Company(Document, MFAFields):
    company_name: str
    email: str
    hashed_password: str
    role: str = "company"
    is_verified: bool = False
    is_email_verified: bool = False
    otp: str | None = None
    otp_expiry: datetime | None = None
    reset_token: Optional[str] = None
    reset_token_expires: Optional[datetime] = None
    registered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    terms_accepted: bool = False
    assessment_count: int = 0
    active_students: int = 0
    website: str = ""
    industry: str = ""

    class Settings:
        name = "companies"
        indexes = [
            [("email", 1)],
            [("company_name", 1)],
            [("is_verified", 1)],
        ]
