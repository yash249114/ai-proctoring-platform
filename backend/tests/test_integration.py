"""Integration tests requiring MongoDB."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("MONGO_URI"),
    reason="MONGO_URI not set — skipping integration tests",
)
class TestMongoConnection:
    """Verify database connectivity and operations."""

    @pytest.mark.asyncio
    async def test_connect_and_ping(self):
        """Can connect to MongoDB and ping."""
        from motor.motor_asyncio import AsyncIOMotorClient

        client = AsyncIOMotorClient(os.getenv("MONGO_URI"))
        result = await client.admin.command("ping")
        assert result["ok"] == 1
        client.close()

    @pytest.mark.asyncio
    async def test_beanie_init(self):
        """Beanie can initialize with document models."""
        from beanie import init_beanie
        from motor.motor_asyncio import AsyncIOMotorClient

        from models.albus import Albus
        from models.assessment import Assessment
        from models.company import Company
        from models.question import Question
        from models.session import ExamSession
        from models.student import Student
        from models.submission import Submission

        client = AsyncIOMotorClient(os.getenv("MONGO_URI"))
        await init_beanie(
            database=client["test_ai_proctoring"],
            document_models=[
                Albus, Company, Student, Assessment, Question,
                ExamSession, Submission,
            ],
        )
        client.close()


@pytest.mark.integration
class TestAPIEndpoints:
    """Full API endpoint testing with real FastAPI test client."""

    @pytest.mark.asyncio
    async def test_health_endpoint(self):
        """Root endpoint returns status."""
        from fastapi.testclient import TestClient

        from app.main import app

        with TestClient(app) as client:
            resp = client.get("/")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "running"

    @pytest.mark.asyncio
    async def test_cors_headers(self):
        """CORS headers are present in responses."""
        from fastapi.testclient import TestClient

        from app.main import app

        with TestClient(app) as client:
            resp = client.options(
                "/",
                headers={
                    "Origin": "https://example.com",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert "access-control-allow-credentials" in resp.headers
