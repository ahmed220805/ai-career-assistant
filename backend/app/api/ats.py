from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.models.entities import ATSAnalysis, ATSKeyword, JobDescription, Resume
from app.schemas.schemas import ATSAnalyzeRequest, ATSAnalysisOut
from app.services.ats_service import analyze
from app.services.ai import SYSTEM_ANALYST, ai_service

router = APIRouter(prefix="/ats", tags=["ATS Analyzer"])

DISCLAIMER = (
    "This score is an estimated compatibility indicator produced by keyword, skill and semantic analysis. "
    "It is not a guarantee of passing any employer's ATS; each employer uses different software, "
    "weightings and human review."
)


def _owned_resume(db, resume_id: int, user_id: int) -> Resume:
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user_id:
        raise AppError(404, "Resume not found", "not_found")
    return resume


def _out(analysis: ATSAnalysis) -> ATSAnalysisOut:
    # Build from scalar columns only; relationships (keywords/resume) are
    # serialized explicitly below and must not be passed to Pydantic's ORM mode.
    payload = {name: getattr(analysis, name) for name in ATSAnalysisOut.model_fields if hasattr(analysis, name)}
    payload["keywords"] = [
        {"keyword": k.keyword, "source": k.source, "matched": k.matched, "importance": k.importance}
        for k in analysis.keywords
    ]
    payload["resume_filename"] = analysis.resume.original_filename if analysis.resume else None
    return ATSAnalysisOut(**payload)


@router.post("/analyze", response_model=ATSAnalysisOut, status_code=201)
async def analyze_resume(payload: ATSAnalyzeRequest, user: CurrentUser, db: DbDep, request: Request) -> ATSAnalysisOut:
    resume = _owned_resume(db, payload.resume_id, user.id)
    if not resume.raw_text or len(resume.raw_text.strip()) < 40:
        raise AppError(422, "This resume has no readable text to analyze", "no_resume_text")
    jd_id = None
    if payload.save_job_description:
        jd = JobDescription(
            user_id=user.id, title=payload.job_title[:200], company=payload.company,
            description=payload.job_description,
        )
        db.add(jd)
        db.flush()
        jd_id = jd.id

    result = analyze(resume.raw_text, payload.job_description, payload.job_title,
                     (resume.parsed_data or {}).get("professional_summary", ""))

    # Optional LLM commentary; scores always remain deterministic.
    llm_extra = await ai_service.generate_json(
        SYSTEM_ANALYST,
        f"Job title: {payload.job_title}\nJob description:\n{payload.job_description[:6000]}\n\n"
        f"Resume:\n{resume.raw_text[:8000]}\n\n"
        "Return JSON: {\"summary\": \"2 sentences\", \"suggestions\": [{\"title\":..., \"detail\":..., "
        "\"priority\":..., \"type\":..., \"section\":...}]}. Only use facts present in the texts.",
    )
    if isinstance(llm_extra, dict):
        if isinstance(llm_extra.get("summary"), str) and len(llm_extra["summary"]) > 30:
            result["summary"] = llm_extra["summary"][:1200]
        extra_suggestions = llm_extra.get("suggestions")
        if isinstance(extra_suggestions, list):
            for s in extra_suggestions[:4]:
                if isinstance(s, dict) and s.get("title") and s.get("detail"):
                    result["suggestions"].append({
                        "type": str(s.get("type", "ai"))[:30], "priority": str(s.get("priority", "medium"))[:20],
                        "title": str(s["title"])[:200], "detail": str(s["detail"])[:700],
                        "section": str(s.get("section", "General"))[:60],
                    })

    record = ATSAnalysis(
        user_id=user.id, resume_id=resume.id, job_description_id=jd_id,
        job_title=payload.job_title[:200],
        overall_score=result["overall_score"], keyword_match_pct=result["keyword_match_pct"],
        skills_match_pct=result["skills_match_pct"], semantic_similarity_pct=result["semantic_similarity_pct"],
        experience_relevance=result["experience_relevance"], education_relevance=result["education_relevance"],
        formatting_score=result["formatting_score"], scores=result["scores"],
        matched_keywords=result["matched_keywords"], missing_keywords=result["missing_keywords"],
        technical_gaps=result["technical_gaps"], section_analysis=result["section_analysis"],
        suggestions=result["suggestions"], summary=result["summary"], disclaimer=DISCLAIMER,
    )
    db.add(record)
    db.flush()
    for kw in result["keyword_records"]:
        db.add(ATSKeyword(analysis_id=record.id, keyword=kw["keyword"], source=kw["source"],
                          matched=kw["matched"], importance=kw["importance"]))
    log_activity(db, user.id, "ats_analysis", "ats_analysis", record.id,
                 {"score": result["overall_score"], "job_title": payload.job_title}, request)
    db.commit()
    db.refresh(record)
    return _out(record)


@router.get("/history", response_model=list[ATSAnalysisOut])
def history(user: CurrentUser, db: DbDep, limit: int = 50) -> list[ATSAnalysisOut]:
    rows = (db.query(ATSAnalysis).filter(ATSAnalysis.user_id == user.id)
            .order_by(ATSAnalysis.created_at.desc()).limit(min(limit, 200)).all())
    return [_out(r) for r in rows]


@router.get("/{analysis_id}", response_model=ATSAnalysisOut)
def get_analysis(analysis_id: int, user: CurrentUser, db: DbDep) -> ATSAnalysisOut:
    record = db.get(ATSAnalysis, analysis_id)
    if not record or record.user_id != user.id:
        raise AppError(404, "Analysis not found", "not_found")
    return _out(record)


@router.delete("/{analysis_id}")
def delete_analysis(analysis_id: int, user: CurrentUser, db: DbDep) -> dict:
    record = db.get(ATSAnalysis, analysis_id)
    if not record or record.user_id != user.id:
        raise AppError(404, "Analysis not found", "not_found")
    db.delete(record)
    db.commit()
    return {"message": "Analysis deleted"}
