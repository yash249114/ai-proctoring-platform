"""Tests for authentication endpoints."""

import uuid

import pytest


@pytest.fixture(autouse=True)
def _unique_email():
    """Each test gets a unique email prefix to avoid 409 collisions."""
    prefix = uuid.uuid4().hex[:8]
    return prefix


def _email(prefix: str, name: str) -> str:
    return f"{name}-{prefix}@test.com"


def test_company_register(client, _unique_email):
    resp = client.post(
        "/api/v1/auth/company/register",
        json={
            "company_name": "New Corp",
            "email": _email(_unique_email, "new"),
            "password": "strongpass123",
            "confirm_password": "strongpass123",
            "terms_accepted": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["message"] == "Registration successful"
    assert "company_id" in data


def test_company_register_duplicate_email(client, _unique_email):
    dup_email = _email(_unique_email, "dup")
    client.post(
        "/api/v1/auth/company/register",
        json={
            "company_name": "First Corp",
            "email": dup_email,
            "password": "strongpass123",
            "confirm_password": "strongpass123",
            "terms_accepted": True,
        },
    )
    resp = client.post(
        "/api/v1/auth/company/register",
        json={
            "company_name": "Second Corp",
            "email": dup_email,
            "password": "strongpass123",
            "confirm_password": "strongpass123",
            "terms_accepted": True,
        },
    )
    assert resp.status_code == 409


def test_company_login(client, _unique_email):
    login_email = _email(_unique_email, "login")
    client.post(
        "/api/v1/auth/company/register",
        json={
            "company_name": "Login Corp",
            "email": login_email,
            "password": "strongpass123",
            "confirm_password": "strongpass123",
            "terms_accepted": True,
        },
    )
    resp = client.post(
        "/api/v1/auth/company/login",
        json={"email": login_email, "password": "strongpass123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" not in data
    assert data["mfa_setup_required"] is True
    assert data["mfa_token"]


def test_company_login_invalid_credentials(client):
    resp = client.post(
        "/api/v1/auth/company/login",
        json={"email": "nonexistent@test.com", "password": "wrong"},
    )
    assert resp.status_code == 401


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"


def test_root_endpoint(client):
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "running"
