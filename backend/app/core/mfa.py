"""TOTP (RFC 6238) multi-factor authentication helpers.

Works with Google Authenticator, Microsoft Authenticator, Authy, 1Password and
any other standard TOTP app.
"""

from __future__ import annotations

import base64
import io
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import pyotp
import qrcode
import qrcode.image.svg
from jose import JWTError, jwt

from app.config import settings
from app.core.exceptions import BadRequestError, UnauthorizedError

STEP = 30


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, account: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=account, issuer_name=settings.MFA_ISSUER)


def qr_data_uri(uri: str) -> str:
    img = qrcode.make(uri, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode()


def match_counter(secret: str, code: str, last_counter: int = 0) -> int | None:
    """Return the matched time-step counter, or None. Rejects replayed codes."""
    code = (code or "").strip().replace(" ", "")
    if not (code.isdigit() and len(code) == 6):
        return None
    totp = pyotp.TOTP(secret)
    now = int(time.time()) // STEP
    for c in (now, now - 1, now + 1):
        if c > last_counter and totp.generate_otp(c) == code:
            return c
    return None


def create_mfa_token(*, role: str, uid: str, stage: str, remember: bool = False) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": uid,
        "role": role,
        "stage": stage,  # "setup" | "verify"
        "remember": remember,
        "type": "mfa",
        "iss": settings.JWT_ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=settings.MFA_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_mfa_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM], issuer=settings.JWT_ISSUER)
    except JWTError:
        raise UnauthorizedError("Verification session expired. Sign in again.") from None
    if payload.get("type") != "mfa":
        raise UnauthorizedError("Invalid verification session")
    return payload


async def check_code(user, code: str, *, pending: bool = False) -> None:
    """Verify a TOTP code for a user document, with lockout and replay protection."""
    now = datetime.now(timezone.utc)
    locked = user.mfa_locked_until
    if locked and locked.tzinfo is None:
        locked = locked.replace(tzinfo=timezone.utc)
    if locked and locked > now:
        raise BadRequestError("Too many wrong codes. Try again in a few minutes.")
    secret = user.totp_pending_secret if pending else user.totp_secret
    if not secret:
        raise BadRequestError("Authenticator is not set up")
    counter = match_counter(secret, code, 0 if pending else user.totp_last_counter)
    if counter is None:
        user.mfa_failed_attempts += 1
        if user.mfa_failed_attempts >= settings.MFA_MAX_ATTEMPTS:
            user.mfa_locked_until = now + timedelta(minutes=settings.MFA_LOCK_MINUTES)
            user.mfa_failed_attempts = 0
        await user.save()
        raise BadRequestError("Invalid authentication code")
    user.mfa_failed_attempts = 0
    user.mfa_locked_until = None
    user.totp_last_counter = counter
    if pending:
        user.totp_secret = user.totp_pending_secret
        user.totp_pending_secret = None
        user.totp_enabled = True
    await user.save()


def setup_payload(secret: str, account: str) -> dict[str, str]:
    uri = provisioning_uri(secret, account)
    return {"secret": secret, "otpauth_uri": uri, "qr": qr_data_uri(uri)}
