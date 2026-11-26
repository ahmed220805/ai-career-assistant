"""Deterministic service-layer tests: NLP, ATS scoring, career, interview,
enhancement, parsing and secure file storage."""
from __future__ import annotations

import zipfile

import pytest

from app.core.errors import AppError
from app.services import nlp
from app.services.ats_service import DISCLAIMER, analyze
from app.services.career_service import recommendations, roadmap, skill_gap
from app.services.enhancement_service import enhance
from app.services.interview_service import evaluate_answer, generate_questions
from app.services.resume_parser import extract_text, parse_resume
from app.services.storage import delete_stored, resolve_stored, save_file, validate_upload

from tests.conftest import DOCX_MIME, SAMPLE_RESUME, docx_bytes, pdf_bytes

FULLSTACK_JD = (
    "We are hiring a Full Stack Developer with 3+ years of experience. "
    "Required skills: Python, FastAPI, React, TypeScript, SQL, MySQL, Docker, AWS, REST APIs and Git. "
    "You will design scalable REST APIs, build responsive front-end interfaces and write tests. "
    "A bachelor's degree in computer science is preferred."
)
OTHER_JD = (
    "We are hiring an iOS and Flutter developer for mobile applications. "
    "Required skills: Swift, Flutter, Dart, Android, iOS, Firebase and Xcode. "
    "You will build native mobile interfaces and publish apps to the App Store."
)


# ---------------------------------------------------------------------------
# NLP primitives
# ---------------------------------------------------------------------------
def test_extract_skills_detects_canonical_names_and_aliases():
    skills = {s["name"] for s in nlp.extract_skills("I built APIs with Python, reactjs and FastAPI")}
    assert {"Python", "React", "FastAPI"} <= skills


def test_tfidf_cosine_bounds():
    assert nlp.tfidf_cosine(SAMPLE_RESUME, SAMPLE_RESUME) == 100.0
    assert nlp.tfidf_cosine("quantum banana spacecraft", "accounting spreadsheet taxation") == 0.0
    assert nlp.tfidf_cosine("", "anything") == 0.0


def test_split_sections_finds_standard_headers():
    sections = nlp.split_sections(SAMPLE_RESUME)
    assert {"summary", "skills", "experience", "education", "projects"} <= set(sections)
    assert "Python" in sections["skills"]


def test_dedupe_preserve_keeps_first_occurrence_case_insensitively():
    assert nlp.dedupe_preserve(["Python", "python", "React", "react"]) == ["Python", "React"]


# ---------------------------------------------------------------------------
# ATS scoring
# ---------------------------------------------------------------------------
def test_analyze_is_deterministic():
    first = analyze(SAMPLE_RESUME, FULLSTACK_JD, "Full Stack Developer")
    second = analyze(SAMPLE_RESUME, FULLSTACK_JD, "Full Stack Developer")
    assert first == second


def test_analyze_scores_are_bounded_and_disclaimer_present():
    result = analyze(SAMPLE_RESUME, FULLSTACK_JD, "Full Stack Developer")
    values = [result["overall_score"], *result["scores"].values()]
    assert all(0.0 <= float(v) <= 100.0 for v in values)
    assert result["disclaimer"] == DISCLAIMER
    assert "not a guarantee" in DISCLAIMER


def test_analyze_reflects_real_keyword_overlap():
    jd = "We need Kubernetes and Python developers with React experience and Docker deployments."
    result = analyze(SAMPLE_RESUME, jd, "Platform Engineer")
    assert "Python" in result["matched_keywords"]
    assert "React" in result["matched_keywords"]
    assert "Kubernetes" in result["missing_keywords"]
    assert "Kubernetes" in result["technical_gaps"]


def test_analyze_scores_relevant_resume_above_unrelated_role():
    relevant = analyze(SAMPLE_RESUME, FULLSTACK_JD, "Full Stack Developer")
    unrelated = analyze(SAMPLE_RESUME, OTHER_JD, "iOS Developer")
    assert relevant["overall_score"] > unrelated["overall_score"]
    assert relevant["skills_match_pct"] > unrelated["skills_match_pct"]


def test_analyze_produces_actionable_suggestions():
    result = analyze(SAMPLE_RESUME, FULLSTACK_JD, "Full Stack Developer")
    assert result["suggestions"]
    assert all({"type", "title", "detail", "priority"} <= set(s) for s in result["suggestions"])
    assert result["section_analysis"]["experience"]["score"] >= 0


# ---------------------------------------------------------------------------
# Career services
# ---------------------------------------------------------------------------
def test_skill_gap_uses_actual_resume_skills():
    gap = skill_gap("Full Stack Developer", SAMPLE_RESUME)
    assert "Python" in gap["current_skills"]
    assert "Python" not in gap["missing_skills"]
    assert gap["coverage_pct"] > 0
    assert gap["priority_skills"] == gap["missing_skills"][:5]


def test_recommendations_are_ranked_and_bounded():
    gap = skill_gap("Full Stack Developer", SAMPLE_RESUME)
    recs = recommendations(gap)
    assert recs
    assert [r["match_score"] for r in recs] == sorted(
        (r["match_score"] for r in recs), reverse=True
    )
    assert all(0 <= r["match_score"] <= 99 for r in recs)
    assert all(r["required_skills"] and r["reason"] for r in recs)


