"""Shared test fixtures.

An isolated SQLite database, deterministic local AI and a temporary upload
directory are configured via environment variables BEFORE any application
module is imported. Pydantic-Settings gives environment variables priority over
the repository .env file, so production configuration is never touched.
"""
from __future__ import annotations

import io
import os
import tempfile

_TEST_ROOT = tempfile.mkdtemp(prefix="career-assistant-tests-")
_DB_PATH = os.path.join(_TEST_ROOT, "test.db")
_UPLOAD_DIR = os.path.join(_TEST_ROOT, "uploads")

os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH}"
os.environ["UPLOAD_DIR"] = _UPLOAD_DIR
os.environ["LLM_PROVIDER"] = "local"
os.environ["LLM_API_KEY"] = ""
os.environ["DEBUG"] = "true"
os.environ["SECRET_KEY"] = "test-only-secret-key-0123456789-abcdefghijklmnop"
os.environ["AUTO_CREATE_TABLES"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401 - register all tables
from app.api.deps import get_db  # noqa: E402
from app.core.rate_limit import limiter  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(bind=engine)


def _override_get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[get_db] = _override_get_db
# Startup bootstraps MySQL; tests use SQLite and manage schema themselves.
app.router.on_startup.clear()

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

SAMPLE_RESUME = """Jane Doe
Austin, TX | jane.doe@example.com | +1 512 555 0199

PROFESSIONAL SUMMARY
Full stack developer with 4 years of experience building web applications with Python, FastAPI, React and SQL. Delivered REST APIs that improved response times by 35 percent.

TECHNICAL SKILLS
Python, JavaScript, TypeScript, React, FastAPI, Django, SQL, MySQL, Docker, AWS, Git, REST APIs

WORK EXPERIENCE
Senior Developer, Acme Corp (2021 - 2024)
- Built REST APIs with Python and FastAPI serving 10000 users per day.
- Developed React and TypeScript frontends with responsive layouts.
- Optimized MySQL queries and reduced latency by 30%.

EDUCATION
Bachelor of Technology in Computer Science, State University, 2020

PROJECTS
- Created a full stack dashboard using React, FastAPI and MySQL for 500 clients.

CERTIFICATIONS
AWS Certified Developer - Associate

LANGUAGES
English
"""


def docx_bytes(text: str = SAMPLE_RESUME) -> bytes:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def pdf_bytes(text: str = SAMPLE_RESUME) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    style = getSampleStyleSheet()["BodyText"]
    doc.build([Paragraph(line.replace("&", "&amp;"), style) for line in text.splitlines()])
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _reset_state():
    """Give every test a clean database and clean rate-limit counters."""
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    limiter._hits.clear()
    yield
    limiter._hits.clear()


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def make_user(client):
    """Register a fresh user and return email/password/tokens/headers."""
    created = 0

    def _make(email=None, password="Test1234", full_name="Test User"):
        nonlocal created
        created += 1
        email = email or f"user{created}@example.com"
        resp = client.post(
            "/api/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        assert resp.status_code == 201, resp.text
        tokens = resp.json()
        return {
            "email": email,
            "password": password,
            "tokens": tokens,
            "headers": {"Authorization": f"Bearer {tokens['access_token']}"},
        }

    return _make


@pytest.fixture()
def upload_resume(client):
    """Upload a valid DOCX resume for the supplied authenticated headers."""

    def _upload(headers, filename="resume.docx", content=None, mime=DOCX_MIME, text=SAMPLE_RESUME):
        data = content if content is not None else docx_bytes(text)
        resp = client.post(
            "/api/resumes/upload",
            files={"file": (filename, data, mime)},
            headers=headers,
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _upload


@pytest.fixture()
def sample_resume():
    return SAMPLE_RESUME
