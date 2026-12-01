"""Company v1 router — auth, profile, sessions, admin management."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request

from app.config import settings
from app.core.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.core.dependencies import CompanyAccess
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.models.company import Company
from app.models.login_history import LoginHistory
from app.models.user_session import UserSession
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    OTPRequest,
    OTPVerifyRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionInfo,
)
from app.utils.audit import log_auth_event
from app.utils.captcha import verify_captcha
from app.utils.device import detect_device
from app.utils.otp_service import request_otp, verify_otp
from app.utils.password_reset import generate_reset_token, get_reset_expiry, is_reset_token_expired

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Company"])


async def _record_login(
    email: str, role: str, success: bool, request: Request, reason: str = "",
) -> None:
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    await LoginHistory(
        email=email,
        role=role,
        success=success,
        ip_address=ip,
        user_agent=ua,
        device=detect_device(ua),
        failure_reason=reason,
    ).insert()


async def _create_session(email: str, role: str, device: str, ip: str) -> str:
    jti = str(uuid.uuid4())
    await UserSession(
        email=email,
        role=role,
        token_jti=jti,
        device=device,
        ip_address=ip,
    ).insert()
    return jti


@router.post("/auth/company/register")
async def register(body: RegisterRequest, request: Request):
    await verify_captcha(body.captcha_token)

    existing = await Company.find_one(Company.email == body.email)
    if existing:
        raise ConflictError("A company with this email already exists")

    company = Company(
        company_name=body.company_name,
        email=body.email,
        hashed_password=hash_password(body.password),
        terms_accepted=True,
        is_verified=True,
        is_email_verified=True,
    )
    await company.insert()
    log_auth_event("company_register", body.email, "company", True)
    await _record_login(body.email, "company", True, request)

    return {"message": "Registration successful", "company_id": str(company.id)}


@router.post("/auth/company/login")
async def login(body: LoginRequest, request: Request):
    await verify_captcha(body.captcha_token)

    company = await Company.find_one(Company.email == body.email)
    if not company or not verify_password(body.password, company.hashed_password):
        log_auth_event("company_login", body.email, "company", False, failure_reason="Invalid credentials")
        await _record_login(body.email, "company", False, request, "Invalid credentials")
        raise UnauthorizedError("Invalid credentials")

    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    device = detect_device(ua)
    session_id = await _create_session(body.email, "company", device, ip)

    extra = {
        "company_id": str(company.id),
        "company_name": company.company_name,
        "jti": session_id,
        "device": device,
    }
    if body.remember_me:
        extra["exp"] = datetime.now(timezone.utc) + timedelta(days=settings.REMEMBER_ME_DAYS)

    access = create_access_token(subject=company.email, role="company", extra=extra)
    refresh = create_refresh_token(subject=company.email, role="company")
    log_auth_event("company_login", body.email, "company", True)
    await _record_login(body.email, "company", True, request)

    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "role": "company",
        "company_id": str(company.id),
        "company_name": company.company_name,
        "email": company.email,
        "session_id": session_id,
    }


@router.post("/auth/company/otp-request")
async def request_login_otp(body: OTPRequest, request: Request):
    await verify_captcha(body.captcha_token)

    company = await Company.find_one(Company.email == body.email)
    if not company:
        raise NotFoundError("Company", body.email)

    otp = await request_otp(body.email, body.purpose)
    log_auth_event("otp_request", body.email, "company", True)

    from app.services.email_service import send_email
    await send_email(
        to=body.email,
        subject="Your Login OTP",
        body=f"Your OTP is: {otp.otp_code}\nExpires in {settings.OTP_EXPIRY_SECONDS // 60} minutes.",
    )

    return {"message": "OTP sent", "expires_in": settings.OTP_EXPIRY_SECONDS}


@router.post("/auth/company/otp-verify")
async def verify_login_otp(body: OTPVerifyRequest, request: Request):
    await verify_otp(body.email, body.purpose, body.otp_code)

    company = await Company.find_one(Company.email == body.email)
    if not company:
        raise NotFoundError("Company", body.email)

    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    device = detect_device(ua)
    session_id = await _create_session(body.email, "company", device, ip)

    extra = {
        "company_id": str(company.id),
        "company_name": company.company_name,
        "jti": session_id,
        "auth_method": "otp",
        "device": device,
    }

    access = create_access_token(subject=company.email, role="company", extra=extra)
    refresh = create_refresh_token(subject=company.email, role="company")
    log_auth_event("company_otp_login", body.email, "company", True)
    await _record_login(body.email, "company", True, request)

    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "role": "company",
        "company_id": str(company.id),
        "company_name": company.company_name,
        "email": company.email,
        "session_id": session_id,
    }


@router.post("/auth/company/forgot-password")
async def forgot_password(body: ForgotPasswordRequest, request: Request):
    await verify_captcha(body.captcha_token)

    company = await Company.find_one(Company.email == body.email)
    if not company:
        raise NotFoundError("Company", body.email)

    token = generate_reset_token()
    company.reset_token = token
    company.reset_token_expires = get_reset_expiry()
    await company.save()

    from app.services.email_service import send_email
    reset_url = f"{settings.FRONTEND_URL}/reset-password?email={body.email}&token={token}"
    await send_email(
        to=body.email,
        subject="Password Reset",
        body=f"Reset your password here: {reset_url}\nLink expires in {settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS} hour(s).",
    )

    log_auth_event("forgot_password", body.email, "company", True)
    return {"message": "Password reset link sent"}


@router.post("/auth/company/reset-password")
async def reset_password(body: ResetPasswordRequest):
    company = await Company.find_one(Company.email == body.email)
    if not company:
        raise NotFoundError("Company", body.email)
    if not company.reset_token or company.reset_token != body.token:
        raise BadRequestError("Invalid reset token")
    if not company.reset_token_expires or is_reset_token_expired(company.reset_token_expires):
        raise BadRequestError("Reset token has expired")

    company.hashed_password = hash_password(body.new_password)
    company.reset_token = None
    company.reset_token_expires = None
    await company.save()

    await UserSession.find(UserSession.email == body.email).update({"$set": {"revoked": True}})

    log_auth_event("password_reset", body.email, "company", True)
    return {"message": "Password reset successfully"}


@router.get("/company/me")
async def get_company_profile(payload: CompanyAccess):
    company = await Company.find_one(Company.email == payload["sub"])
    return {
        "company_name": company.company_name,
        "email": company.email,
        "is_verified": company.is_verified,
        "assessment_count": company.assessment_count,
        "active_students": company.active_students,
    }


@router.get("/company/sessions")
async def list_sessions(payload: CompanyAccess):
    sessions = await UserSession.find(
        UserSession.email == payload["sub"],
        UserSession.revoked == False,  # noqa: E712
    ).sort(-UserSession.created_at).to_list()

    return [
        SessionInfo(
            session_id=s.token_jti,
            device=s.device,
            ip_address=s.ip_address,
            created_at=s.created_at.isoformat(),
            last_active=s.last_active.isoformat(),
            revoked=s.revoked,
        )
        for s in sessions
    ]


@router.post("/company/sessions/{session_id}/revoke")
async def revoke_session(session_id: str, payload: CompanyAccess):
    session = await UserSession.find_one(
        UserSession.token_jti == session_id,
        UserSession.email == payload["sub"],
    )
    if not session:
        raise NotFoundError("Session", session_id)

    session.revoked = True
    session.revoked_at = datetime.now(timezone.utc)
    await session.save()
    return {"message": "Session revoked"}


@router.get("/company/login-history")
async def login_history(payload: CompanyAccess):
    history = await LoginHistory.find(
        LoginHistory.email == payload["sub"],
    ).sort(-LoginHistory.timestamp).limit(50).to_list()

    return [
        {
            "success": h.success,
            "ip_address": h.ip_address,
            "device": h.device,
            "timestamp": h.timestamp.isoformat(),
            "failure_reason": h.failure_reason,
        }
        for h in history
    ]