def test_roadmap_has_one_milestone_per_week():
    gap = skill_gap("Full Stack Developer", SAMPLE_RESUME)
    rm = roadmap("Full Stack Developer", "beginner", 8, gap)
    assert rm["duration_weeks"] == 8
    assert len(rm["milestones"]) == 8
    assert [m["week_number"] for m in rm["milestones"]] == list(range(1, 9))
    assert rm["current_level"] == "beginner" and rm["target_level"] == "intermediate"


# ---------------------------------------------------------------------------
# Interview services
# ---------------------------------------------------------------------------
def test_generate_questions_respects_types_and_count():
    parsed = parse_resume(SAMPLE_RESUME)
    questions = generate_questions(
        "Full Stack Developer", ["technical", "hr", "behavioral"], 2, FULLSTACK_JD, parsed
    )
    assert len(questions) == 6
    assert {q["question_type"] for q in questions} == {"technical", "hr", "behavioral"}
    assert [q["order_index"] for q in questions] == list(range(len(questions)))
    assert all(q["question"] and q["guidance"] and q["sample_answer"] for q in questions)


def test_evaluate_answer_is_deterministic_and_rewards_detail():
    question = "Explain how you used Python to build REST APIs and what the outcome was."
    detailed = (
        "I built REST APIs with Python and FastAPI for 10000 daily users. I designed the schema, "
        "added indexes and wrote tests. The outcome was a 35 percent reduction in response time, "
        "and I learned the importance of measuring performance before optimizing."
    )
    first = evaluate_answer(question, detailed, "Use STAR")
    second = evaluate_answer(question, detailed, "Use STAR")
    assert first == second
    assert 0 <= first["score"] <= 100
    assert first["score"] > evaluate_answer(question, "I did it", "Use STAR")["score"]
    assert first["feedback"]["word_count"] > 30
    assert "python" in first["feedback"]["matched_terms"]


# ---------------------------------------------------------------------------
# Enhancement service
# ---------------------------------------------------------------------------
def test_enhancement_rewrites_only_supplied_content():
    parsed = parse_resume(SAMPLE_RESUME)
    result = enhance(SAMPLE_RESUME, parsed, FULLSTACK_JD, "Full Stack Developer")
    assert "Full stack developer" in result["enhanced_content"]["summary"]
    assert "Seeking Full Stack Developer roles" in result["enhanced_content"]["summary"]
    assert {s["id"] for s in result["suggestions"]} >= {"summary", "experience"}
    for line in result["original_content"]["experience"].splitlines():
        assert line.strip() in SAMPLE_RESUME
    assert result == enhance(SAMPLE_RESUME, parsed, FULLSTACK_JD, "Full Stack Developer")


# ---------------------------------------------------------------------------
# Resume parsing
# ---------------------------------------------------------------------------
def test_parse_resume_extracts_structured_fields(sample_resume):
    parsed = parse_resume(sample_resume)
    assert parsed["full_name"] == "Jane Doe"
    assert parsed["email"] == "jane.doe@example.com"
    assert "512" in parsed["phone"]
    assert {"Python", "React", "FastAPI"} <= {s["name"] for s in parsed["skills"]}
    assert "Bachelor of Technology" in parsed["education"][0]
    assert parsed["word_count"] > 100
    assert parsed["sections"]["experience"]


def test_extract_text_from_docx_and_pdf():
    docx_path, _ = save_file(docx_bytes(), 1, "docx", folder="resumes")
    pdf_path, _ = save_file(pdf_bytes(), 1, "pdf", folder="resumes")
    assert "Jane Doe" in extract_text(docx_path)
    assert "Jane Doe" in extract_text(pdf_path)
    delete_stored(docx_path)
    delete_stored(pdf_path)


# ---------------------------------------------------------------------------
# Secure file storage
# ---------------------------------------------------------------------------
def test_validate_upload_accepts_valid_docx_and_pdf():
    assert validate_upload(docx_bytes(), "cv.docx", DOCX_MIME) == "docx"
    assert validate_upload(pdf_bytes(), "cv.pdf", "application/pdf") == "pdf"


@pytest.mark.parametrize(
    "data, filename, mime, code",
    [
        (b"", "cv.pdf", "application/pdf", "empty_file"),
        (b"not a real pdf", "cv.pdf", "application/pdf", "invalid_signature"),
        (docx_bytes(), "cv.txt", DOCX_MIME, "invalid_extension"),
        (docx_bytes(), "cv.docx", "application/pdf", "mime_mismatch"),
    ],
)
def test_validate_upload_rejects_invalid_files(data, filename, mime, code):
    with pytest.raises(AppError) as exc:
        validate_upload(data, filename, mime)
    assert exc.value.code == code


def test_validate_upload_rejects_docx_without_document_xml():
    buf = __import__("io").BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "not a resume")
    with pytest.raises(AppError) as exc:
        validate_upload(buf.getvalue(), "cv.docx", DOCX_MIME)
    assert exc.value.code == "invalid_docx"


def test_save_resolve_and_delete_uses_random_names():
    data = docx_bytes()
    path, digest = save_file(data, 1, "docx", folder="resumes")
    assert path.startswith("resumes/1/")
    assert path.endswith(".docx")
    assert len(digest) == 64
    assert resolve_stored(path).read_bytes() == data
    delete_stored(path)
    with pytest.raises(AppError):
        resolve_stored(path)
