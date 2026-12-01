"""AI-specific configuration loaded from environment."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ProviderConfig:
    """Configuration for a single LLM provider."""
    name: str
    api_key_env: str
    base_url: str
    default_model: str
    models: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class AIConfig:
    """Central AI configuration — no hardcoded values, all from env."""

    # ── Qdrant ──
    qdrant_url: str = field(
        default_factory=lambda: os.getenv("QDRANT_URL", "http://localhost:6333")
    )
    qdrant_api_key: str = field(
        default_factory=lambda: os.getenv("QDRANT_API_KEY", "")
    )

    # ── Embeddings ──
    embedding_model: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")
    )
    embedding_device: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_DEVICE", "cpu")
    )
    embedding_dimension: int = field(
        default_factory=lambda: int(os.getenv("EMBEDDING_DIMENSION", "1024"))
    )

    # ── Langfuse ──
    langfuse_public_key: str = field(
        default_factory=lambda: os.getenv("LANGFUSE_PUBLIC_KEY", "")
    )
    langfuse_secret_key: str = field(
        default_factory=lambda: os.getenv("LANGFUSE_SECRET_KEY", "")
    )
    langfuse_host: str = field(
        default_factory=lambda: os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    )

    # ── OpenTelemetry ──
    otel_endpoint: str = field(
        default_factory=lambda: os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    )
    otel_service_name: str = field(
        default_factory=lambda: os.getenv("OTEL_SERVICE_NAME", "ai-proctoring")
    )

    # ── Proctoring ──
    max_tab_switches: int = field(
        default_factory=lambda: int(os.getenv("MAX_TAB_SWITCHES", "5"))
    )
    max_phone_detections: int = field(
        default_factory=lambda: int(os.getenv("MAX_PHONE_DETECTIONS", "3"))
    )
    max_face_away_seconds: int = field(
        default_factory=lambda: int(os.getenv("MAX_FACE_AWAY_SECONDS", "15"))
    )
    risk_score_warning: float = field(
        default_factory=lambda: float(os.getenv("RISK_SCORE_WARNING", "0.5"))
    )
    risk_score_disqualify: float = field(
        default_factory=lambda: float(os.getenv("RISK_SCORE_DISQUALIFY", "0.8"))
    )

    @property
    def providers(self) -> Dict[str, ProviderConfig]:
        """LLM provider configurations built from env vars."""
        return {
            "openrouter": ProviderConfig(
                name="openrouter",
                api_key_env="OPENROUTER_API_KEY",
                base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
                default_model=os.getenv("OPENROUTER_MODEL", "google/gemma-3-12b-it:free"),
                models={
                    "fast": os.getenv("OPENROUTER_FAST_MODEL", "google/gemma-3-12b-it:free"),
                    "balanced": os.getenv("OPENROUTER_BALANCED_MODEL", "anthropic/claude-3-haiku"),
                    "premium": os.getenv("OPENROUTER_PREMIUM_MODEL", "openai/gpt-4o"),
                    "code": os.getenv("OPENROUTER_CODE_MODEL", "deepseek/deepseek-coder"),
                },
            ),
            "openai": ProviderConfig(
                name="openai",
                api_key_env="OPENAI_API_KEY",
                base_url="https://api.openai.com/v1",
                default_model="gpt-4o-mini",
                models={
                    "fast": "gpt-4o-mini",
                    "balanced": "gpt-4o",
                    "premium": "gpt-4o",
                },
            ),
            "anthropic": ProviderConfig(
                name="anthropic",
                api_key_env="ANTHROPIC_API_KEY",
                base_url="https://api.anthropic.com",
                default_model="claude-3-haiku-20240307",
                models={
                    "fast": "claude-3-haiku-20240307",
                    "balanced": "claude-sonnet-4-20250514",
                    "premium": "claude-sonnet-4-20250514",
                },
            ),
            "groq": ProviderConfig(
                name="groq",
                api_key_env="GROQ_API_KEY",
                base_url="https://api.groq.com/openai/v1",
                default_model="llama-3.1-8b-instant",
                models={
                    "fast": "llama-3.1-8b-instant",
                    "balanced": "llama-3.1-70b-versatile",
                },
            ),
        }

    def get_provider_api_key(self, provider: str) -> str:
        """Get API key for a provider."""
        config = self.providers.get(provider)
        if config:
            return os.getenv(config.api_key_env, "")
        return ""


# Singleton
ai_config = AIConfig()
