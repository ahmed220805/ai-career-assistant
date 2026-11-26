"""Career recommendation, skill-gap and roadmap API tests."""
from __future__ import annotations


def test_recommendations_and_skill_gap_use_resume(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    resp = client.post(
        "/api/career/recommendations",
        json={"target_role": "Full Stack Developer", "resume_id": resume["id"]},
        headers=user["headers"],
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert "Python" in data["gap"]["current_skills"]
    assert data["recommendations"]
    assert all(isinstance(r["role_title"], str) and r["role_title"] for r in data["recommendations"])
    assert "Full Stack Developer" in {r["role_title"] for r in data["recommendations"]}

    gap = client.post(
        "/api/career/skill-gap",
        json={"target_role": "Full Stack Developer"},
        headers=user["headers"],
    )
    assert gap.status_code == 201
    assert gap.json()["priority_skills"] == gap.json()["missing_skills"][:5]
    listed = client.get("/api/career/recommendations", headers=user["headers"]).json()
    assert listed["recommendations"] and listed["gaps"]


def test_roadmap_creation_listing_and_milestone_toggle(client, make_user, upload_resume):
    user = make_user()
    upload_resume(user["headers"])
    resp = client.post(
        "/api/career/roadmap",
        json={"target_role": "Full Stack Developer", "current_level": "beginner", "duration_weeks": 6},
        headers=user["headers"],
    )
    assert resp.status_code == 201, resp.text
    roadmap = resp.json()
    assert roadmap["duration_weeks"] == 6
    assert len(roadmap["milestones"]) == 6
    rid = roadmap["id"]
    mid = roadmap["milestones"][0]["id"]
    assert client.get("/api/career/roadmap", headers=user["headers"]).json()[0]["id"] == rid
    assert client.get(f"/api/career/roadmap/{rid}", headers=user["headers"]).json()["id"] == rid

    toggled = client.patch(
        f"/api/career/roadmap/{rid}/milestones/{mid}",
        json={"completed": True},
        headers=user["headers"],
    )
    assert toggled.status_code == 200
    detail = client.get(f"/api/career/roadmap/{rid}", headers=user["headers"]).json()
    assert next(m for m in detail["milestones"] if m["id"] == mid)["completed"] is True


def test_recommendations_require_resume(client, make_user):
    user = make_user()
    resp = client.post(
        "/api/career/recommendations",
        json={"target_role": "Full Stack Developer"},
        headers=user["headers"],
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "no_resume"


def test_cross_user_roadmap_and_foreign_resume_blocked(client, make_user, upload_resume):
    owner = make_user()
    other = make_user()
    resume = upload_resume(owner["headers"])
    roadmap = client.post(
        "/api/career/roadmap",
        json={"target_role": "Full Stack Developer", "duration_weeks": 4},
        headers=owner["headers"],
    ).json()

    foreign_roadmap = client.get(f"/api/career/roadmap/{roadmap['id']}", headers=other["headers"])
    assert foreign_roadmap.status_code == 404
    foreign_toggle = client.patch(
        f"/api/career/roadmap/{roadmap['id']}/milestones/{roadmap['milestones'][0]['id']}",
        json={"completed": True},
        headers=other["headers"],
    )
    assert foreign_toggle.status_code == 404
    foreign_resume = client.post(
        "/api/career/recommendations",
        json={"target_role": "Full Stack Developer", "resume_id": resume["id"]},
        headers=other["headers"],
    )
    assert foreign_resume.status_code == 404
