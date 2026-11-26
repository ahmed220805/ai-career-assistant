from __future__ import annotations

import re
from datetime import datetime, timedelta

from fastapi import APIRouter
from sqlalchemy import func

from app.api.deps import CurrentUser, DbDep
from app.core.config import settings
from app.models.entities import (
    ATSAnalysis, CareerRecommendation, InterviewSession, Resume, ResumeEnhancement, UserActivityLog,
)
from app.schemas.schemas import DashboardOut
from app.services.ai import ai_service

router = APIRouter(tags=["Dashboard & System"])


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(user: CurrentUser, db: DbDep) -> DashboardOut:
    total_resumes = db.query(func.count(Resume.id)).filter(Resume.user_id == user.id).scalar() or 0
    analyses = (db.query(ATSAnalysis).filter(ATSAnalysis.user_id == user.id)
                .order_by(ATSAnalysis.created_at.asc()).all())
    scores = [a.overall_score for a in analyses]
    history = [{"id": a.id, "score": a.overall_score, "job_title": a.job_title,
                "date": a.created_at.isoformat()} for a in analyses[-20:]]
    skills: set[str] = set()
    skill_counts: dict[str, int] = {}
    for r in db.query(Resume).filter(Resume.user_id == user.id).all():
        parsed = r.parsed_data or {}
        text = (r.raw_text or "").lower()
        for s in parsed.get("skills", []):
            if isinstance(s, dict) and s.get("name"):
                name = s["name"]
                skills.add(name)
                # Real frequency across the user's resumes (occurrences in the text).
                hits = len(re.findall(r"(?<![a-z0-9+#.])" + re.escape(name.lower()) + r"(?![a-z0-9+#])", text))
                skill_counts[name] = skill_counts.get(name, 0) + max(1, hits)
    # Only real technical skill gaps are surfaced (not JD boilerplate keywords).
    missing: set[str] = set()
    for a in analyses[-3:]:
        for k in (a.technical_gaps or [])[:10]:
            if isinstance(k, str) and k.strip():
                missing.add(k.strip())
    recs = (db.query(CareerRecommendation).filter(CareerRecommendation.user_id == user.id)
            .order_by(CareerRecommendation.match_score.desc()).limit(5).all())
    activities = (db.query(UserActivityLog).filter(UserActivityLog.user_id == user.id)
                  .order_by(UserActivityLog.created_at.desc()).limit(10).all())
    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).all()
    total_q = sum(len(s.questions) for s in sessions)
    answered = sum(sum(1 for q in s.questions if q.answers) for s in sessions)
    personal = []
    if total_resumes == 0:
        personal.append("Upload your first resume to unlock personalized analysis.")
    if not analyses:
        personal.append("Run an ATS analysis against a job description to see your compatibility score.")
    if len(analyses) == 1:
        personal.append("Analyze more roles to track your score history and trends.")
    if skills and not recs:
        personal.append("Generate career recommendations based on your identified skills.")
    if recs:
        personal.append(f"Explore the {recs[0].role_title} path - {recs[0].match_score:.0f}% skill match.")
    if not personal:
        personal.append("Your profile is active. Keep refining your resume and practising interviews.")
    return DashboardOut(
        total_resumes=total_resumes, total_analyses=len(analyses),
        latest_score=scores[-1] if scores else None,
        average_score=round(sum(scores) / len(scores), 1) if scores else None,
        score_history=history, identified_skills=sorted(skills)[:30],
        skill_frequency=[{"name": name, "count": count} for name, count in
                         sorted(skill_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8]],
        missing_skills=sorted(missing)[:20],
        recommendations=[{"id": r.id, "role_title": r.role_title, "match_score": r.match_score,
                          "reason": r.reason} for r in recs],
        recent_activity=[{"id": a.id, "action": a.action, "entity_type": a.entity_type,
                          "details": a.details, "created_at": a.created_at.isoformat()} for a in activities],
        interview_progress={"sessions": len(sessions), "questions": total_q, "answered": answered,
                            "progress_pct": round(answered / total_q * 100, 1) if total_q else 0},
        personalized_recommendations=personal,
    )


@router.get("/system/config")
def system_config(user: CurrentUser) -> dict:
    """Public, non-sensitive runtime configuration for the frontend."""
    status = ai_service.status()
    return {
        "ai": status,
        "uploads": {"max_mb": settings.max_upload_mb},
        "environment": settings.environment,
        "features": ["resume_parsing", "ats_analysis", "career_recommendations",
                     "resume_enhancement", "interview_preparation"],
    }
