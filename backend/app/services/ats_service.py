"""Real ATS scoring engine - every number is derived from the supplied texts."""
from __future__ import annotations

import re

from app.services import nlp
from app.services.nlp import SKILL_TAXONOMY, dedupe_preserve, extract_keywords, extract_skills, format_analysis, normalize, split_sections, tfidf_cosine

DISCLAIMER = (
    "This score is an estimated compatibility indicator produced by keyword, skill and semantic analysis. "
    "It is not a guarantee of passing any employer's Applicant Tracking System (ATS); each employer uses "
    "different software, weightings and human review."
)


def _skill_present(canonical: str, resume_lower: str) -> bool:
    aliases = [canonical, *SKILL_TAXONOMY.get(canonical, [])]
    for alias in aliases:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(alias.lower()) + r"(?![a-z0-9+#])"
        if re.search(pattern, resume_lower):
            return True
    return False


def _section_scores(sections: dict[str, str], jd_keywords: list[str], resume_lower: str) -> dict:
    result = {}
    names = {
        "summary": "Professional Summary", "experience": "Work Experience", "education": "Education",
        "skills": "Skills", "projects": "Projects", "certifications": "Certifications", "languages": "Languages",
    }
    for key, label in names.items():
        content = sections.get(key, "")
        words = len(re.findall(r"\b\w+\b", content))
        hits = sum(1 for kw in jd_keywords if kw.lower() in content.lower())
        if not content:
            score, note = 0.0, "Section missing. Add this section to your resume."
        else:
            length_score = min(100.0, words / (45 if key in {"summary", "skills"} else 90) * 100)
            keyword_score = min(100.0, hits / max(3, len(jd_keywords) * 0.2) * 100)
            score = round(length_score * 0.6 + keyword_score * 0.4, 1)
            if words < 20:
                note = "Section is too brief; add specific details and outcomes."
            elif hits == 0:
                note = "Add relevant keywords from the job description where truthful."
            elif score >= 75:
                note = "Well developed and relevant to the target role."
            else:
                note = "Good foundation; strengthen with measurable, role-specific detail."
        result[key] = {"label": label, "score": score, "word_count": words, "keyword_hits": hits, "note": note}
    return result


