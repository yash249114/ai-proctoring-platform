"""Question model — coding, MCQ, and other question types."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import BaseModel, Field


class TestCase(BaseModel):
    input: str = ""
    expected_output: str = ""
    hidden: bool = False


class Question(Document):
    company_id: str
    type: str
    title: str
    description: str
    constraints: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    explanation: Optional[str] = None
    options: Optional[list[str]] = None
    correct_answer: Optional[str] = None
    image_url: Optional[str] = None
    difficulty: str = "medium"
    tags: list[str] = []
    source_url: Optional[str] = None
    test_cases: list[TestCase] = []
    points: int = 10
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "questions"
        indexes = [
            [("company_id", 1)],
            [("company_id", 1), ("type", 1)],
            [("difficulty", 1)],
            [("tags", 1)],
            [("title", "text"), ("description", "text")],
        ]
