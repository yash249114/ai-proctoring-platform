"""CAPTCHA verification — Cloudflare Turnstile & Google reCAPTCHA."""

import httpx

from app.config import settings


async def verify_turnstile(token: str) -> bool:
    if not settings.TURNSTILE_SECRET_KEY:
        return True
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={"secret": settings.TURNSTILE_SECRET_KEY, "response": token},
        )
        data = resp.json()
        return data.get("success", False)


async def verify_recaptcha(token: str) -> bool:
    if not settings.RECAPTCHA_SECRET_KEY:
        return True
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={"secret": settings.RECAPTCHA_SECRET_KEY, "response": token},
        )
        data = resp.json()
        return data.get("success", False)


async def verify_captcha(token: str | None) -> None:
    from app.core.exceptions import BadRequestError

    if not settings.TURNSTILE_SECRET_KEY and not settings.RECAPTCHA_SECRET_KEY:
        return
    if not token:
        raise BadRequestError("CAPTCHA verification required")
    if settings.TURNSTILE_SECRET_KEY:
        if not await verify_turnstile(token):
            raise BadRequestError("CAPTCHA verification failed")
    elif settings.RECAPTCHA_SECRET_KEY:
        if not await verify_recaptcha(token):
            raise BadRequestError("CAPTCHA verification failed")
