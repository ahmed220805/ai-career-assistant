"""Skill-gap analysis, career recommendations and personalized roadmaps."""
from __future__ import annotations

import math

from app.services.nlp import dedupe_preserve, extract_skills

ROLE_PROFILES: dict[str, dict] = {
    "Full Stack Developer": {
        "skills": ["JavaScript", "TypeScript", "React", "Node.js", "Python", "SQL", "REST APIs", "Git", "Docker", "AWS", "HTML", "CSS"],
        "certifications": ["AWS Certified Developer - Associate", "Meta Front-End Developer Professional Certificate"],
        "projects": ["Build and deploy a full-stack application with authentication and a REST API",
                     "Create a real-time collaboration feature using WebSockets"],
        "duration": "3-6 months",
    },
    "Frontend Developer": {
        "skills": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Tailwind CSS", "Git", "UI/UX Design", "REST APIs"],
        "certifications": ["Meta Front-End Developer Professional Certificate", "freeCodeCamp Responsive Web Design"],
        "projects": ["Build a responsive dashboard with reusable components and dark mode",
                     "Recreate a popular website pixel-perfectly and publish it"],
        "duration": "2-4 months",
    },
    "Backend Developer": {
        "skills": ["Python", "Java", "SQL", "PostgreSQL", "REST APIs", "Docker", "Git", "Redis", "AWS", "Cybersecurity"],
        "certifications": ["AWS Certified Cloud Practitioner", "Docker Certified Associate"],
        "projects": ["Design a scalable REST API with caching, tests and CI/CD",
                     "Build a small microservice with JWT authentication and rate limiting"],
        "duration": "3-5 months",
    },
    "Data Analyst": {
        "skills": ["SQL", "Python", "Pandas", "NumPy", "Excel", "Power BI", "Tableau", "Statistics", "Data Analysis", "Matplotlib"],
        "certifications": ["Microsoft Power BI Data Analyst Associate (PL-300)", "Google Data Analytics Professional Certificate"],
        "projects": ["Create an interactive sales dashboard with Power BI and present insights",
                     "Perform exploratory data analysis on a public dataset and publish a report"],
        "duration": "2-4 months",
    },
    "Data Scientist": {
        "skills": ["Python", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "Statistics", "SQL", "TensorFlow", "Data Visualization", "Matplotlib"],
        "certifications": ["IBM Data Science Professional Certificate", "TensorFlow Developer Certificate"],
        "projects": ["Build an end-to-end machine learning model with evaluation and deployment",
                     "Create a predictive analytics notebook on a Kaggle dataset"],
        "duration": "4-8 months",
    },
    "Machine Learning Engineer": {
        "skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "Scikit-learn", "Docker", "AWS", "SQL", "Git", "NLP"],
        "certifications": ["TensorFlow Developer Certificate", "AWS Certified Machine Learning - Specialty"],
        "projects": ["Train, evaluate and deploy an image-classification model behind an API",
                     "Build an end-to-end ML pipeline with experiment tracking"],
        "duration": "5-9 months",
    },
    "DevOps Engineer": {
        "skills": ["Linux", "Docker", "Kubernetes", "CI/CD", "AWS", "Terraform", "Git", "Jenkins", "Python", "Monitoring"],
        "certifications": ["AWS Certified DevOps Engineer - Professional", "Certified Kubernetes Application Developer (CKAD)"],
        "projects": ["Containerize an app and deploy it with a CI/CD pipeline",
                     "Write Terraform modules to provision a multi-environment cloud setup"],
        "duration": "4-7 months",
    },
    "Cybersecurity Analyst": {
        "skills": ["Cybersecurity", "Network Security", "Penetration Testing", "OWASP", "Linux", "Python", "Encryption", "Security", "SIEM"],
        "certifications": ["CompTIA Security+", "Certified Ethical Hacker (CEH)", "TryHackMe beginner path"],
        "projects": ["Perform a vulnerability assessment of a deliberately vulnerable lab and write a report",
                     "Implement authentication, authorization and secure headers in a sample web app"],
        "duration": "4-8 months",
    },
    "Mobile App Developer": {
        "skills": ["Flutter", "Dart", "React Native", "Android", "iOS", "JavaScript", "REST APIs", "Git", "Firebase"],
        "certifications": ["Flutter Development Bootcamp Certificate", "Google Associate Android Developer"],
        "projects": ["Build a cross-platform mobile app with offline storage and push notifications",
                     "Publish a small utility app to the Google Play Store"],
        "duration": "3-6 months",
    },
    "UI/UX Designer": {
        "skills": ["UI/UX Design", "Figma", "Prototyping", "User Research", "Wireframing", "HTML", "CSS", "Communication"],
        "certifications": ["Google UX Design Professional Certificate", "Interaction Design Foundation UX course"],
        "projects": ["Design a complete mobile app flow in Figma with a clickable prototype",
                     "Run a usability test and iterate on the design based on findings"],
        "duration": "2-5 months",
    },
    "Cloud Engineer": {
        "skills": ["AWS", "Azure", "Docker", "Kubernetes", "Linux", "Terraform", "Python", "CI/CD", "Networking"],
        "certifications": ["AWS Certified Solutions Architect - Associate", "Microsoft Azure Administrator (AZ-104)"],
        "projects": ["Deploy a highly available web app on a cloud provider using infrastructure as code",
                     "Set up monitoring, alerting and automated backups for a deployed service"],
        "duration": "4-8 months",
    },
}

