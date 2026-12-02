"""Shared auth endpoints — public config and the TOTP second step for every role."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.config import settings
from app.core import mfa
from app.core.exceptions import BadRequestError
from app.core.issue import issue_tokens, load_user

router = APIRouter(tags=["Auth"])


class MFASetupBody(BaseModel):
    mfa_token: str


class MFAVerifyBody(BaseModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=8)


@router.get("/auth/config")
async def auth_config():
    return {
        "recaptcha_site_key": settings.RECAPTCHA_SITE_KEY if not settings.TURNSTILE_SECRET_KEY else "",
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
        "mfa_issuer": settings.MFA_ISSUER,
    }


def mfa_challenge(role: str, user, remember: bool = False) -> dict | None:
    """Return the second-step payload a login must answer, or None if no second step applies."""
    if user.totp_enabled:
        return {"mfa_required": True, "mfa_token": mfa.create_mfa_token(role=role, uid=str(user.id), stage="verify", remember=remember)}
    if role in ("company", "albus"):
        return {"mfa_setup_required": True, "mfa_token": mfa.create_mfa_token(role=role, uid=str(user.id), stage="setup", remember=remember)}
    return None


@router.post("/auth/mfa/setup")
async def mfa_setup(body: MFASetupBody):
    p = mfa.decode_mfa_token(body.mfa_token)
    if p["stage"] != "setup":
        raise BadRequestError("Authenticator already configured")
    user = await load_user(p["role"], p["sub"])
    if user.totp_enabled:
        raise BadRequestError("Authenticator already configured")
    user.totp_pending_secret = user.totp_pending_secret or mfa.new_secret()
    await user.save()
    return mfa.setup_payload(user.totp_pending_secret, user.email)


@router.post("/auth/mfa/verify")
async def mfa_verify(body: MFAVerifyBody, request: Request):
    p = mfa.decode_mfa_token(body.mfa_token)
    user = await load_user(p["role"], p["sub"])
    await mfa.check_code(user, body.code, pending=p["stage"] == "setup")
    return await issue_tokens(p["role"], user, request, remember=bool(p.get("remember")))
