"""
Sentry error tracking integration.

Captures unhandled exceptions and performance data.
"""

import os
import logging

logger = logging.getLogger(__name__)


def setup_sentry(app):
    """Initialize Sentry SDK if SENTRY_DSN is configured."""
    dsn = os.getenv("SENTRY_DSN", "")
    if not dsn:
        logger.info("SENTRY_DSN not set — skipping Sentry setup")
        return

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.asyncio import AsyncioIntegration
        from sentry_sdk.integrations.logging import LoggingIntegration

        sentry_sdk.init(
            dsn=dsn,
            environment=os.getenv("ENVIRONMENT", "development"),
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
            profiles_sample_rate=float(os.getenv("SENTRY_PROFILES_SAMPLE_RATE", "0.1")),
            integrations=[
                FastApiIntegration(),
                AsyncioIntegration(),
                LoggingIntegration(level=logging.WARNING, event_level=logging.ERROR),
            ],
            send_default_pii=False,
            release=os.getenv("RELEASE_VERSION", "unknown"),
        )
        logger.info("Sentry initialized (DSN: %s…)", dsn[:20])
    except ImportError:
        logger.warning("sentry_sdk not installed — skipping Sentry")
    except Exception as exc:
        logger.warning("Sentry init failed: %s", exc)
