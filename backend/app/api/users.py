from __future__ import annotations

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.core.security import hash_password, verify_password
from app.models.entities import User, UserProfile
from app.schemas.schemas import MessageOut, PasswordChange, ProfileOut, ProfileUpdate, UserOut, UserUpdate
from app.services.storage import delete_stored, resolve_stored, save_file, validate_upload

router = APIRouter(prefix="/users", tags=["Users"])


def _ensure_profile(db, user: User) -> UserProfile:
    if not user.profile:
        db.add(UserProfile(user_id=user.id))
        db.flush()
    return user.profile


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(user: CurrentUser) -> ProfileOut:
    profile = _ensure_profile_from(user)
    return ProfileOut.model_validate(profile)


def _ensure_profile_from(user: User) -> UserProfile:
    return user.profile or UserProfile(user_id=user.id, phone="", location="", headline="", summary="",
                                       linkedin_url="", github_url="", website_url="", avatar_path=None,
                                       desired_role="", experience_years=0)


@router.put("/me/profile", response_model=ProfileOut)
def update_profile(payload: ProfileUpdate, user: CurrentUser, db: DbDep, request: Request) -> ProfileOut:
    profile = _ensure_profile(db, user)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if field == "experience_years" and value is None:
            continue
        if field in {"linkedin_url", "github_url", "website_url"} and value:
            if not str(value).startswith(("http://", "https://")):
                raise AppError(422, f"{field} must start with http:// or https://", "invalid_url")
        setattr(profile, field, value)
    log_activity(db, user.id, "profile_updated", "user_profile", profile.id, request=request)
    db.commit()
    db.refresh(profile)
    return ProfileOut.model_validate(profile)


@router.put("/me", response_model=UserOut)
def update_user(payload: UserUpdate, user: CurrentUser, db: DbDep) -> UserOut:
    from sqlalchemy import select
    data = payload.model_dump(exclude_unset=True)
    if data.get("email"):
        new_email = str(data["email"]).lower().strip()
        exists = db.scalar(select(User).where(User.email == new_email, User.id != user.id))
        if exists:
            raise AppError(409, "Email is already in use", "email_exists")
        user.email = new_email
    if data.get("full_name"):
        user.full_name = data["full_name"].strip()
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/me/password", response_model=MessageOut)
def change_password(payload: PasswordChange, user: CurrentUser, db: DbDep) -> MessageOut:
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError(400, "Current password is incorrect", "invalid_password")
    user.password_hash = hash_password(payload.new_password)
    from sqlalchemy import select
    from app.models.entities import RefreshToken
    for token in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))):
        token.revoked_at = __import__("datetime").datetime.utcnow()
    db.commit()
    return MessageOut(message="Password updated successfully")


@router.post("/me/avatar", response_model=ProfileOut)
async def upload_avatar(file: UploadFile = File(...), user: CurrentUser = None, db: DbDep = None) -> ProfileOut:
    data = await file.read()
    ext = validate_upload(data, file.filename, file.content_type, kind="image")
    profile = _ensure_profile(db, user)
    old = profile.avatar_path
    path, _ = save_file(data, user.id, ext, folder="avatars")
    profile.avatar_path = path
    db.commit()
    db.refresh(profile)
    if old:
        delete_stored(old)
    return ProfileOut.model_validate(profile)


@router.get("/me/avatar")
def get_avatar(user: CurrentUser) -> FileResponse:
    profile = user.profile
    if not profile or not profile.avatar_path:
        raise AppError(404, "No profile picture uploaded", "avatar_not_found")
    return FileResponse(resolve_stored(profile.avatar_path), media_type="image/*")


@router.delete("/me", response_model=MessageOut)
def delete_account(user: CurrentUser, db: DbDep) -> MessageOut:
    """Secure account deletion: cascade removes all related records."""
    from app.services.storage import settings
    folder = settings.upload_path / "resumes" / str(user.id)
    avatar_folder = settings.upload_path / "avatars" / str(user.id)
    db.delete(user)
    db.commit()
    import shutil
    for directory in (folder, avatar_folder):
        shutil.rmtree(directory, ignore_errors=True)
    return MessageOut(message="Your account and all associated data have been permanently deleted.")
