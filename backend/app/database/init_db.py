"""Database bootstrap: create schema, tables and safe development seed data."""
from __future__ import annotations

import io
import logging
import re
from urllib.parse import unquote, urlparse

import pymysql
from sqlalchemy import select

from app.core.config import settings
from app.database.base import Base
from app.database.session import engine
import app.models  # noqa: F401 - register all tables on the metadata
from app.services.resume_parser import parse_resume
from app.services.storage import save_file

logger = logging.getLogger(__name__)

SAMPLE_RESUME = """Ahmed Raza
Bengaluru, India | ahmed.raza@example.com | +91 98765 43210
linkedin.com/in/ahmedraza | github.com/ahmedraza

PROFESSIONAL SUMMARY
Computer science graduate with 2 years of experience building web applications with Python, FastAPI and React.
Strong foundations in data structures, SQL databases and machine learning. Seeking a full stack developer role.

TECHNICAL SKILLS
Python, JavaScript, TypeScript, React, FastAPI, Django, SQL, MySQL, Docker, Git, AWS, Pandas, Scikit-learn

EDUCATION
Master of Computer Application, University of Delhi, 2024
Bachelor of Computer Science, Delhi University, 2022

WORK EXPERIENCE
Software Developer Intern, Tech Solutions, 2023 - 2024
• Developed REST APIs using Python and FastAPI serving 5000+ daily requests.
• Built responsive React dashboards and reduced page load time by 35%.
• Wrote SQL queries and optimized database indexes for MySQL.

PROJECTS
AI Resume Analyzer - Built a Python NLP application that extracts skills and scores resumes against job descriptions.
Portfolio Website - Created a React and Tailwind CSS portfolio deployed on AWS.

CERTIFICATIONS
AWS Certified Cloud Practitioner, 2024
Python for Everybody, Coursera

LANGUAGES
English, Hindi
"""


def ensure_database() -> bool:
    """Create the MySQL database if it does not exist. Returns False on failure."""
    if not settings.is_mysql:
        return True
    parsed = urlparse(settings.database_url)
    name = unquote(parsed.path.lstrip("/").split("?")[0])
    if not name:
        return False
    try:
        conn = pymysql.connect(
            host=parsed.hostname or "localhost",
            port=parsed.port or 3306,
            user=unquote(parsed.username or "root"),
            password=unquote(parsed.password or ""),
            charset="utf8mb4",
            connect_timeout=5,
        )
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.close()
        logger.info("MySQL database '%s' is ready", name)
        return True
    except Exception as exc:
        logger.warning("Could not create MySQL database automatically: %s", exc)
        return False


def init_database() -> bool:
    """Create tables and development seed data. Returns True when usable."""
    if not ensure_database():
        return False
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.warning("Could not create tables: %s", exc)
        return False
    if not settings.debug and not settings.seed_demo_data:
        return True
    try:
        from app.core.security import hash_password
        from app.database.session import SessionLocal
        from app.models.entities import Resume, User, UserProfile
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        db = SessionLocal()
        try:
            if db.scalar(select(User).where(User.email == "demo@career.ai")):
                return True
            user = User(email="demo@career.ai", password_hash=hash_password("Demo1234"),
                        full_name="Ahmed Raza", is_verified=True)
            db.add(user)
            db.flush()
            db.add(UserProfile(user_id=user.id, desired_role="Full Stack Developer",
                               experience_years=2, location="Bengaluru, India"))
            db.flush()
            from reportlab.lib.units import mm
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm)
            styles = getSampleStyleSheet()
            doc.build([Paragraph(line.replace("&", "&amp;").replace("<", "&lt;"), styles["BodyText"])
                       for line in SAMPLE_RESUME.splitlines() if line.strip()])
            path, digest = save_file(buf.getvalue(), user.id, "pdf", folder="resumes")
            parsed = parse_resume(SAMPLE_RESUME)
            db.add(Resume(
                user_id=user.id, original_filename="sample_resume.pdf", storage_path=path,
                mime_type="application/pdf", file_size=len(buf.getvalue()), file_hash=digest,
                raw_text=SAMPLE_RESUME, parsed_data=parsed, status="parsed", is_primary=True,
            ))
            db.commit()
            logger.info("Seeded development demo account demo@career.ai / Demo1234")
            return True
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Seed data skipped: %s", exc)
        return True
