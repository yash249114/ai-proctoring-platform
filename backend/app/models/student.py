"""Student model — candidate accounts."""

from typing import List

from beanie import Document


class Student(Document):
    name: str
    email: str
    college_id: str
    hashed_password: str
    role: str = "student"
    company_id: str
    assigned_assessments: List[str] = []

    class Settings:
        name = "students"
        indexes = [
            [("college_id", 1)],
            [("company_id", 1)],
            [("email", 1)],
            [("company_id", 1), ("college_id", 1)],
        ]
