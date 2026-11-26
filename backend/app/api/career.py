from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.models.entities import (
    CareerRecommendation, CareerRoadmap, LearningResource, Resume, RoadmapMilestone, SkillGapAnalysis,
)
from app.schemas.schemas import CareerRequest, MessageOut, RoadmapRequest
from app.services.ai import SYSTEM_CAREER, ai_service
from app.services.career_service import recommendations, resources_for, roadmap, skill_gap

router = APIRouter(prefix="/career", tags=["Career"])


def _resume_text(db, user_id: int, resume_id: int | None) -> str:
    if resume_id:
        r = db.get(Resume, resume_id)
        if not r or r.user_id != user_id:
            raise AppError(404, "Resume not found", "not_found")
        return r.raw_text or ""
    r = (db.query(Resume).filter(Resume.user_id == user_id, Resume.is_primary.is_(True)).first()
         or db.query(Resume).filter(Resume.user_id == user_id).order_by(Resume.created_at.desc()).first())
    if not r:
        raise AppError(400, "Upload a resume first so recommendations reflect your real profile", "no_resume")
    return r.raw_text or ""


def _gap_out(gap: SkillGapAnalysis) -> dict:
    return {
        "id": gap.id, "target_role": gap.target_role, "current_skills": gap.current_skills,
        "missing_skills": gap.missing_skills, "priority_skills": gap.priority_skills,
        "analysis": gap.analysis, "created_at": gap.created_at.isoformat(),
    }


def _rec_out(rec: CareerRecommendation) -> dict:
    return {
        "id": rec.id, "role_title": rec.role_title, "match_score": rec.match_score, "reason": rec.reason,
        "required_skills": rec.required_skills, "missing_skills": rec.missing_skills,
        "certifications": rec.certifications, "projects": rec.projects, "resources": rec.resources,
        "estimated_duration": rec.estimated_duration,
        "created_at": rec.created_at.isoformat(),
    }


def _roadmap_out(rm: CareerRoadmap) -> dict:
    return {
        "id": rm.id, "career_goal": rm.career_goal, "current_level": rm.current_level,
        "target_level": rm.target_level, "duration_weeks": rm.duration_weeks,
        "required_skills": rm.required_skills, "courses": rm.courses,
        "certifications": rm.certifications, "status": rm.status,
        "recommendation_id": rm.recommendation_id,
        "milestones": [{
            "id": m.id, "week_number": m.week_number, "title": m.title,
            "description": m.description, "skills": m.skills, "resources": m.resources,
            "completed": m.completed,
        } for m in sorted(rm.milestones, key=lambda x: x.week_number)],
        "created_at": rm.created_at.isoformat(),
    }


