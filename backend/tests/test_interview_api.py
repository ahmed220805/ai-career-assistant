"""Interview session, question, answer and progress API tests."""
from __future__ import annotations

from tests.conftest import docx_bytes

ANSWER = (
    "I built REST APIs with Python and FastAPI for 10000 daily users. I designed the schema, added "
    "indexes and wrote tests. The outcome was a 35 percent reduction in response time, and I learned "
    "how important it is to measure performance before optimizing."
)


def _generate(client, headers, **extra):
    payload = {
        "role_title": "Full Stack Developer",
        "question_types": ["technical", "hr", "behavioral"],
        "count_per_type": 2,
    }
    payload.update(extra)
    return client.post("/api/interview/generate", json=payload, headers=headers)


def test_generate_session_and_progress_route(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    resp = _generate(client, user["headers"], resume_id=resume["id"])
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["session"]["question_count"] == 6
    assert data["session"]["answered_count"] == 0
    assert data["session"]["progress_pct"] == 0
    assert len(data["questions"]) == 6
    assert {q["question_type"] for q in data["questions"]} == {"technical", "hr", "behavioral"}

    # Regression: /progress must not be captured by /{session_id}.
    progress = client.get("/api/interview/progress", headers=user["headers"])
    assert progress.status_code == 200
    assert progress.json() == {
        "sessions": 1, "total_questions": 6, "answered": 0,
        "progress_pct": 0, "average_score": None,
    }
    assert client.get("/api/interview/sessions", headers=user["headers"]).json()[0]["id"] == data["session"]["id"]


def test_submit_answer_updates_session_and_progress(client, make_user):
    user = make_user()
    generated = _generate(client, user["headers"]).json()
    qid = generated["questions"][0]["id"]
    sid = generated["session"]["id"]
    answer = client.post(
        "/api/interview/answer",
        json={"question_id": qid, "answer": ANSWER},
        headers=user["headers"],
    )
    assert answer.status_code == 201, answer.text
    evaluation = answer.json()
    assert 0 <= evaluation["score"] <= 100
    assert evaluation["feedback"]["word_count"] > 20

    session = client.get(f"/api/interview/{sid}", headers=user["headers"]).json()
    assert session["session"]["answered_count"] == 1
    assert session["session"]["status"] == "in_progress"
    assert session["session"]["score"] == evaluation["score"]
    answered = next(q for q in session["questions"] if q["id"] == qid)
    assert answered["answer"]["answer"] == ANSWER

    progress = client.get("/api/interview/progress", headers=user["headers"]).json()
    assert progress["answered"] == 1
    assert progress["progress_pct"] > 0
    assert progress["average_score"] is not None


def test_cross_user_interview_access_blocked(client, make_user):
    owner = make_user()
    other = make_user()
    generated = _generate(client, owner["headers"]).json()
    qid = generated["questions"][0]["id"]
    sid = generated["session"]["id"]

    assert client.get(f"/api/interview/{sid}", headers=other["headers"]).status_code == 404
    assert client.post(
        "/api/interview/answer",
        json={"question_id": qid, "answer": ANSWER},
        headers=other["headers"],
    ).status_code == 404
    resume = client.post(
        "/api/resumes/upload",
        files={"file": ("cv.docx", docx_bytes(),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=owner["headers"],
    )
    assert resume.status_code == 201
    assert _generate(
        client, other["headers"], resume_id=resume.json()["id"]
    ).status_code == 404
