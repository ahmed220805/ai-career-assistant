from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_token
from app.database.session import get_db
from app.models.entities import User

DbDep = Annotated[Session, Depends(get_db)]


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    db: DbDep = None,
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(401, "Authentication required", "unauthorized")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_token(token, "access")
    except ValueError:
        raise AppError(401, "Invalid or expired access token", "invalid_token")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise AppError(401, "Account is inactive or no longer exists", "inactive_user")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def log_activity(db: Session, user_id: int | None, action: str,
                 entity_type: str | None = None, entity_id: str | None = None,
                 details: dict | None = None, request=None) -> None:
    from app.models.entities import UserActivityLog
    ip = None
    ua = None
    if request is not None:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent", "")[:300]
    db.add(UserActivityLog(
        user_id=user_id, action=action, entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details, ip_address=ip, user_agent=ua,
    ))
