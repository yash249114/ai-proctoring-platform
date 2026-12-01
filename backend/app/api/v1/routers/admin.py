"""Admin portal router — separate from public auth, never linked in navigation."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    verify_password,
)
from app.core.dependencies import AlbusAccess
from app.core.exceptions import UnauthorizedError
from app.models.albus import Albus
from app.models.company import Company
from app.models.login_history import LoginHistory
from app.models.student import Student
from app.schemas.auth import AlbusLoginRequest
from app.utils.audit import log_auth_event
from app.utils.captcha import verify_captcha

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post("/login")
async def admin_login(body: AlbusLoginRequest):
    await verify_captcha(body.captcha_token)

    admin = await Albus.find_one(Albus.email == body.email)
    if not admin or not verify_password(body.password, admin.hashed_password):
        log_auth_event("admin_login", body.email, "albus", False, failure_reason="Invalid credentials")
        raise UnauthorizedError("Invalid credentials")

    access = create_access_token(
        subject=admin.email,
        role="albus",
        extra={"admin_id": str(admin.id)},
    )
    refresh = create_refresh_token(subject=admin.email, role="albus")
    log_auth_event("admin_login", body.email, "albus", True)

    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "role": "albus",
    }


@router.get("/portal")
async def admin_portal(payload: AlbusAccess):
    total_companies = await Company.count()
    total_students = await Student.count()
    recent_logins = (
        await LoginHistory.find()
        .sort(-LoginHistory.timestamp)
        .limit(20)
        .to_list()
    )

    return {
        "email": payload["sub"],
        "role": "albus",
        "stats": {
            "total_companies": total_companies,
            "total_students": total_students,
        },
        "recent_activity": [
            {
                "email": h.email,
                "role": h.role,
                "success": h.success,
                "timestamp": h.timestamp.isoformat(),
            }
            for h in recent_logins
        ],
    }
