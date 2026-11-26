from __future__ import annotations

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.models.entities import Resume, ResumeSection, ResumeSkill
from app.schemas.schemas import MessageOut, ResumeList, ResumeOut
from app.services.resume_parser import extract_text, parse_resume
from app.services.storage import delete_stored, resolve_stored, save_file, validate_upload

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def _owned_resume(db, resume_id: int, user_id: int) -> Resume:
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user_id:
        # Same 404 for missing and foreign records prevents IDOR enumeration.
        raise AppError(404, "Resume not found", "not_found")
    return resume


def _out(resume: Resume) -> ResumeOut:
    return ResumeOut(
        id=resume.id, original_filename=resume.original_filename, mime_type=resume.mime_type,
        file_size=resume.file_size, is_primary=resume.is_primary, status=resume.status,
        created_at=resume.created_at, parsed_data=resume.parsed_data,
        sections=[{"section_type": s.section_type, "title": s.title, "content": s.content} for s in resume.sections],
        skills=[{"name": s.name, "category": s.category, "confidence": s.confidence} for s in resume.skills],
    )


@router.post("/upload", response_model=ResumeOut, status_code=201)
async def upload_resume(file: UploadFile = File(...), user: CurrentUser = None, db: DbDep = None,
                        request: Request = None) -> ResumeOut:
    data = await file.read()
    ext = validate_upload(data, file.filename, file.content_type, kind="resume")
    path, digest = save_file(data, user.id, ext, folder="resumes", original_name=file.filename)
    resume = Resume(
        user_id=user.id, original_filename=(file.filename or "resume")[:255],
        storage_path=path, mime_type=file.content_type or f"application/{ext}",
        file_size=len(data), file_hash=digest, status="processing",
    )
    db.add(resume)
    db.flush()
    try:
        raw = extract_text(path)
        if len(raw.strip()) < 40:
            raise AppError(422, "Could not extract enough readable text from the file", "parse_failed")
        parsed = parse_resume(raw)
        resume.raw_text = raw
        resume.parsed_data = parsed
        resume.status = "parsed"
        for idx, (key, content) in enumerate(parsed.get("sections", {}).items()):
            if content:
                db.add(ResumeSection(resume_id=resume.id, section_type=key,
                                     title=key.title(), content=content[:20000], order_index=idx))
        for skill in parsed.get("skills", []):
            db.add(ResumeSkill(resume_id=resume.id, name=skill["name"],
                               category=skill.get("category"), confidence=1.0))
    except AppError:
        resume.status = "failed"
        resume.parse_error = "Text extraction failed"
        db.commit()
        raise
    except Exception as exc:
        resume.status = "failed"
        resume.parse_error = str(exc)[:500]
        db.commit()
        raise AppError(422, "The resume could not be parsed", "parse_failed") from exc
    count = db.query(Resume).filter(Resume.user_id == user.id).count()
    if count == 1:
        resume.is_primary = True
    log_activity(db, user.id, "resume_uploaded", "resume", resume.id, {"filename": resume.original_filename}, request)
    db.commit()
    db.refresh(resume)
    return _out(resume)


@router.get("", response_model=ResumeList)
def list_resumes(user: CurrentUser, db: DbDep) -> ResumeList:
    items = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).all()
    return ResumeList(items=[_out(r) for r in items], total=len(items))


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, user: CurrentUser, db: DbDep) -> ResumeOut:
    return _out(_owned_resume(db, resume_id, user.id))


@router.get("/{resume_id}/download")
def download_resume(resume_id: int, user: CurrentUser, db: DbDep) -> FileResponse:
    resume = _owned_resume(db, resume_id, user.id)
    media = "application/pdf" if resume.original_filename.lower().endswith(".pdf") else (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    return FileResponse(resolve_stored(resume.storage_path), filename=resume.original_filename, media_type=media)


@router.post("/{resume_id}/primary", response_model=MessageOut)
def set_primary(resume_id: int, user: CurrentUser, db: DbDep) -> MessageOut:
    resume = _owned_resume(db, resume_id, user.id)
    db.query(Resume).filter(Resume.user_id == user.id).update({Resume.is_primary: False})
    resume.is_primary = True
    db.commit()
    return MessageOut(message="Primary resume updated")


@router.delete("/{resume_id}", response_model=MessageOut)
def delete_resume(resume_id: int, user: CurrentUser, db: DbDep, request: Request) -> MessageOut:
    resume = _owned_resume(db, resume_id, user.id)
    path = resume.storage_path
    db.delete(resume)
    db.commit()
    delete_stored(path)
    log_activity(db, user.id, "resume_deleted", "resume", resume_id, request=request)
    db.commit()
    return MessageOut(message="Resume deleted successfully")


@router.post("/{resume_id}/replace", response_model=ResumeOut)
async def replace_resume(resume_id: int, file: UploadFile = File(...), user: CurrentUser = None,
                         db: DbDep = None) -> ResumeOut:
    """Replace an existing resume's file while keeping its ID and history."""
    resume = _owned_resume(db, resume_id, user.id)
    data = await file.read()
    ext = validate_upload(data, file.filename, file.content_type, kind="resume")
    old_path = resume.storage_path
    path, digest = save_file(data, user.id, ext, folder="resumes")
    raw = extract_text(path)
    if len(raw.strip()) < 40:
        delete_stored(path)
        raise AppError(422, "Could not extract enough readable text", "parse_failed")
    parsed = parse_resume(raw)
    resume.original_filename = (file.filename or "resume")[:255]
    resume.storage_path = path
    resume.mime_type = file.content_type or f"application/{ext}"
    resume.file_size = len(data)
    resume.file_hash = digest
    resume.raw_text = raw
    resume.parsed_data = parsed
    resume.status = "parsed"
    db.query(ResumeSection).filter(ResumeSection.resume_id == resume.id).delete()
    db.query(ResumeSkill).filter(ResumeSkill.resume_id == resume.id).delete()
    for idx, (key, content) in enumerate(parsed.get("sections", {}).items()):
        if content:
            db.add(ResumeSection(resume_id=resume.id, section_type=key, title=key.title(),
                                 content=content[:20000], order_index=idx))
    for skill in parsed.get("skills", []):
        db.add(ResumeSkill(resume_id=resume.id, name=skill["name"], category=skill.get("category")))
    db.commit()
    db.refresh(resume)
    delete_stored(old_path)
    return _out(resume)
