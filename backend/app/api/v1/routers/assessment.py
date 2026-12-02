"""Assessment v1 router — CRUD + send-to-students."""

from __future__ import annotations

import logging
import secrets
import string
from datetime import datetime

from beanie.odm.operators.find.comparison import In
from bson import ObjectId
from fastapi import APIRouter

from app.config import settings
from app.core.auth import hash_password
from app.core.dependencies import CompanyAccess
from app.core.exceptions import NotFoundError
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.question import Question
from app.models.student import Student
from app.utils.albus_id import issue_albus_id
from app.schemas.assessment import (
    CreateAssessmentRequest,
    SendAssessmentRequest,
    UpdateAssessmentRequest,
)
from app.services.email_service import send_exam_credentials

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Assessment"])


def _gen_password(length: int = 8) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


@router.post("/assessments/create")
async def create_assessment(body: CreateAssessmentRequest, payload: CompanyAccess):
    company_id = payload.get("company_id")
    question_types = []
    if body.question_ids:
        questions = await Question.find(In(Question.id, [ObjectId(q) for q in body.question_ids if q])).to_list()
        question_types = list({q.type for q in questions})
    scheduled = None
    if body.scheduled_at:
        try:
            scheduled = datetime.fromisoformat(body.scheduled_at)
        except Exception:
            pass
    assessment = Assessment(
        company_id=company_id,
        title=body.title,
        description=body.description,
        question_ids=body.question_ids,
        duration_minutes=body.duration_minutes,
        status="draft",
        scheduled_at=scheduled,
        question_types=question_types,
    )
    await assessment.insert()
    company = await Company.get(ObjectId(company_id))
    if company:
        company.assessment_count += 1
        await company.save()
    logger.info("Assessment created: %s for company %s", assessment.id, company_id)
    return {"assessment_id": str(assessment.id), "message": "Assessment created"}


@router.get("/assessments/{assessment_id}")
async def get_assessment(assessment_id: str, payload: CompanyAccess):
    company_id = payload.get("company_id")
    assessment = await Assessment.get(ObjectId(assessment_id))
    if not assessment or assessment.company_id != company_id:
        raise NotFoundError("Assessment", assessment_id)
    questions = []
    for qid in assessment.question_ids:
        q = await Question.get(ObjectId(qid))
        if q:
            questions.append({
                "id": str(q.id), "type": q.type, "title": q.title,
                "description": q.description, "constraints": q.constraints,
                "sample_input": q.sample_input, "sample_output": q.sample_output,
                "explanation": q.explanation, "options": q.options,
                "correct_answer": q.correct_answer, "image_url": q.image_url,
                "difficulty": q.difficulty, "tags": q.tags,
            })
    return {
        "id": str(assessment.id), "title": assessment.title,
        "description": assessment.description, "duration_minutes": assessment.duration_minutes,
        "status": assessment.status, "question_types": assessment.question_types,
        "questions": questions,
        "created_at": assessment.created_at.isoformat() if assessment.created_at else None,
        "scheduled_at": assessment.scheduled_at.isoformat() if assessment.scheduled_at else None,
    }


@router.put("/assessments/{assessment_id}")
async def update_assessment(assessment_id: str, body: UpdateAssessmentRequest, payload: CompanyAccess):
    company_id = payload.get("company_id")
    assessment = await Assessment.get(ObjectId(assessment_id))
    if not assessment or assessment.company_id != company_id:
        raise NotFoundError("Assessment", assessment_id)
    if body.title is not None:
        assessment.title = body.title
    if body.description is not None:
        assessment.description = body.description
    if body.question_ids is not None:
        assessment.question_ids = body.question_ids
    if body.duration_minutes is not None:
        assessment.duration_minutes = body.duration_minutes
    if body.status is not None:
        assessment.status = body.status
    if body.scheduled_at is not None:
        try:
            assessment.scheduled_at = datetime.fromisoformat(body.scheduled_at)
        except Exception:
            pass
    await assessment.save()
    return {"message": "Assessment updated"}


@router.post("/assessments/{assessment_id}/send")
async def send_assessment(assessment_id: str, body: SendAssessmentRequest, payload: CompanyAccess):
    company_id = payload.get("company_id")
    assessment = await Assessment.get(ObjectId(assessment_id))
    if not assessment or assessment.company_id != company_id:
        raise NotFoundError("Assessment", assessment_id)
    assessment.status = "active"
    await assessment.save()
    sent_count = 0
    failed_emails = []
    created_students = []
    for entry in body.students:
        raw_password = _gen_password()
        existing = await Student.find_one(
            Student.college_id == entry.college_id,
            Student.company_id == company_id,
        )
        if existing:
            student = existing
            if assessment_id not in student.assigned_assessments:
                student.assigned_assessments.append(assessment_id)
                await student.save()
        else:
            student = Student(
                name=entry.name, email=entry.email, college_id=entry.college_id,
                hashed_password=hash_password(raw_password),
                company_id=company_id, assigned_assessments=[assessment_id],
            )
            await student.insert()
            student.albus_id = await issue_albus_id(str(student.id))
            await student.save()
        company = await Company.get(ObjectId(company_id))
        if company:
            company.active_students = await Student.find(Student.company_id == company_id).count()
            await company.save()
        exam_link = f"{settings.FRONTEND_URL}/student/login"
        scheduled_str = assessment.scheduled_at.strftime("%B %d, %Y at %I:%M %p") if assessment.scheduled_at else "As soon as available"
        success = await send_exam_credentials(
            student_email=entry.email, student_name=entry.name,
            username=entry.college_id, password=raw_password,
            exam_link=exam_link, assessment_title=assessment.title,
            duration_minutes=assessment.duration_minutes, scheduled_at=scheduled_str,
        )
        if success:
            sent_count += 1
        else:
            failed_emails.append(entry.email)
        created_students.append({
            "name": entry.name, "college_id": entry.college_id, "email": entry.email,
            "password": None if existing else raw_password, "email_sent": bool(success),
            "existing": bool(existing),
        })
    return {
        "sent_count": sent_count, "failed_emails": failed_emails,
        "students": created_students,
        "message": f"Assigned to {len(created_students)} candidates ({sent_count} emailed)",
    }


@router.get("/company/assessments")
async def list_assessments(payload: CompanyAccess):
    company_id = payload.get("company_id")
    assessments = await Assessment.find(Assessment.company_id == company_id).sort(-Assessment.created_at).to_list()
    return [
        {
            "id": str(a.id), "title": a.title, "description": a.description,
            "duration_minutes": a.duration_minutes, "status": a.status,
            "question_types": a.question_types,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "scheduled_at": a.scheduled_at.isoformat() if a.scheduled_at else None,
        }
        for a in assessments
    ]


@router.delete("/assessments/{assessment_id}")
async def delete_assessment(assessment_id: str, payload: CompanyAccess):
    company_id = payload.get("company_id")
    assessment = await Assessment.get(ObjectId(assessment_id))
    if not assessment or assessment.company_id != company_id:
        raise NotFoundError("Assessment", assessment_id)
    await assessment.delete()
    return {"message": "Assessment deleted"}
