"""Platform routes — Albus super-admin (v1 auth) and public contact / issue reports."""

from __future__ import annotations

from bson import ObjectId
from fastapi import APIRouter, Request
from pydantic import BaseModel, EmailStr, Field

from app.api.v1.routers.auth_mfa import mfa_challenge
from app.core.auth import verify_password
from app.core.issue import issue_tokens, record_login
from app.core.dependencies import AlbusAccess
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.models.albus import Albus
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.contact import Contact
from app.models.invitation import Invitation
from app.models.report import Report
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission

router = APIRouter(tags=["Platform"])


class AlbusLogin(BaseModel):
    email: str
    password: str


class ContactBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    company: str = Field(default="", max_length=160)
    message: str = Field(min_length=1, max_length=5000)


class ReportBody(BaseModel):
    email: EmailStr
    issue_type: str = Field(min_length=1, max_length=60)
    description: str = Field(min_length=1, max_length=5000)


@router.post("/albus/login")
async def albus_login(body: AlbusLogin, request: Request):
    email = body.email.lower().strip()
    albus = await Albus.find_one(Albus.email == email)
    if not albus or not verify_password(body.password, albus.hashed_password):
        await record_login(email, "albus", False, request, "Invalid credentials")
        raise UnauthorizedError("Invalid credentials")
    return mfa_challenge("albus", albus) or await issue_tokens("albus", albus, request)


@router.get("/albus/me")
async def albus_me(payload: AlbusAccess):
    return {"email": payload.get("sub"), "role": "albus"}


@router.get("/albus/stats")
async def albus_stats(payload: AlbusAccess):
    subs = await Submission.find_all().to_list()
    return {
        "total_companies": await Company.count(),
        "verified_companies": await Company.find(Company.is_verified == True).count(),  # noqa: E712
        "total_assessments": await Assessment.count(),
        "total_students": await Student.count(),
        "active_sessions": await ExamSession.find(ExamSession.status == "active").count(),
        "total_submissions": len(subs),
        "avg_score": round(sum(s.total_score for s in subs) / len(subs), 1) if subs else 0,
        "open_reports": await Report.count(),
        "contacts": await Contact.count(),
    }


@router.get("/albus/companies")
async def albus_companies(payload: AlbusAccess):
    companies = await Company.find_all().sort(-Company.registered_at).to_list()
    return [
        {
            "id": str(c.id), "company_name": c.company_name, "email": c.email,
            "registered_at": c.registered_at.isoformat() if c.registered_at else None,
            "assessment_count": await Assessment.find(Assessment.company_id == str(c.id)).count(),
            "active_students": await Student.find({"$or": [{"company_id": str(c.id)}, {"linked_companies": str(c.id)}]}).count(),
            "is_verified": c.is_verified,
        }
        for c in companies
    ]


@router.get("/albus/invitations")
async def albus_invitations(payload: AlbusAccess):
    rows = await Invitation.find_all().sort(-Invitation.sent_at).limit(200).to_list()
    names = {str(s.id): s.name for s in await Student.find({"albus_id": {"$in": [r.albus_id for r in rows]}}).to_list()}
    return [
        {
            "id": str(r.id), "company_name": r.company_name, "albus_id": r.albus_id,
            "student_name": names.get(r.student_id, ""), "assessment_title": r.assessment_title,
            "email_sent": r.email_sent, "sent_at": r.sent_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/albus/companies/{company_id}/verify")
async def albus_toggle_verify(company_id: str, payload: AlbusAccess):
    try:
        company = await Company.get(ObjectId(company_id))
    except Exception:  # noqa: BLE001
        company = None
    if not company:
        raise NotFoundError("Company", company_id)
    company.is_verified = not company.is_verified
    await company.save()
    return {"id": str(company.id), "is_verified": company.is_verified}


@router.post("/contact")
async def contact(body: ContactBody):
    await Contact(name=body.name, email=body.email, company=body.company, message=body.message).insert()
    return {"message": "Thanks — we'll be in touch within one business day."}


@router.post("/report")
async def report(body: ReportBody):
    await Report(email=body.email, issue_type=body.issue_type, description=body.description).insert()
    return {"message": "Report received. Our team will investigate."}
