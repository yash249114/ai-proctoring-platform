"""Login history model — track every authentication attempt."""

from datetime import datetime

from beanie import Document
from pydantic import Field


class LoginHistory(Document):
    email: str
    role: str
    success: bool
    ip_address: str = ""
    user_agent: str = ""
    device: str = ""
    location: str = ""
    failure_reason: str = ""
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "login_history"
        indexes = [
            [("email", 1), ("timestamp", -1)],
            [("timestamp", -1)],
        ]
