"""Student model — candidate accounts with a permanent Albus ID."""

from datetime import datetime, timezone
from typing import List

import pymongo
from beanie import Document
from pydantic import Field

from app.models.mfa import MFAFields


class Student(Document, MFAFields):
    name: str
    email: str
    albus_id: str | None = None
    college_id: str = ""
    hashed_password: str
    role: str = "student"
    company_id: str = ""
    linked_companies: List[str] = []
    assigned_assessments: List[str] = []
    self_registered: bool = False
    phone: str = ""
    college: str = ""
    degree: str = ""
    branch: str = ""
    graduation_year: int | None = None
    location: str = ""
    skills: List[str] = []
    bio: str = ""
    github: str = ""
    linkedin: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "students"
        indexes = [
            pymongo.IndexModel([("albus_id", 1)], unique=True, sparse=True),
            [("college_id", 1)],
            [("company_id", 1)],
            [("linked_companies", 1)],
            [("email", 1)],
            [("company_id", 1), ("college_id", 1)],
        ]
