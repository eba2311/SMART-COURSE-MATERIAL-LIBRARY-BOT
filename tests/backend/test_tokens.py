"""Unit tests for JWT access and file tokens."""
from unittest.mock import patch

import pytest

from backend.security.errors import AppError
from backend.security.tokens import (
    create_access_token,
    decode_access_token,
    decode_file_token,
    sign_file_token,
)


def test_access_token_round_trip():
    token = create_access_token("user-123", "moderator", "uni-456")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "moderator"
    assert payload["university_id"] == "uni-456"


def test_access_token_no_university():
    token = create_access_token("u1", "super_admin", None)
    payload = decode_access_token(token)
    assert payload["university_id"] is None


def test_invalid_access_token_raises():
    with pytest.raises(AppError) as exc_info:
        decode_access_token("not.a.valid.token")
    assert exc_info.value.status_code == 401


def test_tampered_access_token_raises():
    token = create_access_token("u1", "student", None)
    # Corrupt the signature portion
    parts = token.split(".")
    tampered = f"{parts[0]}.{parts[1]}.invalidsig"
    with pytest.raises(AppError):
        decode_access_token(tampered)


def test_file_token_round_trip():
    token = sign_file_token("staging/abc/file.pdf", "file.pdf")
    payload = decode_file_token(token)
    assert payload["key"] == "staging/abc/file.pdf"
    assert payload["filename"] == "file.pdf"


def test_expired_file_token_raises():
    # Create a token and backdate its expiry
    with patch("backend.security.tokens.utcnow") as mock_now:
        from datetime import UTC, datetime
        mock_now.return_value = datetime(2020, 1, 1, tzinfo=UTC)
        token = sign_file_token("key", "file.pdf")
    with pytest.raises(AppError) as exc_info:
        decode_file_token(token)
    assert exc_info.value.status_code == 401
