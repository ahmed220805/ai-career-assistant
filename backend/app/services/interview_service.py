"""Interview question generation and mock-answer evaluation."""
from __future__ import annotations

import re

from app.services.nlp import extract_skills, normalize, split_sections

TECH_TEMPLATES = {
    "Python": "Explain the difference between a list, tuple and dictionary in Python, and when you would use each.",
    "JavaScript": "How does the JavaScript event loop work, and how have you handled asynchronous code?",
    "TypeScript": "What problem does TypeScript solve, and how do you type an API response safely?",
    "React": "Explain React's rendering lifecycle and how you would optimize a slow component.",
    "Node.js": "How do you handle back-pressure and unhandled promise rejections in a Node.js service?",
    "SQL": "Write a query that finds duplicate emails, and explain how indexes would change its performance.",
    "MySQL": "How would you troubleshoot a slow MySQL query in production?",
    "PostgreSQL": "What are PostgreSQL indexes and when would you choose a GIN index?",
    "Docker": "Explain the difference between a Docker image and a container with an example from your work.",
    "Kubernetes": "How would you roll out an update with zero downtime in Kubernetes?",
    "AWS": "Which AWS services have you used, and how did you secure access to them?",
    "Machine Learning": "How do you detect overfitting and what techniques do you use to prevent it?",
    "Data Analysis": "Walk through your process for turning a raw dataset into an actionable insight.",
    "Cybersecurity": "Explain the OWASP Top 10 and how you would mitigate injection risks.",
    "REST APIs": "How do you design a REST API that is secure, versioned and backwards compatible?",
    "Git": "Describe a time you resolved a difficult merge conflict or reused Git to recover lost work.",
}
HR_TEMPLATES = [
    "Tell me about yourself and how your background fits the {role} role.",
    "Why are you interested in this position and what motivates you?",
    "What are your greatest strengths and how have you demonstrated them?",
    "Describe an area you are currently developing and how you are doing it.",
    "Where do you see yourself in three years?",
    "How do you handle competing priorities and tight deadlines?",
    "Why should we hire you for this role?",
]
BEHAVIORAL_TEMPLATES = [
    "Tell me about a challenging project you worked on. What was your role and what was the outcome?",
    "Describe a time you disagreed with a teammate. How did you resolve it?",
    "Tell me about a mistake you made at work and what you learned from it.",
    "Describe a situation where you had to learn a new technology quickly.",
    "Give an example of a time you took initiative beyond your responsibilities.",
    "Tell me about a project that failed or faced a major setback. What did you do?",
]
JOB_TEMPLATES = [
    "This role requires {skills}. Describe a project where you used these skills.",
    "How would you approach the main responsibilities described in this job posting?",
    "Which requirements in this job description are strongest in your background, and which need development?",
    "What questions would you ask the interviewer about this role's day-to-day work?",
]


def _sample_answer(skill: str, role: str, parsed: dict | None) -> str:
    projects = (parsed or {}).get("projects") or []
    experience = (parsed or {}).get("work_experience") or []
    evidence = (projects or experience)[0] if (projects or experience) else "a relevant project"
    return (f"In my work on {evidence[:160]}, I applied {skill} to solve a concrete problem. "
            f"I would describe the context, the specific decisions I made, the result, and what I learned. "
            f"For a {role} role I would connect that experience directly to the team's needs.")


def generate_questions(role_title: str, types: list[str], count_per_type: int,
                       jd_text: str | None, parsed: dict | None) -> list[dict]:
    skills = [s["name"] for s in (parsed or {}).get("skills", [])] if parsed else []
    jd_skills = [s["name"] for s in extract_skills(jd_text or "")]
    focus = list(dict.fromkeys((jd_skills or skills)[:6])) or ["your core technical skills"]
    result: list[dict] = []
    order = 0

    def add(qtype: str, question: str, guidance: str, sample: str, difficulty: str) -> None:
        nonlocal order
        result.append({
            "question_type": qtype, "question": question, "guidance": guidance,
            "sample_answer": sample, "difficulty": difficulty, "order_index": order,
        })
        order += 1

    if "technical" in types:
        chosen = focus[:max(1, count_per_type)] if len(focus) > 1 else (skills or focus)[:max(1, count_per_type)]
        for skill in chosen:
            template = next((v for k, v in TECH_TEMPLATES.items() if k.lower() in skill.lower()),
                            f"Explain the key concepts of {skill} and describe how you have applied them in practice.")
            add("technical", template,
                f"Structure: concept -> real example from your resume -> result -> reflection. Reference your actual {skill} experience.",
                _sample_answer(skill, role_title, parsed), "intermediate" if skill in skills else "advanced")
    if "hr" in types:
        for t in HR_TEMPLATES[:count_per_type]:
            add("hr", t.format(role=role_title),
                "Use the STAR structure (Situation, Task, Action, Result) and keep it under 2 minutes.",
                f"Focus on your real background: {', '.join(skills[:4]) or 'your key strengths'} and how they transfer to {role_title}.", "easy")
    if "behavioral" in types:
        for t in BEHAVIORAL_TEMPLATES[:count_per_type]:
            add("behavioral", t,
                "Give one specific real example. State the result and quantify it if you can.",
                "A strong answer names the situation, your exact actions, the measurable outcome and the lesson learned.", "medium")
    if "job_specific" in types and jd_text:
        for t in JOB_TEMPLATES[:count_per_type]:
            add("job_specific", t.format(skills=", ".join(focus[:3])),
                "Refer directly to the job description and to only the experience listed on your resume.",
                _sample_answer(focus[0], role_title, parsed), "intermediate")
    return result


STOP = set("the a an and or of to in for with on is are was were be i you my we this that it as at by from".split())


def evaluate_answer(question: str, answer: str, guidance: str = "") -> dict:
    """Score a mock answer from content signals - never random."""
    text = normalize(answer)
    words = re.findall(r"\b[a-z]{3,}\b", text)
    key_terms = [w for w in re.findall(r"\b[a-z]{4,}\b", normalize(question)) if w not in STOP]
    hits = [w for w in set(key_terms) if w in words]
    length_score = min(100.0, len(words) / 60 * 100)
    relevance = len(hits) / len(set(key_terms)) * 100 if key_terms else 60.0
    structure_bonus = 10 if re.search(r"\b(result|outcome|learned|impact|achieved|improved)\b", text) else 0
    score = round(min(100.0, length_score * 0.35 + relevance * 0.55 + structure_bonus), 1)
    strengths = []
    improvements = []
    if len(words) >= 40:
        strengths.append("Good level of detail.")
    else:
        improvements.append("Add more detail: aim for 40-100 words with a concrete example.")
    if hits:
        strengths.append(f"Directly addresses key terms: {', '.join(hits[:4])}.")
    else:
        improvements.append("Tie your answer more closely to the question's subject.")
    if structure_bonus:
        strengths.append("Includes an outcome or reflection.")
    else:
        improvements.append("Finish with the result and what you learned.")
    return {
        "score": score,
        "feedback": {
            "strengths": strengths,
            "improvements": improvements,
            "word_count": len(words),
            "matched_terms": hits[:8],
            "guidance": guidance,
        },
    }
