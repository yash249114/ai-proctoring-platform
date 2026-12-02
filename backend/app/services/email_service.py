"""Email service — async email sending with connection pooling."""

from __future__ import annotations

import asyncio
import logging
import smtplib
from html import escape
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import settings

logger = logging.getLogger(__name__)

_mail_configured = bool(settings.MAIL_USERNAME and settings.MAIL_PASSWORD)


async def send_exam_credentials(
    student_email: str,
    student_name: str,
    username: str,
    password: str,
    exam_link: str,
    assessment_title: str,
    duration_minutes: int,
    scheduled_at: str = "As soon as available",
) -> bool:
    if not _mail_configured:
        logger.warning("Mail not configured — skipping email to %s", student_email)
        return False

    html = _build_credential_email(student_name, assessment_title, scheduled_at, duration_minutes, username, password, exam_link)

    return await _send_email(student_email, f"Your Assessment Credentials - {assessment_title}", html)


async def send_otp_email(to_email: str, otp: str) -> bool:
    if not _mail_configured:
        logger.warning("Mail not configured — skipping OTP email to %s", to_email)
        return False

    html = f"""
    <h2>Email Verification</h2>
    <p>Your OTP is: <strong style="font-size:24px">{otp}</strong></p>
    <p>Valid for 10 minutes.</p>
    <p>If you did not register, ignore this email.</p>
    """

    return await _send_email(to_email, "Verify your Albus Account - OTP", html)


async def _send_email(to: str, subject: str, html: str) -> bool:
    loop = asyncio.get_event_loop()

    def _send() -> bool:
        msg = MIMEMultipart()
        msg["From"] = settings.MAIL_FROM or settings.MAIL_USERNAME
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(html, "html"))

        try:
            server = smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT, timeout=10)
            server.starttls()
            server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            server.sendmail(settings.MAIL_FROM or settings.MAIL_USERNAME, to, msg.as_string())
            server.quit()
            logger.info("Email sent to %s", to)
            return True
        except Exception as e:
            logger.error("Failed to send email to %s: %s", to, e)
            return False

    # Run blocking SMTP in thread pool
    return await loop.run_in_executor(None, _send)


def _build_credential_email(
    student_name: str,
    assessment_title: str,
    scheduled_at: str,
    duration_minutes: int,
    username: str,
    password: str,
    exam_link: str,
) -> str:
    return f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #e2e8f0; padding: 32px; border-radius: 12px;">
        <div style="text-align: center; margin-bottom: 24px;">
            <h1 style="color: #818cf8; margin: 0;">Albus Assessment Platform</h1>
        </div>
        <p>Dear <strong>{student_name}</strong>,</p>
        <p>You have been invited to take: <strong style="color: #818cf8;">{assessment_title}</strong></p>
        <p><strong>Scheduled:</strong> {scheduled_at}<br/>
        <strong>Duration:</strong> {duration_minutes} minutes</p>

        <div style="background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 20px; margin: 20px 0;">
            <h3 style="color: #818cf8; margin-top: 0;">Login Credentials</h3>
            <p><strong>Username:</strong> {username} (your college ID)</p>
            <p><strong>Password:</strong> <code style="background: #334155; padding: 2px 8px; border-radius: 4px;">{password}</code></p>
        </div>

        <div style="text-align: center; margin: 24px 0;">
            <a href="{exam_link}" style="background: #6366f1; color: white; padding: 12px 32px; text-decoration: none; border-radius: 8px; font-weight: 600;">Start Assessment</a>
        </div>

        <p style="font-size: 12px; color: #64748b; margin-top: 24px;">
            <strong>Terms:</strong> We do not store or share your personal data beyond this assessment.
        </p>
    </div>
    """


async def send_email(to: str, subject: str, body: str) -> bool:
    if not _mail_configured:
        logger.warning("Mail not configured — skipping email to %s", to)
        return False
    html = "<div style=\"font-family:Arial,sans-serif;white-space:pre-line\">" + escape(body) + "</div>"
    return await _send_email(to, subject, html)


async def send_assessment_invite(
    *, to: str, student_name: str, albus_id: str, company_name: str,
    assessment_title: str, duration_minutes: int, scheduled_at: str, exam_link: str,
) -> bool:
    if not _mail_configured:
        logger.warning("Mail not configured — skipping invite to %s", to)
        return False
    e = escape
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:560px;margin:0 auto;background:#0b0b12;color:#e4e4e7;padding:32px;border-radius:16px">
      <p style="color:#a78bfa;font-size:12px;letter-spacing:2px;text-transform:uppercase;margin:0">Albus assessment invite</p>
      <h2 style="margin:8px 0 16px;color:#fff">{e(company_name)} invited you to {e(assessment_title)}</h2>
      <p>Hi {e(student_name)},</p>
      <p><strong>{e(company_name)}</strong> has sent you an assessment on Albus.</p>
      <table style="width:100%;margin:16px 0;border-collapse:collapse;font-size:14px">
        <tr><td style="padding:6px 0;color:#a1a1aa">Assessment</td><td>{e(assessment_title)}</td></tr>
        <tr><td style="padding:6px 0;color:#a1a1aa">Duration</td><td>{duration_minutes} minutes</td></tr>
        <tr><td style="padding:6px 0;color:#a1a1aa">Available</td><td>{e(scheduled_at)}</td></tr>
        <tr><td style="padding:6px 0;color:#a1a1aa">Your Albus ID</td><td style="font-family:monospace">{e(albus_id)}</td></tr>
      </table>
      <p style="text-align:center;margin:28px 0">
        <a href="{e(exam_link)}" style="background:#7c3aed;color:#fff;padding:12px 28px;border-radius:10px;text-decoration:none;font-weight:600">Open assessment</a>
      </p>
      <p style="font-size:12px;color:#71717a">Sign in with your Albus account to start. Each assessment can be attempted once, with webcam proctoring.</p>
    </div>
    """
    return await _send_email(to, f"{company_name} sent you an assessment: {assessment_title}", html)
