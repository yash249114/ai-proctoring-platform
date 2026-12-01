"""Albus super-admin model."""

from beanie import Document


class Albus(Document):
    email: str
    hashed_password: str
    role: str = "albus"

    class Settings:
        name = "albus"
        indexes = [
            [("email", 1)],
        ]
