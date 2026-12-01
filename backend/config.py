"""Application configuration — loads environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Database ──
MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DATABASE_NAME: str = os.getenv("DATABASE_NAME", "ai_proctoring")

# ── Auth ──
JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRE_HOURS: int = 24

# ── LLM Gateway (LiteLLM) ──
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "google/gemma-3-12b-it:free")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")

# ── Qdrant Vector Database ──
QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
QDRANT_COLLECTION_QUESTIONS: str = "questions"
QDRANT_COLLECTION_SOLUTIONS: str = "solutions"
QDRANT_COLLECTION_KNOWLEDGE: str = "knowledge_base"
QDRANT_COLLECTION_STUDENT_PROFILES: str = "student_profiles"

# ── Embeddings ──
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5")
EMBEDDING_DEVICE: str = os.getenv("EMBEDDING_DEVICE", "cpu")
EMBEDDING_DIMENSION: int = 1024

# ── Observability ──
LANGFUSE_PUBLIC_KEY: str = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY: str = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST: str = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
OTEL_EXPORTER_OTLP_ENDPOINT: str = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
OTLP_ENDPOINT: str = os.getenv("OTLP_ENDPOINT", "http://localhost:4318/v1/traces")
OTEL_SERVICE_NAME: str = os.getenv("OTEL_SERVICE_NAME", "ai-proctoring")
ENABLE_TRACING: str = os.getenv("ENABLE_TRACING", "false")
SENTRY_DSN: str = os.getenv("SENTRY_DSN", "")
SENTRY_TRACES_SAMPLE_RATE: str = os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")
ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
RELEASE_VERSION: str = os.getenv("RELEASE_VERSION", "unknown")
CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

# ── Proctoring Thresholds ──
MAX_TAB_SWITCHES: int = int(os.getenv("MAX_TAB_SWITCHES", "5"))
MAX_PHONE_DETECTIONS: int = int(os.getenv("MAX_PHONE_DETECTIONS", "3"))
MAX_FACE_AWAY_SECONDS: int = int(os.getenv("MAX_FACE_AWAY_SECONDS", "15"))
RISK_SCORE_WARNING: float = float(os.getenv("RISK_SCORE_WARNING", "0.5"))
RISK_SCORE_DISQUALIFY: float = float(os.getenv("RISK_SCORE_DISQUALIFY", "0.8"))

# ── Email (fastapi-mail) ──
MAIL_USERNAME: str = os.getenv("MAIL_USERNAME", "")
MAIL_PASSWORD: str = os.getenv("MAIL_PASSWORD", "")
MAIL_FROM: str = os.getenv("MAIL_FROM", "")
MAIL_SERVER: str = os.getenv("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT: int = int(os.getenv("MAIL_PORT", "587"))

# ── Logging ──
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# ── Frontend URL (for email links) ──
FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")