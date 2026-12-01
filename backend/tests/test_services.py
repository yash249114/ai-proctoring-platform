"""Tests for internal services — pure unit tests, no DB needed."""

from datetime import datetime, timedelta, timezone

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    is_token_expired,
    verify_password,
)


class TestAuthUtils:
    def test_password_hashing(self):
        hashed = hash_password("testpass123")
        assert hashed != "testpass123"
        assert verify_password("testpass123", hashed)
        assert not verify_password("wrongpass", hashed)

    def test_access_token_creation(self):
        token = create_access_token("user@test.com", "company", {"company_id": "abc123"})
        payload = decode_token(token)
        assert payload["sub"] == "user@test.com"
        assert payload["role"] == "company"
        assert payload["company_id"] == "abc123"
        assert payload["type"] == "access"
        assert payload["iss"] is not None

    def test_refresh_token_creation(self):
        token = create_refresh_token("user@test.com", "company")
        payload = decode_token(token)
        assert payload["sub"] == "user@test.com"
        assert payload["type"] == "refresh"

    def test_token_expired(self):
        expired_payload = {"exp": (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()}
        assert is_token_expired(expired_payload)

        valid_payload = {"exp": (datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()}
        assert not is_token_expired(valid_payload)

    def test_token_roles(self):
        token = create_access_token("admin@albus.ai", "albus")
        payload = decode_token(token)
        assert payload["role"] == "albus"

        token = create_access_token("student@test.com", "student", {"student_id": "s1"})
        payload = decode_token(token)
        assert payload["role"] == "student"
        assert payload["student_id"] == "s1"
