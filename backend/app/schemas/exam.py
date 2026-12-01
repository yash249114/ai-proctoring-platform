"""Exam start/submit/disqualify request schemas."""

from pydantic import BaseModel


class StartExamRequest(BaseModel):
    assessment_id: str


class SubmitExamRequest(BaseModel):
    session_id: str
    answers: dict[str, str] = {}
    languages: dict[str, str] = {}


class DisqualifyRequest(BaseModel):
    session_id: str
    reason: str = ""
