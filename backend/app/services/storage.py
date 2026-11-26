"""Secure file storage helpers: signature validation, random names, safe paths."""
from __future__ import annotations

import hashlib
import io
import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.errors import AppError

ALLOWED = {
    "pdf": {
        "mime": {"application/pdf", "application/x-pdf"},
        "signatures": [b"%PDF-"],
        "extension": ".pdf",
    },
    "docx": {
        "mime": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                 "application/octet-stream"},
        "signatures": [b"PK\x03\x04"],
        "extension": ".docx",
    },
}
IMAGE_ALLOWED = {
    "png": (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    "jpeg": (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    "webp": (b"RIFF", "image/webp", ".webp"),
}


def _safe_filename(filename: str | None) -> str:
    name = os.path.basename(filename or "upload")
    name = "".join(c for c in name if c.isalnum() or c in "._- ").strip()
    return name[:180] or "upload"


def validate_upload(data: bytes, filename: str | None, mime: str | None, kind: str = "resume") -> str:
    """Validate file signature & MIME, return canonical extension."""
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if not data:
        raise AppError(400, "The uploaded file is empty", "empty_file")
    if len(data) > max_bytes:
        raise AppError(413, f"File too large. Maximum size is {settings.max_upload_mb} MB", "file_too_large")
    if b"\x00" in data[:1024] and kind == "resume":
        # PDFs contain binary data but not in the first bytes; DOCX is a ZIP.
        if not data.startswith(b"%PDF-") and not data.startswith(b"PK\x03\x04"):
            raise AppError(400, "Suspicious binary content detected", "invalid_file")

    if kind == "image":
        for label, (sig, expected_mime, _ext) in IMAGE_ALLOWED.items():
            if data.startswith(sig):
                if mime and mime != expected_mime and mime != "application/octet-stream":
                    raise AppError(400, "Image MIME type does not match its content", "mime_mismatch")
                return label
        raise AppError(400, "Only PNG, JPEG and WebP images are allowed", "invalid_image")

    ext = Path(_safe_filename(filename)).suffix.lower().lstrip(".")
    rule = ALLOWED.get(ext)
    if not rule:
        raise AppError(400, "Only PDF and DOCX resumes are allowed", "invalid_extension")
    if mime and mime not in rule["mime"]:
        raise AppError(400, "File MIME type does not match its extension", "mime_mismatch")
    if not any(data.startswith(sig) for sig in rule["signatures"]):
        raise AppError(400, "File content is not a valid PDF or DOCX document", "invalid_signature")
    # DOCX must be a readable zip containing word/document.xml
    if ext == "docx":
        import zipfile
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                names = zf.namelist()
                if "word/document.xml" not in names:
                    raise AppError(400, "Invalid DOCX structure", "invalid_docx")
                if any(".." in n for n in names):
                    raise AppError(400, "Unsafe file paths inside document", "unsafe_docx")
        except AppError:
            raise
        except Exception as exc:
            raise AppError(400, "Could not read DOCX file", "invalid_docx") from exc
    return ext


def save_file(data: bytes, user_id: int, ext: str, folder: str = "resumes", original_name: str | None = None) -> tuple[str, str]:
    """Store bytes under a random server-side name. Returns (relative_path, sha256)."""
    directory = settings.upload_path / folder / str(user_id)
    directory.mkdir(parents=True, exist_ok=True)
    random_name = f"{uuid.uuid4().hex}.{ext}"
    target = directory / random_name
    # Defence-in-depth: ensure resolved path stays inside upload root.
    root = settings.upload_path.resolve()
    if root not in target.resolve().parents:
        raise AppError(400, "Invalid storage path", "path_error")
    target.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    return str(target.relative_to(settings.upload_path)).replace("\\", "/"), digest


def resolve_stored(relative_path: str) -> Path:
    root = settings.upload_path.resolve()
    target = (root / relative_path).resolve()
    if root not in target.parents or not target.is_file():
        raise AppError(404, "File not found", "file_not_found")
    return target


def delete_stored(relative_path: str | None) -> None:
    if not relative_path:
        return
    try:
        resolve_stored(relative_path).unlink(missing_ok=True)
    except AppError:
        pass


def bytes_to_upload(data: bytes, filename: str, mime: str) -> "UploadFile":
    return UploadFile(file=io.BytesIO(data), filename=filename, headers={"content-type": mime})