RESOURCE_TEMPLATES = {
    "Programming Language": [("freeCodeCamp", "course", 20), ("Coursera", "course", 30)],
    "Framework / Tool": [("Official documentation", "documentation", 8), ("Udemy", "course", 15)],
    "Database": [("W3Schools SQL Tutorial", "tutorial", 10), ("Coursera", "course", 25)],
    "Cloud / DevOps": [("AWS Training", "course", 25), ("Docker Official Get Started", "documentation", 8)],
    "Data / AI": [("Kaggle Learn", "course", 12), ("Coursera", "course", 30)],
    "Security": [("OWASP Top 10 Guide", "documentation", 6), ("TryHackMe", "lab", 20)],
    "Soft Skill": [("LinkedIn Learning", "course", 5), ("Coursera", "course", 10)],
    "Other": [("freeCodeCamp", "course", 15), ("Coursera", "course", 20)],
}


def _skill_names(text_or_data: str | list[dict]) -> list[str]:
    if isinstance(text_or_data, str):
        return [s["name"] for s in extract_skills(text_or_data)]
    return [s["name"] for s in text_or_data]


def skill_gap(target_role: str, resume_text: str) -> dict:
    """Compare the user's real skills to the requirements of a target role."""
    profile = ROLE_PROFILES.get(target_role)
    if not profile:
        # Build a role profile dynamically from the requested role words + taxonomy.
        extracted = [s["name"] for s in extract_skills(target_role)]
        required = extracted or ["Communication", "Problem Solving", "Teamwork", "SQL", "Git"]
        profile = {"skills": required, "certifications": [], "projects": [], "duration": "3-6 months"}
    current = dedupe_preserve(_skill_names(resume_text))
    current_set = {c.lower() for c in current}
    missing = [s for s in profile["skills"] if s.lower() not in current_set]
    present = [s for s in profile["skills"] if s.lower() in current_set]
    priority = missing[:5]
    coverage = round(len(present) / len(profile["skills"]) * 100, 2) if profile["skills"] else 0
    return {
        "target_role": target_role,
        "current_skills": current,
        "present_required": present,
        "missing_skills": missing,
        "priority_skills": priority,
        "coverage_pct": coverage,
        "analysis": {
            "summary": f"You currently demonstrate {len(present)} of {len(profile['skills'])} core skills for {target_role}.",
            "strongest_areas": present[:5],
            "recommended_focus": priority,
            "estimated_effort": profile["duration"],
        },
    }


