"""Company-side student directory — search by Albus ID, view profile, send an assessment link."""

from __future__ import annotations

import re

from bson import ObjectId
from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.config import settings
from app.core.dependencies import CompanyAccess
from app.core.exceptions import BadRequestError, NotFoundError
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.invitation import Invitation
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.services.email_service import send_assessment_invite

router = APIRouter(tags=["Talent"])


class InviteBody(BaseModel):
    assessment_id: str


def _card(s: Student) -> dict:
    return {
        "albus_id": s.albus_id,
        "name": s.name,
        "college": s.college,
        "degree": s.degree,
        "branch": s.branch,
        "graduation_year": s.graduation_year,
        "location": s.location,
        "skills": s.skills[:8],
    }


async def _student(albus_id: str) -> Student:
    s = await Student.find_one(Student.albus_id == albus_id.strip().lower())
    if not s:
        raise NotFoundError("Student", albus_id)
    return s


@router.get("/company/students/search")
async def search(payload: CompanyAccess, q: str = Query(min_length=1, max_length=40), limit: int = Query(8, ge=1, le=25)):
    term = q.strip().lower()
    if not term:
        return {"results": []}
    rx = re.escape(term)
    if re.fullmatch(r"[a-z0-9]{1,10}", term):
        # Albus IDs first (prefix), then names
        query = {"albus_id": {"$exists": True, "$ne": None}, "$or": [{"albus_id": {"$regex": f"^{rx}"}}, {"name": {"$regex": rx, "$options": "i"}}]}
    else:
        query = {"albus_id": {"$exists": True, "$ne": None}, "name": {"$regex": rx, "$options": "i"}}
    found = await Student.find(query).limit(limit * 2).to_list()
    found.sort(key=lambda s: (not (s.albus_id or "").startswith(term), s.albus_id or ""))
    return {"results": [_card(s) for s in found[:limit]]}


@router.get("/company/students/{albus_id}")
async def student_profile(albus_id: str, payload: CompanyAccess):
    s = await _student(albus_id)
    cid = payload.get("company_id")
    sid = str(s.id)
    history = []
    for sub in await Submission.find(Submission.student_id == sid, Submission.company_id == cid).to_list():
        try:
            a = await Assessment.get(ObjectId(sub.assessment_id))
        except Exception:  # noqa: BLE001
            a = None
        history.append({"assessment_title": a.title if a else "Assessment", "score": sub.total_score,
                        "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None})
    invited = await Invitation.find(Invitation.student_id == sid, Invitation.company_id == cid).sort(-Invitation.sent_at).to_list()
    return {
        **_card(s),
        "skills": s.skills,
        "bio": s.bio,
        "github": s.github,
        "linkedin": s.linkedin,
        "email": s.email,
        "phone": s.phone,
        "member_since": s.created_at.isoformat() if s.created_at else None,
        "results_with_you": history,
        "invitations": [{"assessment_id": i.assessment_id, "assessment_title": i.assessment_title,
                         "sent_at": i.sent_at.isoformat()} for i in invited],
    }


@router.post("/company/students/{albus_id}/invite")
async def invite(albus_id: str, body: InviteBody, payload: CompanyAccess):
    cid = payload.get("company_id")
    s = await _student(albus_id)
    try:
        assessment = await Assessment.get(ObjectId(body.assessment_id))
    except Exception:  # noqa: BLE001
        assessment = None
    if not assessment or assessment.company_id != cid:
        raise NotFoundError("Assessment", body.assessment_id)
    if not assessment.question_ids:
        raise BadRequestError("Add questions to this assessment before sending it")
    sid = str(s.id)
    if await ExamSession.find_one(ExamSession.student_id == sid, ExamSession.assessment_id == body.assessment_id):
        raise BadRequestError("This student has already attempted this assessment")

    company = await Company.get(ObjectId(cid))
    company_name = company.company_name if company else payload.get("company_name", "")
    if assessment.status != "active":
        assessment.status = "active"
        await assessment.save()
    if body.assessment_id not in s.assigned_assessments:
        s.assigned_assessments.append(body.assessment_id)
    if cid not in s.linked_companies and s.company_id != cid:
        s.linked_companies.append(cid)
    await s.save()

    scheduled = assessment.scheduled_at.strftime("%B %d, %Y at %I:%M %p UTC") if assessment.scheduled_at else "Now"
    sent = await send_assessment_invite(
        to=s.email, student_name=s.name, albus_id=s.albus_id or "", company_name=company_name,
        assessment_title=assessment.title, duration_minutes=assessment.duration_minutes,
        scheduled_at=scheduled, exam_link=f"{settings.FRONTEND_URL.rstrip('/')}/student/dashboard",
    )
    await Invitation(
        company_id=cid, company_name=company_name, student_id=sid, albus_id=s.albus_id or "",
        assessment_id=body.assessment_id, assessment_title=assessment.title, email_sent=sent,
    ).insert()
    if company:
        company.active_students = await Student.find({"$or": [{"company_id": cid}, {"linked_companies": cid}]}).count()
        await company.save()
    return {
        "message": f"{assessment.title} sent to {s.name}" + ("" if sent else " (email not configured, it is on their dashboard)"),
        "email_sent": sent,
    }
