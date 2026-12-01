"""Audit logging — structured audit trail for security events."""

import json
import logging
from datetime import datetime, timezone

audit_logger = logging.getLogger("audit")


def log_auth_event(
    event: str,
    email: str,
    role: str,
    success: bool,
    ip_address: str = "",
    user_agent: str = "",
    failure_reason: str = "",
    extra: dict | None = None,
) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "email": email,
        "role": role,
        "success": success,
        "ip_address": ip_address,
        "user_agent": user_agent,
        "failure_reason": failure_reason,
    }
    if extra:
        record.update(extra)
    level = logging.INFO if success else logging.WARNING
    audit_logger.log(level, json.dumps(record))
