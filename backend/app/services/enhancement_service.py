"""Resume enhancement. Never invents facts; only rewrites supplied content."""
from __future__ import annotations

import re

from app.services.nlp import extract_skills, split_sections

WEAK_VERBS = {
    "was responsible for": "Managed", "responsible for": "Led", "worked on": "Developed",
    "helped with": "Contributed to", "helped": "Supported", "did": "Executed", "made": "Created",
    "fixed": "Resolved", "looked after": "Maintained", "handled": "Owned", "participated in": "Contributed to",
    "involved in": "Contributed to", "tasked with": "Delivered", "tried to": "Worked to",
}
STRONG_VERBS = ["Architected", "Built", "Delivered", "Optimized", "Automated", "Led", "Designed",
                "Implemented", "Developed", "Integrated", "Migrated", "Launched", "Streamlined"]
PASSIVE = re.compile(r"\b(was|were|been|being)\s+\w+(ed|en)\b", re.I)


def _action_verbs(line: str) -> str:
    out = line
    for weak, strong in WEAK_VERBS.items():
        out = re.sub(rf"\b{re.escape(weak)}\b", strong, out, flags=re.I)
    # Capitalize the first alphabetic character without changing the rest.
    m = re.search(r"[A-Za-z]", out)
    if m:
        out = out[:m.start()] + out[m.start()].upper() + out[m.start() + 1:]
    return out


def _capitalize(chunk: str) -> str:
    chunk = chunk.strip()
    return chunk[:1].upper() + chunk[1:] if chunk else chunk


def _bullet(line: str, keyword_hint: str = "") -> str:
    text = re.sub(r"^[\s\-•*▪]+", "", line).strip()
    if not text:
        return line
    text = _action_verbs(text)
    if not text.endswith((".", "!", "?")):
        text += "."
    return f"• {text}"


def _summary_rewrite(summary: str, skills: list[str], job_title: str, jd_skills: list[str]) -> str:
    base = re.sub(r"\s+", " ", summary or "").strip()
    if not base:
        return ""
    base = _capitalize(base)
    skill_phrase = ", ".join(skills[:6]) or "core technical skills"
    target = f"Seeking {job_title} roles" if job_title else "Seeking new challenges"
    enhanced = f"{base} Skilled in {skill_phrase}. {target} where these skills can deliver measurable results."
    return re.sub(r"\s+([.,])", r"\1", enhanced).strip()


def enhance(resume_text: str, parsed: dict, job_description: str | None, job_title: str | None) -> dict:
    sections = split_sections(resume_text)
    skills = parsed.get("skills", []) if isinstance(parsed, dict) else []
    skill_names = [s["name"] for s in skills if isinstance(s, dict)]
    jd_skills = [s["name"] for s in extract_skills(job_description or "")]
    target = job_title or parsed.get("desired_role", "") or "target role"

    original: dict[str, str] = {}
    improved: dict[str, str] = {}
    suggestions: list[dict] = []

    summary = sections.get("summary") or parsed.get("professional_summary", "")
    if summary:
        original["summary"] = summary
        improved["summary"] = _summary_rewrite(summary, skill_names, target, jd_skills)
        suggestions.append({
            "id": "summary", "section": "Professional Summary", "type": "rewrite",
            "title": "Rewrite professional summary", "reason": "Make the summary specific, skill-focused and role-aligned.",
            "original": summary, "improved": improved["summary"], "accepted": False,
        })
    else:
        suggestions.append({
            "id": "summary_missing", "section": "Professional Summary", "type": "needs_input",
            "title": "Add a professional summary", "reason": "No summary was found in your resume.",
            "original": "", "improved": "", "accepted": False,
            "prompt": "Please describe your current role, years of experience and main strengths in 2-3 sentences.",
        })

    experience_lines = [l for l in sections.get("experience", "").splitlines() if len(l.strip()) > 20][:12]
    if experience_lines:
        original["experience"] = "\n".join(experience_lines)
        improved_lines = [_bullet(l) for l in experience_lines]
        improved["experience"] = "\n".join(improved_lines)
        weak_count = sum(1 for l in experience_lines if any(w in l.lower() for w in WEAK_VERBS) or PASSIVE.search(l))
        suggestions.append({
            "id": "experience", "section": "Work Experience", "type": "rewrite",
            "title": "Strengthen experience bullets",
            "reason": f"Converted {len(experience_lines)} descriptions into action-oriented bullets"
                      + (f"; replaced {weak_count} weak/passive phrase(s)" if weak_count else "") + ".",
            "original": original["experience"], "improved": improved["experience"], "accepted": False,
        })
    else:
        suggestions.append({
            "id": "experience_missing", "section": "Work Experience", "type": "needs_input",
            "title": "Add work experience details", "reason": "No experience section was detected.",
            "original": "", "improved": "", "accepted": False,
            "prompt": "Please provide your job title, company, dates and 3 key responsibilities or achievements.",
        })

    if jd_skills:
        missing = [s for s in jd_skills if s.lower() not in " ".join(skill_names).lower()][:6]
        if missing:
            suggestions.append({
                "id": "keywords", "section": "Skills", "type": "keyword",
                "title": "Job-description keyword opportunities",
                "reason": "These terms appear in the job description but not in your resume. Add them only if truthful.",
                "original": ", ".join(skill_names[:8]),
                "improved": ", ".join(dedupe(skill_names + missing)),
                "accepted": False, "keywords": missing,
            })

    quantified = len(re.findall(r"\b\d+%|\$\d+", resume_text))
    if quantified < 2:
        suggestions.append({
            "id": "metrics", "section": "Work Experience", "type": "needs_input",
            "title": "Add measurable achievements",
            "reason": "Only a few quantified results were found. Numbers make impact concrete.",
            "original": "", "improved": "", "accepted": False,
            "prompt": "For 2-3 bullets, add real numbers you know: e.g. users served, latency reduced, revenue, team size.",
        })

    for key in ("education", "projects", "certifications", "skills"):
        if not sections.get(key):
            suggestions.append({
                "id": f"{key}_missing", "section": key.title(), "type": "needs_input",
                "title": f"Add your {key.title()} section", "reason": f"No {key} details were detected in the resume.",
                "original": "", "improved": "", "accepted": False,
                "prompt": f"Please provide your {key} details so they can be formatted professionally.",
            })

    return {
        "original_content": original,
        "enhanced_content": improved,
        "suggestions": suggestions,
        "weak_sections": [s["section"] for s in suggestions if s["type"] == "needs_input"],
        "format_tips": [
            "Use a single-column layout with standard headings so parsers can read your resume.",
            "Keep dates in MM/YYYY format and include them for each role.",
            "Avoid tables, text boxes, icons and headers/footers for critical information.",
            "Use a standard font such as Arial, Calibri or Helvetica at 10-12 pt.",
        ],
    }


def dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for i in items:
        if i.lower() not in seen:
            seen.add(i.lower())
            out.append(i)
    return out