def resources_for(skill: str, category: str) -> list[dict]:
    providers = RESOURCE_TEMPLATES.get(category, RESOURCE_TEMPLATES["Other"])
    out = []
    for provider, rtype, hours in providers:
        out.append({
            "title": f"{skill} - {rtype.title()}",
            "provider": provider,
            "resource_type": rtype,
            "url": f"https://www.google.com/search?q={skill.replace(' ', '+')}+{provider.replace(' ', '+')}+learning",
            "duration_hours": hours,
            "cost": "Free / Paid options",
        })
    return out


def recommendations(gap: dict, limit: int = 6) -> list[dict]:
    """Rank roles by fit against the user's actual skills."""
    current = {s.lower() for s in gap["current_skills"]}
    results = []
    target = gap["target_role"].lower()
    for role, profile in ROLE_PROFILES.items():
        required = profile["skills"]
        overlap = [s for s in required if s.lower() in current]
        missing = [s for s in required if s.lower() not in current]
        base = len(overlap) / len(required) * 100 if required else 0
        # Boost the explicitly requested target role without fabricating fit.
        boost = 12 if target in role.lower() or role.lower() in target else 0
        score = round(min(99.0, base + boost), 2)
        results.append({
            "role_title": role,
            "match_score": score,
            "reason": f"{len(overlap)} of {len(required)} core skills already present: "
                      + (", ".join(overlap[:5]) if overlap else "no direct matches yet"),
            "required_skills": required,
            "missing_skills": missing,
            "certifications": profile["certifications"],
            "resources": [r for s in (missing or required)[:4] for r in resources_for(s, "Other")][:8],
            "projects": profile["projects"],
            "estimated_duration": profile["duration"],
        })
    results.sort(key=lambda r: -r["match_score"])
    return results[:limit]


def roadmap(target_role: str, current_level: str, duration_weeks: int, gap: dict) -> dict:
    """Create a week-by-week roadmap from actual missing skills."""
    profile = ROLE_PROFILES.get(target_level if False else target_role, {
        "skills": gap.get("present_required", []) + gap.get("missing_skills", []),
        "certifications": [], "projects": [], "duration": f"{duration_weeks} weeks",
    })
    needed = gap.get("missing_skills") or profile["skills"][:6]
    level_order = {"beginner": ("beginner", "intermediate"), "intermediate": ("intermediate", "advanced"),
                   "advanced": ("advanced", "expert")}
    start, end = level_order.get(current_level, level_order["beginner"])
    milestones = []
    weeks = max(4, duration_weeks)
    chunk = max(1, math.ceil(len(needed) / max(1, weeks - 2)))
    skill_chunks = [needed[i:i + chunk] for i in range(0, len(needed), chunk)] or [profile["skills"][:3]]
    for week in range(1, weeks + 1):
        skills = skill_chunks[min(week - 1, len(skill_chunks) - 1)]
        if week == 1:
            title = f"Foundations for {target_role}"
            desc = "Review core concepts and set up your development environment."
            skills = ["Problem Solving", "Git"] + skills
        elif week == weeks:
            title = "Capstone and portfolio"
            desc = "Build and publish a project that demonstrates the skills learned."
            skills = profile["projects"][:1] or skills
        else:
            title = f"Develop {', '.join(skills[:2]) if skills else 'core skills'}"
            desc = f"Study and practise {', '.join(skills)} with a small hands-on exercise."
        milestones.append({
            "week_number": week,
            "title": title[:200],
            "description": desc,
            "skills": skills,
            "resources": [r for s in skills[:2] for r in resources_for(s, "Other")[:1]],
            "completed": False,
        })
    return {
        "career_goal": target_role,
        "current_level": start,
        "target_level": end,
        "duration_weeks": weeks,
        "required_skills": profile["skills"],
        "courses": [r for s in needed[:4] for r in resources_for(s, "Other")[:1]],
        "certifications": profile["certifications"],
        "milestones": milestones,
    }
