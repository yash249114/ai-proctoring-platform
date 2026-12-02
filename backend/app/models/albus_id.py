"""Registry of every Albus ID ever issued. IDs are never reused, even after deletion."""

from datetime import datetime, timezone

import pymongo
from beanie import Document
from pydantic import Field


class AlbusIdRecord(Document):
    albus_id: str
    student_id: str
    status: str = "active"  # active | terminated
    issued_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    terminated_at: datetime | None = None

    class Settings:
        name = "albus_ids"
        indexes = [pymongo.IndexModel([("albus_id", 1)], unique=True)]
