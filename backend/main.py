"""Compatibility entry point: `uvicorn main:app` serves the v2 application."""

from app.main import app  # noqa: F401
