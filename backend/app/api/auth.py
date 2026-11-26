from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from app.api.deps import DbDep, log_activity
from app.core.config import settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token, create_refresh_token, decode_token, hash_password,
    hash_token, random_token, verify_password,
)
from app.models.entities import PasswordResetToken, RefreshToken, User, UserProfile
from app.services.email import EmailDeliveryError, send_password_reset_email
from app.schemas.schemas import (
    ForgotPasswordRequest, LoginRequest, MessageOut, RefreshRequest,
    RegisterRequest, ResetPasswordRequest, TokenPair,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=TokenPair, status_code=201)
def register(payload: RegisterRequest, db: DbDep, request: Request) -> TokenPair:
    email = str(payload.email).lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError(409, "An account with this email already exists", "email_exists")
    user = User(email=email, password_hash=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id))
    access = create_access_token(str(user.id))
    raw, digest, expires = create_refresh_token(str(user.id))
    db.add(RefreshToken(user_id=user.id, token_hash=digest, expires_at=expires))
    log_activity(db, user.id, "register", "user", user.id, request=request)
    db.commit()
    return TokenPair(access_token=access, refresh_token=raw, expires_in=settings.access_token_expire_minutes * 60)


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: DbDep, request: Request) -> TokenPair:
    email = str(payload.email).lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    # Constant work for unknown users to reduce user enumeration timing.
    valid = verify_password(payload.password, user.password_hash) if user else verify_password(payload.password, hash_password("dummy-password-123"))
    if not user or not valid:
        log_activity(db, user.id if user else None, "login_failed", details={"email_domain": email.split("@")[-1]}, request=request)
        db.commit()
        raise AppError(401, "Invalid email or password", "invalid_credentials")
    if not user.is_active:
        raise AppError(403, "This account has been deactivated", "account_inactive")
    access = create_access_token(str(user.id))
    raw, digest, expires = create_refresh_token(str(user.id))
    db.add(RefreshToken(user_id=user.id, token_hash=digest, expires_at=expires))
    log_activity(db, user.id, "login", "user", user.id, request=request)
    db.commit()
    return TokenPair(access_token=access, refresh_token=raw, expires_in=settings.access_token_expire_minutes * 60)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: DbDep) -> TokenPair:
    try:
        claims = decode_token(payload.refresh_token, "refresh")
    except ValueError:
        raise AppError(401, "Invalid or expired refresh token", "invalid_refresh_token")
    digest = hash_token(payload.refresh_token)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == digest))
    if not record or record.revoked_at or record.expires_at < datetime.utcnow():
        raise AppError(401, "Refresh token is no longer valid", "invalid_refresh_token")
    user = db.get(User, int(claims["sub"]))
    if not user or not user.is_active:
        raise AppError(401, "User not found", "invalid_refresh_token")
    # Rotation: revoke old token, issue a new pair.
    record.revoked_at = datetime.utcnow()
    access = create_access_token(str(user.id))
    raw, new_digest, expires = create_refresh_token(str(user.id))
    record.replaced_by = new_digest
    db.add(RefreshToken(user_id=user.id, token_hash=new_digest, expires_at=expires))
    db.commit()
    return TokenPair(access_token=access, refresh_token=raw, expires_in=settings.access_token_expire_minutes * 60)


@router.post("/logout", response_model=MessageOut)
def logout(payload: RefreshRequest, db: DbDep, authorization: str | None = None) -> MessageOut:
    digest = hash_token(payload.refresh_token)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == digest))
    if record and not record.revoked_at:
        record.revoked_at = datetime.utcnow()
        db.commit()
    return MessageOut(message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(payload: ForgotPasswordRequest, db: DbDep, request: Request, response: Response) -> MessageOut:
    # Fail before any account lookup so the response reveals nothing about the address.
    if not settings.email_configured and not settings.debug:
        raise AppError(503, "Password reset email is not configured on this deployment.", "email_not_configured")
    email = str(payload.email).lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    # Always return the same message to avoid account enumeration.
    if user:
        raw = random_token()
        db.add(PasswordResetToken(
            user_id=user.id, token_hash=hash_token(raw),
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        ))
        log_activity(db, user.id, "password_reset_requested", request=request)
        db.commit()
        if settings.email_configured:
            origin = settings.frontend_origin.rstrip("/")
            reset_url = f"{origin}/reset-password?token={quote(raw)}"
            try:
                send_password_reset_email(email, reset_url)
            except EmailDeliveryError:
                # Do not disclose whether the address exists in production.
                logger.warning("Reset email could not be delivered for a request")
                if settings.debug:
                    raise AppError(503, "Could not send the reset email.", "email_delivery_failed")
        # Development-only convenience for exercising the flow without SMTP.
        if settings.debug:
            response.headers["X-Dev-Reset-Token"] = raw
    else:
        db.commit()
    return MessageOut(message="If this email is registered, a reset link has been sent.")


@router.post("/reset-password", response_model=MessageOut)
def reset_password(payload: ResetPasswordRequest, db: DbDep) -> MessageOut:
    digest = hash_token(payload.token)
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == digest))
    if not record or record.used_at or record.expires_at < datetime.utcnow():
        raise AppError(400, "This reset link is invalid or has expired", "invalid_reset_token")
    user = db.get(User, record.user_id)
    if not user:
        raise AppError(400, "This reset link is invalid", "invalid_reset_token")
    user.password_hash = hash_password(payload.new_password)
    record.used_at = datetime.utcnow()
    # Revoke all existing refresh tokens after a password change.
    for token in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))):
        token.revoked_at = datetime.utcnow()
    db.commit()
    return MessageOut(message="Password has been reset. Please sign in with your new password.")
