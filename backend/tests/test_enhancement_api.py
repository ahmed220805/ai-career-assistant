"""Resume enhancement API tests, including generated PDF/DOCX downloads."""
from __future__ import annotations

JD = "We need a Full Stack Developer with Python, FastAPI, React, TypeScript, SQL and Docker skills."


def _enhance(client, headers, resume_id):
    return client.post(
        "/api/resume/enhance",
        json={"resume_id": resume_id, "job_title": "Full Stack Developer", "job_description": JD},
        headers=headers,
    )


def test_generate_enhancement_exposes_correct_resume_id(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    resp = _enhance(client, user["headers"], resume["id"])
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["resume_id"] == resume["id"]
    assert isinstance(data["id"], int)
    assert data["status"] == "draft"
    assert {s["id"] for s in data["suggestions"]} >= {"summary", "experience"}
    assert data["weak_sections"] or data["format_tips"]


def test_save_generates_files_and_downloads(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    enhancement = _enhance(client, user["headers"], resume["id"]).json()
    accepted = [s["id"] for s in enhancement["suggestions"] if s["id"] in {"summary", "experience"}]
    saved = client.post(
        "/api/resume/enhance/save",
        json={
            "enhancement_id": enhancement["id"],
            "accepted_ids": accepted,
            "edited_content": {"summary": "Python and React developer with 4 years of experience."},
            "generate_files": True,
        },
        headers=user["headers"],
    )
    assert saved.status_code == 200, saved.text
    data = saved.json()
    assert data["status"] == "saved" and data["accepted"] == accepted
    assert data["download_pdf"].endswith("/download/pdf")

    detail = client.get(f"/api/resume/enhancements/{enhancement['id']}", headers=user["headers"]).json()
    assert detail["enhanced_content"]["summary"] == "Python and React developer with 4 years of experience."
    assert all(s["accepted"] for s in detail["suggestions"] if s["id"] in accepted)

    pdf = client.get(data["download_pdf"], headers=user["headers"])
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
    docx = client.get(data["download_docx"], headers=user["headers"])
    assert docx.status_code == 200 and docx.content.startswith(b"PK\x03\x04")

    history = client.get("/api/resume/enhancements", headers=user["headers"]).json()
    assert history[0]["downloaded"] is True


def test_cross_user_and_invalid_format_blocked(client, make_user, upload_resume):
    owner = make_user()
    other = make_user()
    resume = upload_resume(owner["headers"])
    enhancement = _enhance(client, owner["headers"], resume["id"]).json()
    saved = client.post(
        "/api/resume/enhance/save",
        json={"enhancement_id": enhancement["id"], "generate_files": True},
        headers=owner["headers"],
    )
    assert saved.status_code == 200

    eid = enhancement["id"]
    assert client.get(f"/api/resume/enhancements/{eid}", headers=other["headers"]).status_code == 404
    assert client.post(
        "/api/resume/enhance/save",
        json={"enhancement_id": eid, "generate_files": False},
        headers=other["headers"],
    ).status_code == 404
    assert client.get(
        f"/api/resume/enhancements/{eid}/download/pdf", headers=other["headers"]
    ).status_code == 404
    assert client.get(
        f"/api/resume/enhancements/{eid}/download/txt", headers=owner["headers"]
    ).status_code == 400
    # Owner can still download the generated file.
    assert client.get(
        f"/api/resume/enhancements/{eid}/download/pdf", headers=owner["headers"]
    ).status_code == 200
