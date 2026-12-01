"""Password reset — token generation and verification."""

import uuid
from datetime import datetime, timedelta, timezone

from app.config import settings


def generate_reset_token() -> str:
    return str(uuid.uuid4())


def get_reset_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS)


def is_reset_token_expired(expires_at: datetime) -> bool:
    return datetime.now(timezone.utc) > expires_at
