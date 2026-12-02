"""Admin portal router — separate from public auth, never linked in navigation."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.core.dependencies import AlbusAccess
from app.models.company import Company
from app.models.login_history import LoginHistory
from app.models.student import Student

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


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
