"""Generate downloadable PDF and DOCX versions of enhanced resumes."""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def _content_lines(parsed: dict, enhanced: dict) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    name = parsed.get("full_name") or "Candidate"
    sections.append(("NAME", [name]))
    contact = [x for x in [parsed.get("email"), parsed.get("phone"), parsed.get("location")] if x]
    if contact:
        sections.append(("CONTACT", [" | ".join(contact)]))
    summary = enhanced.get("summary") or parsed.get("professional_summary", "")
    if summary:
        sections.append(("PROFESSIONAL SUMMARY", [summary]))
    skills = parsed.get("skills", [])
    if skills:
        names = [s["name"] if isinstance(s, dict) else str(s) for s in skills]
        sections.append(("SKILLS", [", ".join(names)]))
    exp = enhanced.get("experience") or "\n".join(parsed.get("work_experience", []))
    if exp:
        sections.append(("WORK EXPERIENCE", exp.splitlines()))
    for title, key in [("EDUCATION", "education"), ("PROJECTS", "projects"),
                       ("CERTIFICATIONS", "certifications"), ("LANGUAGES", "languages")]:
        values = parsed.get(key, [])
        if values:
            sections.append((title, [str(v) for v in values]))
    return sections


def build_pdf(parsed: dict, enhanced: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    story = []
    for heading, lines in _content_lines(parsed, enhanced):
        if heading == "NAME":
            story.append(Paragraph(f"<b>{_esc(lines[0])}</b>", styles["Title"]))
            continue
        story.append(Paragraph(heading, styles["Heading3"]))
        for line in lines:
            story.append(Paragraph(_esc(line), styles["BodyText"]))
        story.append(Spacer(1, 5))
    doc.build(story)
    return buf.getvalue()


def build_docx(parsed: dict, enhanced: dict) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    for heading, lines in _content_lines(parsed, enhanced):
        if heading == "NAME":
            doc.add_heading(lines[0], level=0)
            continue
        doc.add_heading(heading.title(), level=2)
        for line in lines:
            doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _esc(text: str) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
