"""Shared test fixtures and configuration."""

import os
import sys
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Use a separate test database to avoid polluting dev/prod data
os.environ.setdefault("DATABASE_NAME", "ai_proctoring_test")
os.environ.setdefault("RECAPTCHA_SECRET_KEY", "")
os.environ.setdefault("ALBUS_EMAIL", "admin@albus-test.dev")
os.environ.setdefault("ALBUS_PASSWORD", "AdminPass123")

from config import JWT_ALGORITHM, JWT_SECRET

pytest_plugins = ["pytest_asyncio"]


@pytest.fixture(scope="function")
def client():
    """FastAPI test client — uses app.main for both old and v1 routes."""
    from app.main import app

    if os.environ.get("TEST_MONGO_URI"):
        with TestClient(app) as c:
            yield c
        return
    from mongomock_motor import AsyncMongoMockClient

    with patch("app.main.AsyncIOMotorClient", AsyncMongoMockClient), TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def mock_mongo():
    """Mock MongoDB client."""
    with patch("motor.motor_asyncio.AsyncIOMotorClient") as m:
        yield m


@pytest.fixture(scope="function")
def mock_beanie():
    """Mock Beanie init."""
    with patch("beanie.init_beanie") as m:
        yield m


@pytest.fixture(scope="function")
def mock_openai():
    """Mock OpenAI/OpenRouter client via the eval_engine module."""
    mock_client = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = '{"score": 90, "verdict": "correct"}'
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    with patch("services.eval_engine.client", mock_client):
        with patch("services.eval_engine.OPENROUTER_API_KEY", "sk-test"):
            yield mock_client


def _make_token(sub, role, **extra):
    from app.config import settings as app_settings
    payload = {
        "sub": sub,
        "role": role,
        "iss": app_settings.JWT_ISSUER,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        **extra,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


@pytest.fixture
def auth_student():
    token = _make_token("s1", "student", student_id="s1", company_id="c1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_albus():
    token = _make_token("admin@albus.ai", "albus")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_company():
    token = _make_token("c1", "company", company_id="c1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers_student(auth_student):
    return auth_student


@pytest.fixture
def auth_headers_company(auth_company):
    return auth_company


@pytest.fixture
def test_question():
    return type("Question", (), {
        "id": "q1",
        "title": "Two Sum",
        "description": "Find indices that sum to target",
        "type": "coding",
        "difficulty": "easy",
        "constraints": "1 <= n <= 10^4",
        "sample_input": "[2,7],9",
        "sample_output": "[0,1]",
        "correct_answer": "[0,1]",
    })()


@pytest.fixture
def test_assessment():
    return type("Assessment", (), {
        "id": "a1",
        "title": "Python Basics",
        "duration_minutes": 60,
        "question_ids": ["q1"],
        "company_id": "c1",
    })()


@pytest.fixture
def test_student():
    return type("Student", (), {
        "student_id": "s1",
        "email": "s@test.com",
        "name": "Test",
        "company_id": "c1",
    })()
