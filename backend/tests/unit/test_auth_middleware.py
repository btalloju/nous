"""
Unit tests for JWT creation and verification in app.middleware.auth.
"""
import pytest
from unittest.mock import MagicMock
from fastapi import HTTPException
from jose import jwt

from app.config import settings
from app.middleware.auth import create_access_token, verify_token


def test_create_token_is_string():
    """create_access_token() returns a non-empty string."""
    token = create_access_token()
    assert isinstance(token, str)
    assert len(token) > 0


def test_token_round_trip():
    """A created token can be decoded and the sub claim equals 'nous-user'."""
    token = create_access_token()
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert payload.get("sub") == "nous-user"


def test_verify_token_accepts_valid():
    """verify_token() returns 'nous-user' for a valid token."""
    token = create_access_token()
    credentials = MagicMock()
    credentials.credentials = token
    result = verify_token(credentials)
    assert result == "nous-user"


def test_verify_token_rejects_wrong_secret():
    """A token signed with a different secret raises HTTP 401."""
    token = jwt.encode(
        {"sub": "nous-user"},
        "wrong-secret",
        algorithm=settings.jwt_algorithm,
    )
    credentials = MagicMock()
    credentials.credentials = token
    with pytest.raises(HTTPException) as exc_info:
        verify_token(credentials)
    assert exc_info.value.status_code == 401


def test_verify_token_rejects_tampered():
    """A token with tampered payload raises HTTP 401."""
    token = create_access_token()
    # Flip one character in the payload segment to break the signature
    parts = token.split(".")
    payload_b64 = parts[1]
    # Toggle the last character
    tampered = payload_b64[:-1] + ("A" if payload_b64[-1] != "A" else "B")
    bad_token = ".".join([parts[0], tampered, parts[2]])
    credentials = MagicMock()
    credentials.credentials = bad_token
    with pytest.raises(HTTPException) as exc_info:
        verify_token(credentials)
    assert exc_info.value.status_code == 401
