"""ATS analysis API tests: real scores, history and access control."""
from __future__ import annotations

from app.services.ats_service import analyze as score_engine

JD = (
    "We are hiring a Full Stack Developer with Python, FastAPI, React, TypeScript, SQL, MySQL, "
    "Docker, AWS, REST APIs and Git experience. A bachelor's degree in computer science is preferred."
)


def _analyze(client, headers, resume_id, job_description=JD, **extra):
    payload = {
        "resume_id": resume_id,
        "job_description": job_description,
        "job_title": "Full Stack Developer",
        "company": "Acme",
    }
    payload.update(extra)
    return client.post("/api/ats/analyze", json=payload, headers=headers)


def test_analyze_persists_real_computed_scores(client, make_user, upload_resume, sample_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    resp = _analyze(client, user["headers"], resume["id"])
    assert resp.status_code == 201, resp.text
    data = resp.json()
    expected = score_engine(sample_resume, JD, "Full Stack Developer")
    assert data["overall_score"] == expected["overall_score"]
    assert data["keyword_match_pct"] == expected["keyword_match_pct"]
    assert data["scores"] == expected["scores"]
    assert data["matched_keywords"] == expected["matched_keywords"]
    assert "not a guarantee" in data["disclaimer"]
    assert data["resume_filename"] == "resume.docx"
    assert data["keywords"]


def test_history_get_and_delete(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    first = _analyze(client, user["headers"], resume["id"]).json()
    second = _analyze(client, user["headers"], resume["id"],
                      job_description=JD + " Kubernetes and CI/CD pipelines.").json()
    history = client.get("/api/ats/history", headers=user["headers"]).json()
    assert [a["id"] for a in history] == [second["id"], first["id"]]
    assert client.get(f"/api/ats/{first['id']}", headers=user["headers"]).json()["id"] == first["id"]
    assert client.delete(f"/api/ats/{second['id']}", headers=user["headers"]).status_code == 200
    assert client.get(f"/api/ats/{second['id']}", headers=user["headers"]).status_code == 404


def test_cross_user_analysis_access_returns_404(client, make_user, upload_resume):
    owner = make_user()
    other = make_user()
    resume = upload_resume(owner["headers"])
    analysis = _analyze(client, owner["headers"], resume["id"]).json()
    for resp in (
        client.get(f"/api/ats/{analysis['id']}", headers=other["headers"]),
        client.delete(f"/api/ats/{analysis['id']}", headers=other["headers"]),
        _analyze(client, other["headers"], resume["id"]),
    ):
        assert resp.status_code == 404


def test_analyze_validates_inputs(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    short = _analyze(client, user["headers"], resume["id"], job_description="too short")
    assert short.status_code == 422
    assert short.json()["error"]["code"] == "validation_error"
    missing = _analyze(client, user["headers"], 999999)
    assert missing.status_code == 404
