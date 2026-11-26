from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, DbDep, log_activity
from app.core.errors import AppError
from app.models.entities import InterviewAnswer, InterviewQuestion, InterviewSession, Resume
from app.schemas.schemas import AnswerSubmit, InterviewGenerateRequest
from app.services.ai import SYSTEM_INTERVIEW, ai_service
from app.services.interview_service import evaluate_answer, generate_questions

router = APIRouter(prefix="/interview", tags=["Interview Preparation"])


def _session_out(s) -> dict:
    answered = len(s.answers)
    # Derive the displayed score from the actual answers, not a possibly stale
    # cached session value (e.g. seeded or legacy records).
    scores = [a.score for a in s.answers if a.score is not None]
    score = round(sum(scores) / len(scores), 1) if scores else 0
    return {
        "id": s.id, "role_title": s.role_title, "question_types": s.question_types,
        "status": s.status, "score": score, "question_count": len(s.questions),
        "answered_count": answered,
        "progress_pct": round(answered / len(s.questions) * 100, 1) if s.questions else 0,
        "created_at": s.created_at.isoformat(),
    }


@router.post("/generate", status_code=201)
async def generate(payload: InterviewGenerateRequest, user: CurrentUser, db: DbDep, request: Request) -> dict:
    parsed = None
    if payload.resume_id:
        resume = db.get(Resume, payload.resume_id)
        if not resume or resume.user_id != user.id:
            raise AppError(404, "Resume not found", "not_found")
        parsed = resume.parsed_data
    else:
        resume = (db.query(Resume).filter(Resume.user_id == user.id, Resume.is_primary.is_(True)).first()
                  or db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).first())
        parsed = resume.parsed_data if resume else None
    questions = generate_questions(payload.role_title, payload.question_types, payload.count_per_type,
                                   payload.job_description, parsed)
    llm = await ai_service.generate_json(
        SYSTEM_INTERVIEW,
        f"Role: {payload.role_title}\nSkills: {', '.join([s['name'] for s in (parsed or {}).get('skills', [])[:15]])}\n"
        "Return JSON: {\"questions\": [{\"question\": \"...\", \"guidance\": \"...\", \"question_type\": \"technical\"}]} "
        "with 3 questions maximum.",
    )
    if isinstance(llm, dict) and isinstance(llm.get("questions"), list):
        for item in llm["questions"][:3]:
            if isinstance(item, dict) and item.get("question"):
                questions.append({
                    "question_type": str(item.get("question_type", "technical"))[:40],
                    "question": str(item["question"])[:2000],
                    "guidance": str(item.get("guidance", ""))[:1500],
                    "sample_answer": "Discuss only experience listed on your resume.",
                    "difficulty": "intermediate", "order_index": len(questions),
                })
    session = InterviewSession(
        user_id=user.id, resume_id=payload.resume_id, role_title=payload.role_title[:150],
        question_types=payload.question_types, status="preparing",
    )
    db.add(session)
    db.flush()
    for q in questions:
        db.add(InterviewQuestion(session_id=session.id, **q))
    log_activity(db, user.id, "interview_generated", "interview_session", session.id,
                 {"role": payload.role_title}, request)
    db.commit()
    db.refresh(session)
    return {"session": _session_out(session), "questions": [{
        "id": q.id, "question_type": q.question_type, "question": q.question,
        "guidance": q.guidance, "sample_answer": q.sample_answer,
        "difficulty": q.difficulty, "order_index": q.order_index,
    } for q in session.questions]}


@router.get("/sessions")
def list_sessions(user: CurrentUser, db: DbDep) -> list[dict]:
    rows = (db.query(InterviewSession).filter(InterviewSession.user_id == user.id)
            .order_by(InterviewSession.created_at.desc()).all())
    return [_session_out(s) for s in rows]


@router.get("/progress")
def progress(user: CurrentUser, db: DbDep) -> dict:
    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).all()
    session_ids = [s.id for s in sessions]
    total_q = sum(len(s.questions) for s in sessions)
    answered = sum(sum(1 for q in s.questions if q.answers) for s in sessions)
    scores = [a.score for a in db.query(InterviewAnswer)
              .filter(InterviewAnswer.user_id == user.id)
              .filter(InterviewAnswer.session_id.in_(session_ids))
              .all() if a.score is not None] if session_ids else []
    return {
        "sessions": len(sessions), "total_questions": total_q, "answered": answered,
        "progress_pct": round(answered / total_q * 100, 1) if total_q else 0,
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
    }


@router.get("/{session_id}")
def get_session(session_id: int, user: CurrentUser, db: DbDep) -> dict:
    s = db.get(InterviewSession, session_id)
    if not s or s.user_id != user.id:
        raise AppError(404, "Interview session not found", "not_found")
    return {
        "session": _session_out(s),
        "questions": [{
            "id": q.id, "question_type": q.question_type, "question": q.question,
            "guidance": q.guidance, "sample_answer": q.sample_answer,
            "difficulty": q.difficulty, "order_index": q.order_index,
            "answer": next(({"answer": a.answer, "score": a.score, "feedback": a.feedback}
                            for a in q.answers), None),
        } for q in sorted(s.questions, key=lambda x: x.order_index)],
    }


@router.post("/answer", status_code=201)
def submit_answer(payload: AnswerSubmit, user: CurrentUser, db: DbDep, request: Request) -> dict:
    question = db.get(InterviewQuestion, payload.question_id)
    if not question:
        raise AppError(404, "Question not found", "not_found")
    session = db.get(InterviewSession, question.session_id)
    if not session or session.user_id != user.id:
        raise AppError(404, "Question not found", "not_found")
    existing = db.query(InterviewAnswer).filter(InterviewAnswer.question_id == question.id).first()
    evaluation = evaluate_answer(question.question, payload.answer, question.guidance or "")
    if existing:
        existing.answer = payload.answer
        existing.score = evaluation["score"]
        existing.feedback = evaluation["feedback"]
    else:
        db.add(InterviewAnswer(
            question_id=question.id, session_id=session.id, user_id=user.id,
            answer=payload.answer, score=evaluation["score"], feedback=evaluation["feedback"],
        ))
    # autoflush is disabled globally; flush the new answer before aggregating it.
    db.flush()
    answers = db.query(InterviewAnswer).filter(InterviewAnswer.session_id == session.id).all()
    scores = [a.score for a in answers]
    session.score = round(sum(scores) / len(scores), 1) if scores else 0
    session.status = "completed" if len(answers) >= len(session.questions) else "in_progress"
    log_activity(db, user.id, "interview_answered", "interview_session", session.id, request=request)
    db.commit()
    return evaluation
