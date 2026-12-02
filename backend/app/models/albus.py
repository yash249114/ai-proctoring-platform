"""Albus super-admin model."""

from beanie import Document

from app.models.mfa import MFAFields


class Albus(Document, MFAFields):
    email: str
    hashed_password: str
    role: str = "albus"

    class Settings:
        name = "albus"
        indexes = [
            [("email", 1)],
        ]
