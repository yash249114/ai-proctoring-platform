"""Student v1 router — auth, dashboard, assigned assessments."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    verify_password,
)
from app.core.dependencies import StudentAccess
from app.core.exceptions import NotFoundError, UnauthorizedError
from bson import ObjectId

from app.models.assessment import Assessment
from app.models.company import Company
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.schemas.auth import StudentLoginRequest

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Student"])


@router.post("/auth/student/login")
async def login(body: StudentLoginRequest):
    student = await Student.find_one(Student.college_id == body.username)
    if not student or not verify_password(body.password, student.hashed_password):
        raise UnauthorizedError("Invalid credentials")
    access = create_access_token(
        subject=student.college_id,
        role="student",
        extra={"student_id": str(student.id), "company_id": student.company_id},
    )
    refresh = create_refresh_token(subject=student.college_id, role="student")
    return {
        "token": access,
        "refresh_token": refresh,
        "role": "student",
        "student_id": str(student.id),
        "name": student.name,
        "email": student.email,
        "college_id": student.college_id,
        "assigned_assessments": student.assigned_assessments,
    }


@router.get("/student/me")
async def me(payload: StudentAccess):
    student = await Student.get(ObjectId(payload.get("student_id")))
    if not student:
        raise NotFoundError("Student", payload.get("student_id"))
    return {"student_id": str(student.id), "name": student.name, "email": student.email,
            "college_id": student.college_id}


@router.get("/student/dashboard")
async def dashboard(payload: StudentAccess):
    student_id = payload.get("student_id")
    student = await Student.get(ObjectId(student_id))
    if not student:
        raise NotFoundError("Student", student_id)
    company = await Company.get(ObjectId(student.company_id)) if student.company_id else None
    assessments = []
    for aid in student.assigned_assessments:
        try:
            a = await Assessment.get(ObjectId(aid))
        except Exception:  # noqa: BLE001
            a = None
        if not a:
            continue
        session = await ExamSession.find_one(ExamSession.student_id == student_id, ExamSession.assessment_id == aid)
        submission = await Submission.find_one(Submission.session_id == session.session_id) if session else None
        attempt = "not_started"
        if session:
            attempt = "in_progress" if session.status == "active" else (
                "disqualified" if session.disqualified else "completed")
        assessments.append({
            "id": str(a.id),
            "title": a.title,
            "description": a.description,
            "duration_minutes": a.duration_minutes,
            "question_count": len(a.question_ids),
            "status": a.status,
            "scheduled_at": a.scheduled_at.isoformat() if a.scheduled_at else None,
            "question_types": a.question_types,
            "attempt_status": attempt,
            "session_id": session.session_id if session else None,
            "score": submission.total_score if submission else None,
        })
    return {
        "student_name": student.name,
        "college_id": student.college_id,
        "company_name": company.company_name if company else "",
        "assessments": assessments,
    }
