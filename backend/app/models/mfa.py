"""Shared TOTP fields mixed into every account model."""

from datetime import datetime

from pydantic import BaseModel


class MFAFields(BaseModel):
    totp_secret: str | None = None
    totp_pending_secret: str | None = None
    totp_enabled: bool = False
    totp_last_counter: int = 0
    mfa_failed_attempts: int = 0
    mfa_locked_until: datetime | None = None
