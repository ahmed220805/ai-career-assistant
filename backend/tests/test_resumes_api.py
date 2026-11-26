"""Resume upload, parsing, download and ownership tests."""
from __future__ import annotations

from app.database.session import SessionLocal
from app.models.entities import Resume

from tests.conftest import DOCX_MIME, docx_bytes


def test_upload_parses_resume_and_sets_first_primary(client, make_user, upload_resume):
    user = make_user()
    data = upload_resume(user["headers"])
    assert data["status"] == "parsed"
    assert data["original_filename"] == "resume.docx"
    assert data["is_primary"] is True
    assert {s["name"] for s in data["skills"]} >= {"Python", "React", "FastAPI"}
    assert data["parsed_data"]["full_name"] == "Jane Doe"
    assert any(s["section_type"] == "experience" for s in data["sections"])

    listing = client.get("/api/resumes", headers=user["headers"])
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert client.get(f"/api/resumes/{data['id']}", headers=user["headers"]).json()["id"] == data["id"]


def test_upload_rejects_invalid_files(client, make_user):
    headers = make_user()["headers"]
    bad = client.post(
        "/api/resumes/upload",
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
        headers=headers,
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "invalid_signature"
    with SessionLocal() as db:
        assert db.query(Resume).count() == 0


def test_download_returns_original_bytes(client, make_user, upload_resume):
    user = make_user()
    content = docx_bytes()
    resume = upload_resume(user["headers"], content=content)
    resp = client.get(f"/api/resumes/{resume['id']}/download", headers=user["headers"])
    assert resp.status_code == 200
    assert resp.content == content


def test_set_primary_and_list_only_own_resumes(client, make_user, upload_resume):
    user = make_user()
    first = upload_resume(user["headers"])
    second = upload_resume(user["headers"], filename="second.docx")
    assert first["is_primary"] is False or second["is_primary"] is False
    resp = client.post(f"/api/resumes/{second['id']}/primary", headers=user["headers"])
    assert resp.status_code == 200
    items = client.get("/api/resumes", headers=user["headers"]).json()["items"]
    assert {i["id"]: i["is_primary"] for i in items} == {first["id"]: False, second["id"]: True}

    other = make_user()
    assert client.get("/api/resumes", headers=other["headers"]).json()["total"] == 0


def test_cross_user_resume_access_returns_404(client, make_user, upload_resume):
    owner = make_user()
    other = make_user()
    resume = upload_resume(owner["headers"])
    for resp in (
        client.get(f"/api/resumes/{resume['id']}", headers=other["headers"]),
        client.get(f"/api/resumes/{resume['id']}/download", headers=other["headers"]),
        client.post(f"/api/resumes/{resume['id']}/primary", headers=other["headers"]),
        client.delete(f"/api/resumes/{resume['id']}", headers=other["headers"]),
    ):
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "not_found"


def test_replace_keeps_resume_id_and_delete_removes_record(client, make_user, upload_resume):
    user = make_user()
    resume = upload_resume(user["headers"])
    new_content = docx_bytes("Replacement Resume\n\nPROFESSIONAL SUMMARY\nAnother Python developer profile with React and SQL experience building APIs and dashboards for real users.")
    replaced = client.post(
        f"/api/resumes/{resume['id']}/replace",
        files={"file": ("replaced.docx", new_content, DOCX_MIME)},
        headers=user["headers"],
    )
    assert replaced.status_code == 200, replaced.text
    assert replaced.json()["id"] == resume["id"]
    assert replaced.json()["original_filename"] == "replaced.docx"
    assert client.delete(f"/api/resumes/{resume['id']}", headers=user["headers"]).status_code == 200
    assert client.get(f"/api/resumes/{resume['id']}", headers=user["headers"]).status_code == 404