def analyze(resume_text: str, jd_text: str, job_title: str = "Target role", professional_summary: str = "") -> dict:
    resume_lower = normalize(resume_text)
    jd_lower = normalize(jd_text)
    sections = split_sections(resume_text)
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)
    resume_names = {s["name"] for s in resume_skills}
    jd_names = {s["name"] for s in jd_skills}

    # --- keyword match (weighted) -----------------------------------------
    keywords = extract_keywords(jd_text, limit=35)
    matched: list[dict] = []
    missing: list[dict] = []
    total_weight = sum(k["importance"] for k in keywords) or 1
    matched_weight = 0.0
    for kw in keywords:
        name = kw["keyword"]
        present = name.lower() in resume_lower or _skill_present(name, resume_lower)
        entry = {"keyword": name, "importance": kw["importance"], "category": kw.get("category", "Domain term")}
        if present:
            matched.append(entry)
            matched_weight += kw["importance"]
        else:
            missing.append(entry)
    keyword_pct = round(matched_weight / total_weight * 100, 2)

    # --- skills match ------------------------------------------------------
    matched_skill_names = sorted(resume_names & jd_names)
    missing_skill_names = sorted(jd_names - resume_names)
    skills_pct = round(len(matched_skill_names) / len(jd_names) * 100, 2) if jd_names else (
        round(min(100.0, len(resume_names) / 10 * 100), 2)
    )
    technical_gaps = [
        s for s in missing_skill_names
        if next((x["category"] for x in jd_skills if x["name"] == s), "Other") != "Soft Skill"
    ]

    # --- semantic / conceptual similarity ---------------------------------
    semantic = tfidf_cosine(resume_text, jd_text)
    exp_section = " ".join([sections.get("experience", ""), sections.get("projects", "")])
    experience_relevance = round(semantic * 0.55 + nlp.tfidf_cosine(exp_section, jd_text) * 0.45, 2)
    jd_edu_terms = [w for w in re.findall(r"[a-z]+", jd_lower) if w in {
        "bachelor", "master", "degree", "computer", "science", "engineering", "btech", "mtech",
        "bca", "mca", "phd", "diploma", "statistics", "mathematics", "information", "technology", "mba"
    }]
    edu_text = sections.get("education", "").lower()
    if jd_edu_terms:
        edu_hits = sum(1 for t in set(jd_edu_terms) if t in edu_text)
        education_relevance = round(edu_hits / len(set(jd_edu_terms)) * 100, 2)
    else:
        education_relevance = 85.0 if sections.get("education") else 40.0

    # --- formatting --------------------------------------------------------
    formatting, format_issues = format_analysis(resume_text, sections)
    section_scores = _section_scores(sections, [k["keyword"] for k in keywords], resume_lower)
    section_avg = sum(v["score"] for v in section_scores.values()) / max(1, len(section_scores))

    # --- weighted overall score -------------------------------------------
    weights = {
        "keyword_match": 0.32, "skills_match": 0.24, "semantic_similarity": 0.14,
        "experience_relevance": 0.14, "education_relevance": 0.06, "formatting": 0.06,
        "section_quality": 0.04,
    }
    component_scores = {
        "keyword_match": keyword_pct,
        "skills_match": skills_pct,
        "semantic_similarity": semantic,
        "experience_relevance": experience_relevance,
        "education_relevance": education_relevance,
        "formatting": formatting,
        "section_quality": round(section_avg, 2),
    }
    overall = round(sum(component_scores[k] * w for k, w in weights.items()), 1)
    overall = max(0.0, min(100.0, overall))

    # --- actionable suggestions (all derived from findings) ---------------
    suggestions: list[dict] = []
    for kw in missing[:8]:
        suggestions.append({
            "type": "keyword", "priority": "high" if kw["importance"] >= 2.5 else "medium",
            "title": f"Add '{kw['keyword']}' where truthful",
            "detail": f"The job description mentions '{kw['keyword']}' but it was not found in your resume. "
                      f"If you have this experience, include it in your skills or experience section.",
            "section": kw["category"],
        })
    for skill in technical_gaps[:6]:
        suggestions.append({
            "type": "skill_gap", "priority": "high", "title": f"Address gap: {skill}",
            "detail": f"'{skill}' is required by the job description but missing from your resume. "
                      f"Consider a targeted course or project, then add it only once you have real experience.",
            "section": "Skills",
        })
    for issue in format_issues:
        suggestions.append({"type": "formatting", "priority": "medium", "title": "Improve formatting",
                            "detail": issue, "section": "Formatting"})
    for key, data in section_scores.items():
        if data["score"] < 45:
            suggestions.append({
                "type": "section", "priority": "high", "title": f"Strengthen your {data['label']} section",
                "detail": data["note"], "section": data["label"],
            })
    if skills_pct >= 70 and not suggestions:
        suggestions.append({
            "type": "strength", "priority": "low", "title": "Strong alignment",
            "detail": "Your skills closely match this role. Add quantified outcomes to your bullets to stand out.",
            "section": "General",
        })
    # de-duplicate and cap
    seen = set()
    unique = []
    for s in suggestions:
        if s["title"] not in seen:
            seen.add(s["title"])
            unique.append(s)
    suggestions = unique[:18]

    keyword_records = [{"keyword": k["keyword"], "source": "job_description", "matched": k in matched,
                        "importance": k["importance"]} for k in keywords]

    if overall >= 80:
        summary = f"Strong alignment with {job_title}. Your profile covers most of the role's key requirements."
    elif overall >= 60:
        summary = f"Good potential fit for {job_title}, with a few important gaps to close before applying."
    elif overall >= 40:
        summary = f"Moderate alignment with {job_title}. Focus on the highlighted missing keywords and skill gaps."
    else:
        summary = f"Low estimated alignment with {job_title}. Consider building the core skills listed in the gaps."

    return {
        "overall_score": overall,
        "keyword_match_pct": keyword_pct,
        "skills_match_pct": skills_pct,
        "semantic_similarity_pct": semantic,
        "experience_relevance": experience_relevance,
        "education_relevance": education_relevance,
        "formatting_score": formatting,
        "scores": component_scores,
        "matched_keywords": [k["keyword"] for k in matched[:20]],
        "missing_keywords": [k["keyword"] for k in missing[:20]],
        "technical_gaps": technical_gaps[:12],
        "section_analysis": section_scores,
        "suggestions": suggestions,
        "keyword_records": keyword_records,
        "summary": summary,
        "disclaimer": DISCLAIMER,
    }
