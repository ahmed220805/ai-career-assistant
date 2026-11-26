"""Password hashing, JWT creation/verification and token hashing helpers."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher(time_cost=2, memory_cost=64 * 1024, parallelism=2)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def needs_rehash(hashed: str) -> bool:
    try:
        return _hasher.check_needs_rehash(hashed)
    except Exception:
        return False


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "type": "access",
        "jti": secrets.token_hex(8),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def create_refresh_token(subject: str) -> tuple[str, str, datetime]:
    """Return (plain token, sha256 digest, expiry). Only the digest is stored."""
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=settings.refresh_token_expire_days)
    token = secrets.token_urlsafe(48)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": expires,
        "type": "refresh",
        "jti": secrets.token_hex(8),
        "nonce": token[:12],
    }
    encoded = jwt.encode(payload, settings.secret_key, algorithm="HS256")
    raw = f"{encoded}.{token}"
    return raw, hash_token(raw), expires


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    try:
        parts = token.split(".")
        encoded = ".".join(parts[:3]) if len(parts) == 4 else token
        payload = jwt.decode(
            encoded, settings.secret_key, algorithms=["HS256"], options={"require": ["exp", "sub"]}
        )
        if payload.get("type") != expected_type:
            raise ValueError("invalid token type")
        if expected_type == "refresh":
            if len(parts) != 4 or not secrets.compare_digest(parts[3][:12], str(payload.get("nonce", ""))):
                raise ValueError("invalid refresh token")
        return payload
    except (jwt.PyJWTError, ValueError, IndexError) as exc:
        raise ValueError("Invalid or expired token") from exc


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def random_token() -> str:
    return secrets.token_urlsafe(32)
