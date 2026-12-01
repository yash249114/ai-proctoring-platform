"""User session model — track active JWT sessions for revocation & management."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


class UserSession(Document):
    email: str
    role: str
    token_jti: str
    device: str = ""
    ip_address: str = ""
    user_agent: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    revoked: bool = False
    revoked_at: Optional[datetime] = None

    class Settings:
        name = "user_sessions"
        indexes = [
            [("email", 1)],
            [("token_jti", 1)],
            [("revoked", 1)],
            [("created_at", -1)],
        ]