@router.post("/recommendations", status_code=201)
async def create_recommendations(payload: CareerRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    text = _resume_text(db, user.id, payload.resume_id)
    gap_data = skill_gap(payload.target_role, text)
    gap = SkillGapAnalysis(
        user_id=user.id, resume_id=payload.resume_id, target_role=payload.target_role,
        current_skills=gap_data["current_skills"], missing_skills=gap_data["missing_skills"],
        priority_skills=gap_data["priority_skills"], analysis=gap_data["analysis"],
    )
    db.add(gap)
    db.flush()
    recs = recommendations(gap_data)
    llm = await ai_service.generate_json(
        SYSTEM_CAREER,
        f"User skills: {', '.join(gap_data['current_skills'][:25])}\nTarget role: {payload.target_role}\n"
        "Return JSON: {\"reason\": \"one sentence\", \"advice\": \"one sentence\"}.",
    )
    created = []
    for rec in recs:
        reason = rec["reason"]
        if isinstance(llm, dict) and rec["role_title"] == payload.target_role and llm.get("reason"):
            reason = f"{rec['reason']} {llm['reason']}"[:1000]
        row = CareerRecommendation(
            user_id=user.id, skill_gap_id=gap.id, role_title=rec["role_title"],
            match_score=rec["match_score"], reason=reason, required_skills=rec["required_skills"],
            missing_skills=rec["missing_skills"], certifications=rec["certifications"],
            resources=rec["resources"], projects=rec["projects"], estimated_duration=rec["estimated_duration"],
        )
        db.add(row)
        db.flush()
        for resource in rec["resources"][:8]:
            db.add(LearningResource(
                recommendation_id=row.id, title=resource["title"][:250], provider=resource.get("provider"),
                resource_type=resource.get("resource_type", "course"), url=resource.get("url"),
                duration_hours=resource.get("duration_hours"), cost=resource.get("cost"),
            ))
        created.append(row)
    log_activity(db, user.id, "career_recommendations", "skill_gap", gap.id,
                 {"target_role": payload.target_role}, request)
    db.commit()
    return {"gap": _gap_out(gap), "recommendations": [_rec_out(r) for r in created]}


@router.get("/recommendations")
def list_recommendations(user: CurrentUser, db: DbDep) -> dict:
    recs = (db.query(CareerRecommendation).filter(CareerRecommendation.user_id == user.id)
            .order_by(CareerRecommendation.created_at.desc()).all())
    gaps = (db.query(SkillGapAnalysis).filter(SkillGapAnalysis.user_id == user.id)
            .order_by(SkillGapAnalysis.created_at.desc()).all())
    return {
        "recommendations": [_rec_out(r) for r in recs],
        "gaps": [_gap_out(g) for g in gaps],
        "gap": _gap_out(gaps[0]) if gaps else None,
    }


@router.post("/skill-gap", status_code=201)
def create_gap(payload: CareerRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    text = _resume_text(db, user.id, payload.resume_id)
    gap_data = skill_gap(payload.target_role, text)
    gap = SkillGapAnalysis(
        user_id=user.id, resume_id=payload.resume_id, target_role=payload.target_role,
        current_skills=gap_data["current_skills"], missing_skills=gap_data["missing_skills"],
        priority_skills=gap_data["priority_skills"], analysis=gap_data["analysis"],
    )
    db.add(gap)
    log_activity(db, user.id, "skill_gap_analysis", "skill_gap", None,
                 {"target_role": payload.target_role}, request)
    db.commit()
    db.refresh(gap)
    return _gap_out(gap)


@router.post("/roadmap", status_code=201)
def create_roadmap(payload: RoadmapRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    text = _resume_text(db, user.id, None)
    gap_data = skill_gap(payload.target_role, text)
    data = roadmap(payload.target_role, payload.current_level, payload.duration_weeks, gap_data)
    rm = CareerRoadmap(
        user_id=user.id, recommendation_id=payload.recommendation_id, career_goal=data["career_goal"],
        current_level=data["current_level"], target_level=data["target_level"],
        duration_weeks=data["duration_weeks"], required_skills=data["required_skills"],
        courses=data["courses"], certifications=data["certifications"],
    )
    db.add(rm)
    db.flush()
    for m in data["milestones"]:
        db.add(RoadmapMilestone(
            roadmap_id=rm.id, week_number=m["week_number"], title=m["title"],
            description=m["description"], skills=m["skills"], resources=m["resources"],
            completed=False,
        ))
    log_activity(db, user.id, "roadmap_created", "roadmap", rm.id,
                 {"target_role": payload.target_role}, request)
    db.commit()
    db.refresh(rm)
    return _roadmap_out(rm)


@router.get("/roadmap")
def list_roadmaps(user: CurrentUser, db: DbDep) -> list[dict]:
    rows = (db.query(CareerRoadmap).filter(CareerRoadmap.user_id == user.id)
            .order_by(CareerRoadmap.created_at.desc()).all())
    return [_roadmap_out(r) for r in rows]


@router.patch("/roadmap/{roadmap_id}/milestones/{milestone_id}", response_model=MessageOut)
def toggle_milestone(roadmap_id: int, milestone_id: int, payload: dict, user: CurrentUser, db: DbDep) -> MessageOut:
    rm = db.get(CareerRoadmap, roadmap_id)
    m = db.get(RoadmapMilestone, milestone_id)
    if not rm or rm.user_id != user.id or not m or m.roadmap_id != roadmap_id:
        raise AppError(404, "Milestone not found", "not_found")
    m.completed = bool(payload.get("completed"))
    db.commit()
    return MessageOut(message="Milestone updated")


@router.get("/roadmap/{roadmap_id}")
def get_roadmap(roadmap_id: int, user: CurrentUser, db: DbDep) -> dict:
    rm = db.get(CareerRoadmap, roadmap_id)
    if not rm or rm.user_id != user.id:
        raise AppError(404, "Roadmap not found", "not_found")
    return _roadmap_out(rm)
