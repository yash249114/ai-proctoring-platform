"""Student v1 router — self sign-up with a permanent Albus ID, profile, dashboard, results."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.v1.routers.auth_mfa import mfa_challenge
from app.core import mfa
from app.core.auth import hash_password, verify_password
from app.core.dependencies import StudentAccess
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError, UnauthorizedError
from app.core.issue import issue_tokens, record_login
from app.models.albus_id import AlbusIdRecord
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.invitation import Invitation
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.models.user_session import UserSession
from app.schemas.auth import StudentLoginRequest, StudentRegisterRequest
from app.utils.albus_id import issue_albus_id
from app.utils.audit import log_auth_event
from app.utils.captcha import verify_captcha

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Student"])


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    college: str | None = Field(default=None, max_length=160)
    degree: str | None = Field(default=None, max_length=80)
    branch: str | None = Field(default=None, max_length=80)
    graduation_year: int | None = Field(default=None, ge=1980, le=2100)
    location: str | None = Field(default=None, max_length=120)
    skills: list[str] | None = Field(default=None, max_length=40)
    bio: str | None = Field(default=None, max_length=1000)
    github: str | None = Field(default=None, max_length=200)
    linkedin: str | None = Field(default=None, max_length=200)


class CodeBody(BaseModel):
    code: str = Field(min_length=6, max_length=8)


class PasswordBody(BaseModel):
    password: str
    code: str | None = None


def profile(s: Student) -> dict:
    return {
        "student_id": str(s.id),
        "albus_id": s.albus_id,
        "name": s.name,
        "email": s.email,
        "phone": s.phone,
        "college": s.college,
        "degree": s.degree,
        "branch": s.branch,
        "graduation_year": s.graduation_year,
        "location": s.location,
        "skills": s.skills,
        "bio": s.bio,
        "github": s.github,
        "linkedin": s.linkedin,
        "college_id": s.college_id,
        "mfa_enabled": s.totp_enabled,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


async def ensure_albus_id(student: Student) -> Student:
    if not student.albus_id:
        student.albus_id = await issue_albus_id(str(student.id))
        await student.save()
    return student


async def _me(payload) -> Student:
    try:
        student = await Student.get(ObjectId(payload.get("student_id")))
    except Exception:  # noqa: BLE001
        student = None
    if not student:
        raise NotFoundError("Student", payload.get("student_id"))
    return student


@router.post("/auth/student/register")
async def register(body: StudentRegisterRequest, request: Request):
    await verify_captcha(body.captcha_token)
    if not body.terms_accepted:
        raise BadRequestError("Please accept the terms of service")
    email = body.email.lower().strip()
    if await Student.find_one(Student.email == email, Student.self_registered == True):  # noqa: E712
        raise ConflictError("An account with this email already exists")

    student = Student(name=body.name.strip(), email=email, hashed_password=hash_password(body.password), self_registered=True)
    await student.insert()
    await ensure_albus_id(student)
    log_auth_event("student_register", email, "student", True)
    tokens = await issue_tokens("student", student, request, remember=True)
    return {"message": "Account created", **tokens}


@router.post("/auth/student/login")
async def login(body: StudentLoginRequest, request: Request):
    await verify_captcha(body.captcha_token)
    ident = body.username.strip()
    student = None
    if "@" in ident:
        candidates = await Student.find(Student.email == ident.lower()).to_list()
        student = next((c for c in candidates if c.self_registered), candidates[0] if candidates else None)
    else:
        student = await Student.find_one(Student.albus_id == ident.lower()) or await Student.find_one(Student.college_id == ident)
    if not student or not verify_password(body.password, student.hashed_password):
        await record_login(ident, "student", False, request, "Invalid credentials")
        raise UnauthorizedError("Invalid credentials")
    await ensure_albus_id(student)
    challenge = mfa_challenge("student", student, remember=body.remember_me)
    if challenge:
        return challenge
    return await issue_tokens("student", student, request, remember=body.remember_me)


@router.get("/student/me")
async def me(payload: StudentAccess):
    return profile(await ensure_albus_id(await _me(payload)))


@router.put("/student/profile")
async def update_profile(body: ProfileUpdate, payload: StudentAccess):
    student = await _me(payload)
    data = body.model_dump(exclude_none=True)
    if "skills" in data:
        data["skills"] = [s.strip()[:40] for s in data["skills"] if s.strip()][:40]
    for k, v in data.items():
        setattr(student, k, v.strip() if isinstance(v, str) else v)
    await student.save()
    return profile(student)


@router.get("/student/dashboard")
async def dashboard(payload: StudentAccess):
    student = await ensure_albus_id(await _me(payload))
    student_id = str(student.id)
    now = datetime.now(timezone.utc)
    names: dict[str, str] = {}
    assessments = []
    for aid in student.assigned_assessments:
        try:
            a = await Assessment.get(ObjectId(aid))
        except Exception:  # noqa: BLE001
            a = None
        if not a:
            continue
        if a.company_id not in names:
            try:
                c = await Company.get(ObjectId(a.company_id))
            except Exception:  # noqa: BLE001
                c = None
            names[a.company_id] = c.company_name if c else ""
        session = await ExamSession.find_one(ExamSession.student_id == student_id, ExamSession.assessment_id == aid)
        submission = await Submission.find_one(Submission.session_id == session.session_id) if session else None
        attempt = "not_started"
        if session:
            attempt = "in_progress" if session.status == "active" else ("disqualified" if session.disqualified else "completed")
        sched = a.scheduled_at
        if sched and sched.tzinfo is None:
            sched = sched.replace(tzinfo=timezone.utc)
        assessments.append({
            "id": str(a.id),
            "title": a.title,
            "description": a.description,
            "company_name": names[a.company_id],
            "duration_minutes": a.duration_minutes,
            "question_count": len(a.question_ids),
            "status": a.status,
            "scheduled_at": a.scheduled_at.isoformat() if a.scheduled_at else None,
            "live": a.status == "active" and (sched is None or sched <= now),
            "question_types": a.question_types,
            "attempt_status": attempt,
            "session_id": session.session_id if session else None,
            "score": submission.total_score if submission else None,
        })
    first_company = next(iter(names.values()), "")
    return {
        "student_name": student.name,
        "albus_id": student.albus_id,
        "college_id": student.college_id,
        "company_name": first_company,
        "assessments": assessments,
    }


@router.get("/student/results")
async def results(payload: StudentAccess):
    student = await _me(payload)
    subs = await Submission.find(Submission.student_id == str(student.id)).sort(-Submission.submitted_at).to_list()
    out = []
    for s in subs:
        a = c = None
        try:
            a = await Assessment.get(ObjectId(s.assessment_id))
            c = await Company.get(ObjectId(s.company_id))
        except Exception:  # noqa: BLE001
            pass
        session = await ExamSession.find_one(ExamSession.session_id == s.session_id)
        out.append({
            "session_id": s.session_id,
            "assessment_title": a.title if a else "Assessment",
            "company_name": c.company_name if c else "",
            "score": s.total_score,
            "time_taken_minutes": s.time_taken_minutes,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
            "disqualified": bool(session and session.disqualified),
        })
    return {"results": out}


@router.get("/student/invitations")
async def invitations(payload: StudentAccess):
    student = await _me(payload)
    items = await Invitation.find(Invitation.student_id == str(student.id)).sort(-Invitation.sent_at).to_list()
    return [
        {"company_name": i.company_name, "assessment_id": i.assessment_id, "assessment_title": i.assessment_title,
         "sent_at": i.sent_at.isoformat()}
        for i in items
    ]


@router.post("/student/mfa/setup")
async def mfa_setup(payload: StudentAccess):
    student = await _me(payload)
    if student.totp_enabled:
        raise BadRequestError("Authenticator already enabled")
    student.totp_pending_secret = mfa.new_secret()
    await student.save()
    return mfa.setup_payload(student.totp_pending_secret, student.albus_id or student.email)


@router.post("/student/mfa/enable")
async def mfa_enable(body: CodeBody, payload: StudentAccess):
    student = await _me(payload)
    await mfa.check_code(student, body.code, pending=True)
    return {"mfa_enabled": True}


@router.post("/student/mfa/disable")
async def mfa_disable(body: PasswordBody, payload: StudentAccess):
    student = await _me(payload)
    if not verify_password(body.password, student.hashed_password):
        raise UnauthorizedError("Wrong password")
    if student.totp_enabled:
        await mfa.check_code(student, body.code or "")
    student.totp_enabled = False
    student.totp_secret = None
    student.totp_pending_secret = None
    await student.save()
    return {"mfa_enabled": False}


@router.post("/student/account/delete")
async def delete_account(body: PasswordBody, payload: StudentAccess):
    """Permanently delete the account. The Albus ID is terminated and never reissued."""
    student = await _me(payload)
    if not verify_password(body.password, student.hashed_password):
        raise UnauthorizedError("Wrong password")
    if student.totp_enabled:
        await mfa.check_code(student, body.code or "")
    sid = str(student.id)
    if student.albus_id:
        rec = await AlbusIdRecord.find_one(AlbusIdRecord.albus_id == student.albus_id)
        if rec:
            rec.status = "terminated"
            rec.terminated_at = datetime.now(timezone.utc)
            await rec.save()
    await Invitation.find(Invitation.student_id == sid).delete()
    await UserSession.find(UserSession.email == student.email, UserSession.role == "student").delete()
    await student.delete()
    log_auth_event("student_delete", student.email, "student", True)
    return {"message": "Account deleted"}
