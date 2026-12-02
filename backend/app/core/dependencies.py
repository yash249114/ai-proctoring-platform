"""FastAPI dependency injection — role-based auth guards (CompanyAccess, StudentAccess, AlbusAccess)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth import decode_token, is_token_expired
from app.core.exceptions import ForbiddenError, UnauthorizedError

security = HTTPBearer(auto_error=False)

ALLOWED_ROLES = ("albus", "company", "student")


def get_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict[str, Any]:
    if credentials is None:
        raise UnauthorizedError("Missing authorization header")
    try:
        payload = decode_token(credentials.credentials)
    except Exception:  # noqa: BLE001
        raise UnauthorizedError("Invalid or expired token") from None
    if is_token_expired(payload):
        raise UnauthorizedError("Token has expired")
    if payload.get("type") in ("mfa", "refresh"):
        raise UnauthorizedError("Invalid token type")
    return payload


def require_role(*roles: str):
    def _checker(payload: dict[str, Any] = Depends(get_token_payload)) -> dict[str, Any]:
        role = payload.get("role")
        if role not in roles:
            raise ForbiddenError(f"Requires one of: {', '.join(roles)}")
        return payload
    return _checker


TokenPayload = Annotated[dict[str, Any], Depends(get_token_payload)]
AlbusAccess = Annotated[dict[str, Any], Depends(require_role("albus"))]
CompanyAccess = Annotated[dict[str, Any], Depends(require_role("company"))]
StudentAccess = Annotated[dict[str, Any], Depends(require_role("student"))]
CompanyOrAlbusAccess = Annotated[dict[str, Any], Depends(require_role("company", "albus"))]
AnyAuthenticated = Annotated[dict[str, Any], Depends(require_role("albus", "company", "student"))]
