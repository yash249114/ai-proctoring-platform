"""Backward compatibility bridge — models now live in app.models."""

from app.models.albus import Albus
from app.models.company import Company
from app.models.student import Student
from app.models.question import Question
from app.models.assessment import Assessment
from app.models.session import ExamSession
from app.models.submission import Submission
from app.models.contact import Contact
from app.models.report import Report

__all__ = [
    "Albus",
    "Company",
    "Student",
    "Question",
    "Assessment",
    "ExamSession",
    "Submission",
    "Contact",
    "Report",
]
