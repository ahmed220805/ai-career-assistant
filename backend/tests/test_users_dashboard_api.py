"""User profile, avatar, dashboard and system configuration API tests."""
from __future__ import annotations

PNG = b"\x89PNG\r\n\x1a\n" + b"fake-png-payload-for-storage-tests"
JD = (
    "Full Stack Developer role requiring Python, FastAPI, React, SQL, MySQL, Docker, AWS and REST APIs. "
    "A bachelor's degree in computer science is preferred."
)


def test_me_and_user_update(client, make_user):
    user = make_user(full_name="Original Name")
    me = client.get("/api/users/me", headers=user["headers"])
    assert me.status_code == 200
    assert me.json()["full_name"] == "Original Name"
    assert "password" not in me.json()

    updated = client.put(
        "/api/users/me",
        json={"full_name": "Updated Name", "email": "Renamed@Example.com"},
        headers=user["headers"],
    )
    assert updated.status_code == 200
    assert updated.json()["email"] == "renamed@example.com"
    assert updated.json()["full_name"] == "Updated Name"

    other = make_user()
    duplicate = client.put(
        "/api/users/me", json={"email": "renamed@example.com"}, headers=other["headers"]
    )
    assert duplicate.status_code == 409


def test_profile_update_validates_urls(client, make_user):
    user = make_user()
    updated = client.put(
        "/api/users/me/profile",
        json={"headline": "Full Stack Developer", "experience_years": 4,
              "linkedin_url": "https://linkedin.com/in/jane"},
        headers=user["headers"],
    )
    assert updated.status_code == 200
    assert updated.json()["experience_years"] == 4
    assert updated.json()["headline"] == "Full Stack Developer"
    bad = client.put(
        "/api/users/me/profile", json={"github_url": "not-a-url"}, headers=user["headers"]
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_url"


def test_avatar_upload_download_and_rejection(client, make_user):
    user = make_user()
    assert client.get("/api/users/me/avatar", headers=user["headers"]).status_code == 404
    uploaded = client.post(
        "/api/users/me/avatar",
        files={"file": ("me.png", PNG, "image/png")},
        headers=user["headers"],
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["avatar_path"]
    downloaded = client.get("/api/users/me/avatar", headers=user["headers"])
    assert downloaded.status_code == 200
    assert downloaded.content == PNG

    bad = client.post(
        "/api/users/me/avatar",
        files={"file": ("me.txt", b"plain text", "text/plain")},
        headers=user["headers"],
    )
    assert bad.status_code == 400


def test_dashboard_reflects_real_user_data(client, make_user, upload_resume):
    user = make_user()
    empty = client.get("/api/dashboard", headers=user["headers"]).json()
    assert empty["total_resumes"] == 0 and empty["latest_score"] is None
    assert empty["personalized_recommendations"]

    resume = upload_resume(user["headers"])
    analysis = client.post(
        "/api/ats/analyze",
        json={"resume_id": resume["id"], "job_description": JD, "job_title": "Full Stack Developer"},
        headers=user["headers"],
    ).json()
    client.post(
        "/api/career/recommendations",
        json={"target_role": "Full Stack Developer"},
        headers=user["headers"],
    )
    generated = client.post(
        "/api/interview/generate",
        json={"role_title": "Full Stack Developer", "count_per_type": 1},
        headers=user["headers"],
    ).json()
    client.post(
        "/api/interview/answer",
        json={"question_id": generated["questions"][0]["id"],
              "answer": "I built REST APIs with Python and FastAPI and improved latency by 30 percent."},
        headers=user["headers"],
    )

    dash = client.get("/api/dashboard", headers=user["headers"]).json()
    assert dash["total_resumes"] == 1
    assert dash["total_analyses"] == 1
    assert dash["latest_score"] == analysis["overall_score"]
    assert dash["average_score"] == analysis["overall_score"]
    assert dash["score_history"][0]["score"] == analysis["overall_score"]
    assert "Python" in dash["identified_skills"]
    assert dash["recommendations"]
    assert dash["interview_progress"]["sessions"] == 1
    assert dash["interview_progress"]["answered"] == 1
    assert any(a["action"] in {"register", "resume_uploaded", "ats_analysis"} for a in dash["recent_activity"])


def test_system_config_has_no_secrets(client, make_user):
    user = make_user()
    resp = client.get("/api/system/config", headers=user["headers"])
    assert resp.status_code == 200
    body = resp.text
    config = resp.json()
    assert config["ai"]["provider"] == "local"
    assert config["uploads"]["max_mb"] > 0
    assert "resume_parsing" in config["features"]
    from app.core.config import settings
    assert settings.secret_key not in body
    if settings.llm_api_key:
        assert settings.llm_api_key not in body


def test_delete_account_removes_all_data(client, make_user, upload_resume):
    user = make_user()
    upload_resume(user["headers"])
    assert client.delete("/api/users/me", headers=user["headers"]).status_code == 200
    assert client.get("/api/users/me", headers=user["headers"]).status_code == 401
    fresh = make_user()
    assert client.get("/api/resumes", headers=fresh["headers"]).json()["total"] == 0
