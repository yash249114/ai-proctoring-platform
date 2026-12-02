"""Issue final access/refresh tokens once every factor has been verified."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import Request

from app.config import settings
from app.core.auth import create_access_token, create_refresh_token
from app.core.exceptions import UnauthorizedError
from app.models.albus import Albus
from app.models.company import Company
from app.models.login_history import LoginHistory
from app.models.student import Student
from app.models.user_session import UserSession
from app.utils.device import detect_device

MODELS = {"company": Company, "student": Student, "albus": Albus}
MFA_REQUIRED_ROLES = ("company", "albus")


async def load_user(role: str, uid: str):
    model = MODELS.get(role)
    if not model:
        raise UnauthorizedError("Invalid account type")
    try:
        user = await model.get(ObjectId(uid))
    except Exception:  # noqa: BLE001
        user = None
    if not user:
        raise UnauthorizedError("Account not found")
    return user


async def record_login(email: str, role: str, success: bool, request: Request, reason: str = "") -> None:
    ua = request.headers.get("user-agent", "")
    await LoginHistory(
        email=email, role=role, success=success,
        ip_address=request.client.host if request.client else "",
        user_agent=ua, device=detect_device(ua), failure_reason=reason,
    ).insert()


async def _session(email: str, role: str, request: Request) -> tuple[str, str]:
    jti = str(uuid.uuid4())
    device = detect_device(request.headers.get("user-agent", ""))
    await UserSession(
        email=email, role=role, token_jti=jti, device=device,
        ip_address=request.client.host if request.client else "",
    ).insert()
    return jti, device


async def issue_tokens(role: str, user, request: Request, remember: bool = False) -> dict:
    jti, device = await _session(user.email, role, request)
    extra: dict = {"jti": jti, "device": device, "mfa": bool(getattr(user, "totp_enabled", False))}
    if remember:
        extra["exp"] = datetime.now(timezone.utc) + timedelta(days=settings.REMEMBER_ME_DAYS)

    if role == "company":
        extra.update(company_id=str(user.id), company_name=user.company_name)
        subject = user.email
        body = {"company_id": str(user.id), "company_name": user.company_name, "email": user.email}
    elif role == "student":
        extra.update(student_id=str(user.id), company_id=user.company_id, albus_id=user.albus_id)
        subject = user.albus_id or user.college_id or user.email
        body = {"student_id": str(user.id), "name": user.name, "email": user.email, "albus_id": user.albus_id}
    else:
        extra.update(admin_id=str(user.id))
        subject = user.email
        body = {"email": user.email}

    access = create_access_token(subject=subject, role=role, extra=extra)
    await record_login(user.email, role, True, request)
    return {
        "access_token": access,
        "token": access,
        "refresh_token": create_refresh_token(subject=subject, role=role),
        "token_type": "bearer",
        "role": role,
        "session_id": jti,
        **body,
    }
