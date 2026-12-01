"""OTP generation and verification service."""

import random
import string
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.core.exceptions import BadRequestError, TooManyRequestsError
from app.models.otp import OTP


def generate_otp(length: int | None = None) -> str:
    length = length or settings.OTP_LENGTH
    return "".join(random.choices(string.digits, k=length))


async def request_otp(email: str, purpose: str) -> OTP:

    existing = await OTP.find(
        OTP.email == email,
        OTP.purpose == purpose,
        OTP.verified == False,  # noqa: E712
    ).sort(-OTP.created_at).first_or_none()

    if existing and not existing.is_expired():
        cooldown = settings.OTP_RESEND_COOLDOWN
        elapsed = (datetime.now(timezone.utc) - existing.created_at).total_seconds()
        if elapsed < cooldown:
            remaining = int(cooldown - elapsed)
            raise TooManyRequestsError(f"Please wait {remaining}s before requesting a new OTP")

    await OTP.find(
        OTP.email == email,
        OTP.purpose == purpose,
        OTP.verified == False,  # noqa: E712
    ).delete()

    code = generate_otp()
    otp = OTP(
        email=email,
        otp_code=code,
        purpose=purpose,
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
    )
    await otp.insert()
    return otp


async def verify_otp(email: str, purpose: str, code: str) -> OTP:

    otp = await OTP.find(
        OTP.email == email,
        OTP.purpose == purpose,
        OTP.verified == False,  # noqa: E712
    ).sort(-OTP.created_at).first_or_none()

    if not otp:
        raise BadRequestError("No OTP found. Request a new one.")

    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise BadRequestError("Too many failed attempts. Request a new OTP.")

    otp.attempts += 1

    if otp.is_expired():
        await otp.save()
        raise BadRequestError("OTP has expired. Request a new one.")

    if otp.otp_code != code:
        await otp.save()
        raise BadRequestError("Invalid OTP code.")

    otp.verified = True
    await otp.save()
    return otp
