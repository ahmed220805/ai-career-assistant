"""PDF / DOCX resume text extraction and structured field parsing."""
from __future__ import annotations

import io
import re
from pathlib import Path

from app.core.errors import AppError
from app.services.nlp import dedupe_preserve, dedupe_preserve as _dedupe, extract_skills, normalize, split_sections
from app.services.storage import resolve_stored


def extract_text(path: str | Path) -> str:
    """Extract textual content from a stored PDF or DOCX file."""
    p = resolve_stored(str(path)) if not Path(path).is_absolute() else Path(path)
    ext = p.suffix.lower()
    try:
        if ext == ".pdf":
            import pdfplumber
            with pdfplumber.open(str(p)) as pdf:
                pages = []
                for page in pdf.pages:
                    pages.append(page.extract_text() or "")
                return "\n".join(pages)
        if ext == ".docx":
            from docx import Document
            doc = Document(str(p))
            parts = [para.text for para in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            return "\n".join(parts)
    except AppError:
        raise
    except Exception as exc:
        raise AppError(422, "The resume file could not be parsed", "parse_failed") from exc
    raise AppError(400, "Unsupported resume format", "invalid_extension")


EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}")

DEGREE_WORDS = [
    "bachelor", "master", "btech", "b.tech", "mtech", "m.tech", "bsc", "msc", "bca", "mca", "mba", "phd",
    "doctorate", "associate", "diploma", "hsc", "ssc", "high school", "b.a", "m.a", "b.com", "m.com", "be", "me",
]
CERT_WORDS = ["certified", "certification", "certificate", "course", "training", "license", "professional"]


def _looks_like_name(line: str) -> bool:
    clean = line.strip()
    words = clean.split()
    if not (2 <= len(words) <= 5):
        return False
    if any(ch.isdigit() for ch in clean):
        return False
    if any(w.lower() in {"resume", "cv", "curriculum", "vitae", "profile", "summary"} for w in words):
        return False
    return all(re.match(r"^[A-Z][A-Za-z.'-]*$", w) for w in words)


def _extract_name(text: str, sections: dict[str, str]) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()][:12]
    for line in lines:
        if EMAIL_RE.search(line) or PHONE_RE.fullmatch(line.strip()):
            continue
        if _looks_like_name(line):
            return line
    return ""


def _extract_education(text: str, sections: dict[str, str]) -> list[str]:
    source = sections.get("education") or text
    lines = [l.strip(" •-") for l in source.splitlines() if l.strip()]
    out = []
    for line in lines:
        low = line.lower()
        if any(w in low for w in DEGREE_WORDS):
            out.append(line[:300])
    return dedupe_preserve(out)[:8]


def _extract_experience(text: str, sections: dict[str, str]) -> list[str]:
    source = sections.get("experience") or sections.get("projects") or ""
    lines = [l.strip(" •-*") for l in source.splitlines() if len(l.strip()) > 25]
    return dedupe_preserve(lines)[:20]


def _extract_projects(text: str, sections: dict[str, str]) -> list[str]:
    source = sections.get("projects") or ""
    lines = [l.strip(" •-*") for l in source.splitlines() if len(l.strip()) > 15]
    return dedupe_preserve(lines)[:12]


def _extract_certifications(text: str, sections: dict[str, str]) -> list[str]:
    source = sections.get("certifications") or text
    lines = [l.strip(" •-*") for l in source.splitlines() if l.strip()]
    out = [l[:250] for l in lines if any(w in l.lower() for w in CERT_WORDS) and 5 < len(l) < 250]
    return dedupe_preserve(out)[:10]


LANGUAGE_WORDS = ["english", "hindi", "spanish", "french", "german", "tamil", "telugu", "bengali", "marathi",
                  "mandarin", "arabic", "japanese", "korean", "italian", "portuguese", "russian", "urdu", "nepali"]


def _extract_languages(text: str, sections: dict[str, str]) -> list[str]:
    source = sections.get("languages") or text
    found = [lang.title() for lang in LANGUAGE_WORDS if re.search(rf"\b{lang}\b", normalize(source))]
    return dedupe_preserve(found)[:10]


def _extract_summary(text: str, sections: dict[str, str]) -> str:
    source = sections.get("summary") or ""
    if not source:
        lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 60]
        source = lines[0] if lines else ""
    return re.sub(r"\s+", " ", source)[:2000].strip()


def parse_resume(text: str) -> dict:
    """Parse raw resume text into structured data stored in resumes.parsed_data."""
    clean = re.sub(r"\n{3,}", "\n\n", (text or "").replace("\r", ""))
    sections = split_sections(clean)
    skills = extract_skills(clean)
    phone_match = PHONE_RE.search(clean)
    phone = phone_match.group(0).strip() if phone_match else ""
    email_match = EMAIL_RE.search(clean)
    lines = [l.strip() for l in clean.splitlines() if l.strip()]
    return {
        "full_name": _extract_name(clean, sections),
        "email": email_match.group(0) if email_match else "",
        "phone": phone,
        "location": sections.get("contact", "").splitlines()[0][:150] if sections.get("contact") else "",
        "professional_summary": _extract_summary(clean, sections),
        "skills": skills,
        "education": _extract_education(clean, sections),
        "work_experience": _extract_experience(clean, sections),
        "projects": _extract_projects(clean, sections),
        "certifications": _extract_certifications(clean, sections),
        "languages": _extract_languages(clean, sections),
        "sections": sections,
        "word_count": len(re.findall(r"\b\w+\b", clean)),
        "raw_preview": clean[:4000],
    }
