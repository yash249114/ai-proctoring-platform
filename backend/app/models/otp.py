"""OTP model — email-based one-time passwords for login & password reset."""

from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class OTP(Document):
    email: str
    otp_code: str
    purpose: str  # "login" | "password_reset"
    expires_at: datetime
    verified: bool = False
    attempts: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "otps"
        indexes = [
            [("email", 1), ("purpose", 1)],
            [("expires_at", 1)],
            [("created_at", 1)],
        ]

    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.expires_at
