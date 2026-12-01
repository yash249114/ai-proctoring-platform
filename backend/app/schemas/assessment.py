"""Assessment request/response schemas."""

from typing import Optional

from pydantic import BaseModel


class CreateAssessmentRequest(BaseModel):
    title: str
    description: str = ""
    question_ids: list[str] = []
    duration_minutes: int = 60
    scheduled_at: Optional[str] = None


class UpdateAssessmentRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    question_ids: Optional[list[str]] = None
    duration_minutes: Optional[int] = None
    status: Optional[str] = None
    scheduled_at: Optional[str] = None


class StudentEntry(BaseModel):
    name: str
    college_id: str
    email: str


class SendAssessmentRequest(BaseModel):
    students: list[StudentEntry]


class AssessmentResponse(BaseModel):
    id: str
    title: str
    description: str
    duration_minutes: int
    status: str
    question_types: list[str]
    created_at: Optional[str] = None
    scheduled_at: Optional[str] = None
