"""Unit tests for password hashing and JWT/token security helpers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token, create_refresh_token, decode_token, hash_password,
    hash_token, needs_rehash, random_token, verify_password,
)


def test_password_hashing_uses_argon2_and_verifies():
    hashed = hash_password("Correct-Horse-9")
    assert hashed.startswith("$argon2")
    assert hashed != "Correct-Horse-9"
    assert verify_password("Correct-Horse-9", hashed) is True
    assert verify_password("wrong-password", hashed) is False
    assert needs_rehash(hashed) is False


def test_token_hashing_is_deterministic_and_one_way():
    token = random_token()
    digest = hash_token(token)
    assert len(digest) == 64
    assert digest == hash_token(token)
    assert token not in digest


def test_access_token_round_trip_and_type_enforcement():
    token = create_access_token("42", {"role": "admin"})
    payload = decode_token(token, "access")
    assert payload["sub"] == "42"
    assert payload["type"] == "access"
    assert payload["role"] == "admin"
    assert "exp" in payload and "jti" in payload
    with pytest.raises(ValueError):
        decode_token(token, "refresh")


def test_expired_access_token_is_rejected():
    expired = jwt.encode(
        {
            "sub": "1",
            "type": "access",
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        },
        settings.secret_key,
        algorithm="HS256",
    )
    with pytest.raises(ValueError):
        decode_token(expired, "access")


def test_tampered_signature_is_rejected():
    token = create_access_token("7")
    head, body, sig = token.split(".")
    tampered = f"{head}.{body}.{sig[:-3]}AAA"
    with pytest.raises(ValueError):
        decode_token(tampered, "access")


def test_refresh_token_round_trip_and_nonce_binding():
    raw, digest, expires = create_refresh_token("42")
    assert raw.count(".") == 3
    assert digest == hash_token(raw)
    assert expires > datetime.now(timezone.utc)
    payload = decode_token(raw, "refresh")
    assert payload["sub"] == "42"
    assert payload["type"] == "refresh"
    # Tamper with the secret nonce suffix while keeping a valid JWT.
    parts = raw.split(".")
    parts[3] = "A" * len(parts[3])
    with pytest.raises(ValueError):
        decode_token(".".join(parts), "refresh")
