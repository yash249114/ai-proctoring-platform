"""Application settings — environment variables & .env via Pydantic-settings."""

from __future__ import annotations

import os
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

# A Gemini key works through Google's OpenAI-compatible endpoint, so it can stand in for OpenRouter.
if os.getenv("GEMINI_API_KEY") and not os.getenv("OPENROUTER_API_KEY"):
    os.environ["OPENROUTER_API_KEY"] = os.environ["GEMINI_API_KEY"]
    os.environ["OPENROUTER_BASE_URL"] = "https://generativelanguage.googleapis.com/v1beta/openai"
    os.environ["OPENROUTER_MODEL"] = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    os.environ["CHAT_MODELS"] = os.getenv("GEMINI_CHAT_MODELS", "gemini-flash-latest,gemini-flash-lite-latest")


class Settings(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──
    APP_NAME: str = "Albus — AI Proctored Assessment Platform"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    BASE_DIR: Path = Path(__file__).resolve().parent.parent

    # ── Database ──
    MONGO_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "ai_proctoring"

    # ── Auth ──
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24
    JWT_REFRESH_EXPIRE_HOURS: int = 720  # 30 days
    JWT_ISSUER: str = "albus"

    # ── OTP ──
    OTP_LENGTH: int = 6
    OTP_EXPIRY_SECONDS: int = 300  # 5 minutes
    OTP_RESEND_COOLDOWN: int = 30  # seconds
    OTP_MAX_ATTEMPTS: int = 5

    # ── Password Reset ──
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = 1

    # ── Session ──
    SESSION_LIMIT_PER_USER: int = 10  # max concurrent sessions
    REMEMBER_ME_DAYS: int = 30

    # ── MFA (TOTP) ──
    MFA_ISSUER: str = "Albus"
    MFA_TOKEN_MINUTES: int = 10
    MFA_MAX_ATTEMPTS: int = 5
    MFA_LOCK_MINUTES: int = 10
    BLOCK_FREE_EMAIL_DOMAINS: bool = True

    # ── AI assistant ──
    CHAT_MODELS: str = (
        "google/gemma-4-31b-it:free,"
        "z-ai/glm-5.3:free,"
        "nvidia/nemotron-3-ultra-550b-a55b:free,"
        "nvidia/nemotron-3.5-lightning:free"
    )

    # ── Rate Limiting ──
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_LOGIN_PER_MINUTE: int = 5
    RATE_LIMIT_OTP_PER_MINUTE: int = 3
    RATE_LIMIT_GLOBAL: str = "100/hour"

    # ── Super Admin ──
    ALBUS_EMAIL: str = "yaswanthrajmouli@albus.ai"
    ALBUS_PASSWORD: str = ""
    DEMO_MODE: bool = False  # seeds fixed demo accounts (test@company.com, test@student, admin@yash). Never on a public deployment

    # ── OpenRouter / LLM ──
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "google/gemma-4-31b-it:free"

    # ── Email ──
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = ""
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_PORT: int = 587

    # ── Frontend ──
    FRONTEND_URL: str = "http://localhost:5173"

    # ── CORS ──
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.CORS_ORIGINS.strip()
        if raw.startswith("["):
            import json
            return json.loads(raw)
        return [o.strip() for o in raw.split(",") if o.strip()] or ["*"]

    # ── Redis ──
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Rate Limiting ──
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_DEFAULT: str = "100/hour"

    # ── Upload / Storage ──
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    STORAGE_BACKEND: str = "s3"
    S3_ENDPOINT: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET: str = "albus"
    S3_REGION: str = "us-east-1"
    S3_PUBLIC_URL: str = ""

    # ── Proctoring ──
    MAX_TAB_SWITCHES: int = 5
    MAX_PHONE_DETECTIONS: int = 3
    MAX_FACE_AWAY_SECONDS: int = 15
    TAB_AWAY_THRESHOLD_SECONDS: int = 10

    # ── Code Execution (Docker sandbox) ──
    EXECUTION_TIMEOUT_SECONDS: int = 5  # per test case
    EXECUTION_MAX_MEMORY_MB: int = 256
    EXECUTION_MAX_OUTPUT_SIZE: int = 65536  # 64KB
    EXECUTION_BACKEND: str = "local"  # "local" (rlimit subprocess) | "docker"
    EXECUTION_DOCKER_CMD: str = "docker"  # Windows without Docker Desktop: "wsl -d Ubuntu --exec docker"
    EXECUTION_ENABLED: bool = True

    # ── Background Tasks ──
    EVALUATION_QUEUE: str = "evaluation"


settings = Settings()
