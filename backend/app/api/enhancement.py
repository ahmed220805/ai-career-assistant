from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.models.entities import JobDescription, Resume, ResumeEnhancement
from app.schemas.schemas import EnhanceRequest, EnhanceSaveRequest
from app.services import export_service
from app.services.ai import SYSTEM_EDITOR, ai_service
from app.services.enhancement_service import enhance
from app.services.storage import resolve_stored, save_file

router = APIRouter(prefix="/resume", tags=["Resume Enhancement"])


def _owned(db, resume_id: int, user_id: int) -> Resume:
    r = db.get(Resume, resume_id)
    if not r or r.user_id != user_id:
        raise AppError(404, "Resume not found", "not_found")
    return r


@router.post("/enhance", status_code=201)
async def generate_enhancement(payload: EnhanceRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    resume = _owned(db, payload.resume_id, user.id)
    if not resume.raw_text:
        raise AppError(422, "Resume has no readable text", "no_resume_text")
    result = enhance(resume.raw_text, resume.parsed_data or {}, payload.job_description, payload.job_title)

    # Optional LLM rewrite of individual suggestions; original facts are always preserved.
    llm = await ai_service.generate_json(
        SYSTEM_EDITOR,
        "Suggestions JSON:\n" + str(result["suggestions"])[:6000] +
        "\nReturn JSON: {\"improvements\": [{\"id\": \"...\", \"improved\": \"...\"}]}. "
        "Rewrite only supplied text. Never invent facts.",
    )
    if isinstance(llm, dict) and isinstance(llm.get("improvements"), list):
        by_id = {s["id"]: s for s in result["suggestions"]}
        for item in llm["improvements"]:
            if not isinstance(item, dict):
                continue
            sid = str(item.get("id", ""))
            improved = item.get("improved")
            if sid in by_id and isinstance(improved, str) and 10 < len(improved) < 8000:
                by_id[sid]["improved"] = improved
                if sid == "summary":
                    result["enhanced_content"]["summary"] = improved
                if sid == "experience":
                    result["enhanced_content"]["experience"] = improved
    record = ResumeEnhancement(
        user_id=user.id, resume_id=resume.id, job_description_id=None,
        original_content=result["original_content"], enhanced_content=result["enhanced_content"],
        suggestions=result["suggestions"], status="draft",
    )
    db.add(record)
    log_activity(db, user.id, "resume_enhancement", "resume", resume.id, request=request)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id, "resume_id": record.resume_id, "status": record.status,
        "original_content": record.original_content, "enhanced_content": record.enhanced_content,
        "suggestions": record.suggestions, "weak_sections": result["weak_sections"],
        "format_tips": result["format_tips"], "created_at": record.created_at.isoformat(),
    }


@router.get("/enhancements")
def list_enhancements(user: CurrentUser, db: DbDep) -> list[dict]:
    rows = (db.query(ResumeEnhancement).filter(ResumeEnhancement.user_id == user.id)
            .order_by(ResumeEnhancement.created_at.desc()).all())
    return [{
        "id": r.id, "resume_id": r.resume_id, "status": r.status, "created_at": r.created_at.isoformat(),
        "suggestion_count": len(r.suggestions), "downloaded": bool(r.file_path_pdf or r.file_path_docx),
    } for r in rows]


@router.get("/enhancements/{enhancement_id}")
def get_enhancement(enhancement_id: int, user: CurrentUser, db: DbDep) -> dict:
    row = db.get(ResumeEnhancement, enhancement_id)
    if not row or row.user_id != user.id:
        raise AppError(404, "Enhancement not found", "not_found")
    return {
        "id": row.id, "resume_id": row.resume_id, "status": row.status,
        "original_content": row.original_content, "enhanced_content": row.enhanced_content,
        "suggestions": row.suggestions, "accepted": row.accepted,
        "created_at": row.created_at.isoformat(),
    }


@router.post("/enhance/save")
def save_enhancement(payload: EnhanceSaveRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    row = db.get(ResumeEnhancement, payload.enhancement_id)
    if not row or row.user_id != user.id:
        raise AppError(404, "Enhancement not found", "not_found")
    resume = db.get(Resume, row.resume_id)
    if not resume:
        raise AppError(404, "Resume not found", "not_found")
    # Rebuild the JSON list so SQLAlchemy marks the column as modified;
    # mutating nested dicts in place is not tracked for JSON columns.
    updated_suggestions = []
    for suggestion in row.suggestions:
        item = dict(suggestion)
        if item.get("id") in payload.accepted_ids:
            item["accepted"] = True
        updated_suggestions.append(item)
    row.suggestions = updated_suggestions
    row.accepted = payload.accepted_ids
    enhanced = dict(row.enhanced_content)
    for key, value in payload.edited_content.items():
        if key in {"summary", "experience", "skills"} and isinstance(value, str):
            enhanced[key] = value[:20000]
    row.enhanced_content = enhanced
    row.status = "saved"
    if payload.generate_files:
        parsed = resume.parsed_data or {}
        pdf_bytes = export_service.build_pdf(parsed, enhanced)
        docx_bytes = export_service.build_docx(parsed, enhanced)
        pdf_path, _ = save_file(pdf_bytes, user.id, "pdf", folder="enhanced")
        docx_path, _ = save_file(docx_bytes, user.id, "docx", folder="enhanced")
        row.file_path_pdf, row.file_path_docx = pdf_path, docx_path
    log_activity(db, user.id, "enhancement_saved", "enhancement", row.id, request=request)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id, "status": row.status, "accepted": row.accepted,
        "download_pdf": f"/api/resume/enhancements/{row.id}/download/pdf",
        "download_docx": f"/api/resume/enhancements/{row.id}/download/docx",
        "message": "Enhanced resume saved successfully",
    }


@router.get("/enhancements/{enhancement_id}/download/{fmt}")
def download_enhancement(enhancement_id: int, fmt: str, user: CurrentUser, db: DbDep) -> FileResponse:
    if fmt not in {"pdf", "docx"}:
        raise AppError(400, "Unsupported format", "invalid_format")
    row = db.get(ResumeEnhancement, enhancement_id)
    if not row or row.user_id != user.id:
        raise AppError(404, "Enhancement not found", "not_found")
    path = row.file_path_pdf if fmt == "pdf" else row.file_path_docx
    if not path:
        raise AppError(404, "File has not been generated yet", "file_not_found")
    media = "application/pdf" if fmt == "pdf" else (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    return FileResponse(resolve_stored(path), filename=f"enhanced_resume.{fmt}", media_type=media)
