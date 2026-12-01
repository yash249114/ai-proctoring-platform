"""End-to-end API tests — tests multiple endpoints in sequence."""

import uuid

import pytest


@pytest.mark.e2e
class TestAuthFlow:
    """End-to-end authentication flow."""

    def test_register_login_flow(self, client):
        uid = uuid.uuid4().hex[:8]
        email = f"e2e-{uid}@test.com"
        register_resp = client.post(
            "/api/v1/auth/company/register",
            json={
                "company_name": "E2E Corp",
                "email": email,
                "password": "StrongPass1!",
                "terms_accepted": True,
            },
        )
        assert register_resp.status_code == 200
        company_id = register_resp.json()["company_id"]

        login_resp = client.post(
            "/api/v1/auth/company/login",
            json={"email": email, "password": "StrongPass1!"},
        )
        assert login_resp.status_code == 200
        data = login_resp.json()
        assert "access_token" in data
        assert data["role"] == "company"
        assert data["company_id"] == company_id


@pytest.mark.e2e
class TestHealthCheck:
    """End-to-end health endpoint checks."""

    def test_health_root(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "running"
        assert "version" in data

    def test_health_endpoint(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"

    def test_cors_headers(self, client):
        resp = client.options(
            "/",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" in resp.headers
