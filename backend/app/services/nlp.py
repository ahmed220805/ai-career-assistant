"""Deterministic, dependency-light NLP helpers used across the application.

All scores are computed from the actual resume and job-description text. The
engine combines:
  * a curated technology/soft-skill taxonomy (multi-word aware),
  * TF-IDF weighted cosine similarity over lexical + synonym-expanded tokens,
  * section, formatting and experience heuristics.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Iterable

# ---------------------------------------------------------------------------
# Curated skill taxonomy. Keys are canonical names, values are aliases.
# ---------------------------------------------------------------------------
SKILL_TAXONOMY: dict[str, list[str]] = {
    # Programming languages
    "Python": ["python", "py3"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript", "ts"],
    "Java": ["java", "core java", "j2ee"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp", "c sharp"],
    "Go": ["golang", "go lang"],
    "Rust": ["rust"],
    "Ruby": ["ruby"],
    "PHP": ["php"],
    "Swift": ["swift"],
    "Kotlin": ["kotlin"],
    "Scala": ["scala"],
    "R": ["r programming", "r language"],
    "SQL": ["sql", "structured query language"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Bash": ["bash", "shell scripting"],
    "MATLAB": ["matlab"],
    # Web / frameworks
    "React": ["react.js", "reactjs", "react"],
    "Angular": ["angular", "angularjs"],
    "Vue.js": ["vue.js", "vuejs", "vue"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "Express": ["express.js", "expressjs", "express"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi", "fast api"],
    "Spring Boot": ["spring boot", "springboot"],
    "ASP.NET": ["asp.net", "aspnet", ".net core", "dotnet"],
    "Laravel": ["laravel"],
    "Rails": ["ruby on rails", "rails"],
    "Tailwind CSS": ["tailwind", "tailwindcss"],
    "Bootstrap": ["bootstrap"],
    "jQuery": ["jquery"],
    "GraphQL": ["graphql"],
    "REST APIs": ["rest api", "restful", "rest api's", "rest apis", "api development"],
    "WebSockets": ["websocket", "websockets"],
    # Data / ML
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Matplotlib": ["matplotlib"],
    "Seaborn": ["seaborn"],
    "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch", "torch"],
    "Keras": ["keras"],
    "OpenCV": ["opencv"],
    "NLTK": ["nltk", "natural language toolkit"],
    "SpaCy": ["spacy", "spaCy"],
    "Hugging Face": ["hugging face", "huggingface", "transformers"],
    "LangChain": ["langchain"],
    "OpenAI API": ["openai api", "openai", "gpt-4", "chatgpt api"],
    "Machine Learning": ["machine learning", "ml models", "supervised learning"],
    "Deep Learning": ["deep learning", "neural networks", "cnn", "rnn"],
    "NLP": ["nlp", "natural language processing", "text mining"],
    "Computer Vision": ["computer vision", "image processing"],
    "Data Analysis": ["data analysis", "data analytics", "data analyst"],
    "Data Science": ["data science", "data scientist"],
    "Statistics": ["statistics", "statistical analysis", "hypothesis testing"],
    "ETL": ["etl", "extract transform load"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["microsoft excel", "ms excel", "excel"],
    # Databases
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgres", "postgresql"],
    "MongoDB": ["mongodb", "mongo db"],
    "Redis": ["redis"],
    "SQLite": ["sqlite"],
    "Oracle Database": ["oracle db", "oracle database", "oracle sql"],
    "SQL Server": ["sql server", "mssql", "microsoft sql server"],
    "Elasticsearch": ["elasticsearch", "elastic search"],
    "DynamoDB": ["dynamodb", "dynamo db"],
    "Database Design": ["database design", "data modeling", "schema design"],
    # Cloud / DevOps
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "Azure": ["azure", "microsoft azure"],
    "Google Cloud": ["gcp", "google cloud", "google cloud platform"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration", "continuous delivery"],
    "GitHub Actions": ["github actions"],
    "Jenkins": ["jenkins"],
    "Terraform": ["terraform", "infrastructure as code"],
    "Linux": ["linux", "ubuntu", "unix"],
    "Git": ["git", "github", "gitlab", "version control"],
    "Nginx": ["nginx"],
    "Monitoring": ["prometheus", "grafana", "datadog", "monitoring"],
    # Security
    "Cybersecurity": ["cybersecurity", "cyber security", "information security"],
    "Penetration Testing": ["penetration testing", "pen testing", "vulnerability assessment"],
    "OWASP": ["owasp"],
    "Encryption": ["encryption", "cryptography", "ssl", "tls"],
    "OAuth": ["oauth", "oauth2", "jwt", "json web token", "authentication"],
    # Mobile / other
    "Android": ["android"],
    "iOS": ["ios development", "swiftui"],
    "Flutter": ["flutter", "dart"],
    "React Native": ["react native"],
    "Unity": ["unity", "unity3d"],
    "Blockchain": ["blockchain", "solidity", "smart contracts"],
    "IoT": ["iot", "internet of things", "arduino", "raspberry pi"],
    "Robotics": ["robotics", "ros"],
    # Business / product
    "Agile": ["agile", "scrum", "kanban", "sprint planning"],
    "Project Management": ["project management", "project manager"],
    "Product Management": ["product management", "product manager"],
    "UI/UX Design": ["ui/ux", "ux design", "user experience", "figma", "wireframing"],
    "Communication": ["communication", "communication skills", "presentation"],
    "Leadership": ["leadership", "team lead", "mentoring"],
    "Problem Solving": ["problem solving", "analytical skills", "critical thinking"],
    "Teamwork": ["teamwork", "collaboration", "team player"],
    "Time Management": ["time management", "organizational skills"],
    "Customer Support": ["customer support", "customer service"],
    "Marketing": ["digital marketing", "seo", "social media marketing"],
    "Salesforce": ["salesforce"],
    "SAP": ["sap"],
}

CATEGORY_BY_SKILL: dict[str, str] = {}
for _skill, _aliases in SKILL_TAXONOMY.items():
    if _skill in {"Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "SQL", "HTML", "CSS", "Bash", "MATLAB"}:
        CATEGORY_BY_SKILL[_skill] = "Programming Language"
    elif _skill in {"Communication", "Leadership", "Problem Solving", "Teamwork", "Time Management", "Agile", "Project Management", "Product Management", "UI/UX Design", "Customer Support", "Marketing"}:
        CATEGORY_BY_SKILL[_skill] = "Soft Skill"
    elif _skill in {"Cybersecurity", "Penetration Testing", "OWASP", "Encryption", "OAuth"}:
        CATEGORY_BY_SKILL[_skill] = "Security"
    elif _skill in {"AWS", "Azure", "Google Cloud", "Docker", "Kubernetes", "CI/CD", "Terraform", "Linux", "Git", "Nginx", "GitHub Actions", "Jenkins", "Monitoring"}:
        CATEGORY_BY_SKILL[_skill] = "Cloud / DevOps"
    elif _skill in {"MySQL", "PostgreSQL", "MongoDB", "Redis", "SQLite", "Oracle Database", "SQL Server", "Elasticsearch", "DynamoDB", "Database Design"}:
        CATEGORY_BY_SKILL[_skill] = "Database"
    elif _skill in {"Machine Learning", "Deep Learning", "NLP", "Computer Vision", "Data Science", "Data Analysis", "Statistics", "ETL", "Power BI", "Tableau", "Excel"}:
        CATEGORY_BY_SKILL[_skill] = "Data / AI"
    else:
        CATEGORY_BY_SKILL[_skill] = "Framework / Tool"

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "of", "to", "in", "on", "at", "by", "for",
    "with", "from", "as", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do",
    "does", "did", "will", "would", "can", "could", "should", "may", "might", "must", "i", "you", "he", "she",
    "it", "we", "they", "me", "him", "her", "us", "them", "my", "your", "his", "its", "our", "their", "this",
    "that", "these", "those", "there", "here", "what", "which", "who", "whom", "when", "where", "why", "how",
    "all", "any", "both", "each", "few", "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "own", "same", "so", "too", "very", "s", "t", "just", "also", "into", "over", "under", "again", "further",
    "about", "between", "through", "during", "before", "after", "above", "below", "up", "down", "out", "off",
    "your", "you'll", "we're", "it's", "looking", "look", "work", "working", "team", "years", "year", "role",
    "position", "candidate", "required", "requirements", "responsibilities", "qualifications", "preferred",
    "including", "include", "ability", "strong", "good", "excellent", "knowledge", "experience", "skills",
    "skill", "job", "company", "level", "new", "using", "used", "use", "help", "make", "ensure", "support",
}

# Conceptual similarities used for semantic (not just literal) overlap.
SYNONYM_GROUPS: list[set[str]] = [
    {"python", "django", "flask", "fastapi", "pandas"},
    {"javascript", "typescript", "react", "angular", "vue", "node", "frontend"},
    {"java", "spring", "android", "kotlin"},
    {"sql", "mysql", "postgres", "oracle", "database", "query"},
    {"aws", "azure", "cloud", "gcp", "devops"},
    {"docker", "kubernetes", "container", "deployment", "ci"},
    {"machine", "learning", "ai", "model", "deep", "neural", "tensorflow", "pytorch"},
    {"data", "analytics", "analysis", "reporting", "dashboard", "visualization"},
    {"security", "secure", "authentication", "authorization", "encryption", "owasp"},
    {"test", "testing", "pytest", "qa", "debug", "quality"},
    {"api", "rest", "graphql", "endpoint", "backend", "microservice"},
    {"design", "ui", "ux", "figma", "prototype", "wireframe"},
    {"leadership", "manage", "mentor", "lead", "team"},
    {"communication", "present", "write", "document", "collaborate"},
]
_SYNONYM_MAP: dict[str, set[str]] = {}
for _g in SYNONYM_GROUPS:
    for _w in _g:
        _SYNONYM_MAP.setdefault(_w, set()).update(_g - {_w})


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower().replace(" ", " ")).strip()


def extract_skills(text: str) -> list[dict]:
    """Return canonical skills found in text with matched alias and category."""
    hay = normalize(text)
    found: list[dict] = []
    for canonical, aliases in SKILL_TAXONOMY.items():
        best = None
        for alias in [canonical, *aliases]:
            pattern = r"(?<![a-z0-9+#.])" + re.escape(alias.lower()) + r"(?![a-z0-9+#])"
            m = re.search(pattern, hay)
            if m:
                if best is None or len(alias) > len(best):
                    best = alias
        if best:
            found.append({"name": canonical, "matched": best, "category": CATEGORY_BY_SKILL.get(canonical, "Other")})
    return found


def tokenize(text: str, expand_synonyms: bool = True) -> list[str]:
    hay = normalize(text)
    hay = re.sub(r"[^a-z0-9+#.\s/-]", " ", hay)
    tokens: list[str] = []
    for raw in re.findall(r"[a-z0-9+#.]+", hay):
        t = raw.strip(".")
        if len(t) < 2 or t in STOPWORDS or t.isdigit():
            continue
        tokens.append(t)
        if expand_synonyms:
            tokens.extend(sorted(_SYNONYM_MAP.get(t, set()))[:4])
    return tokens


def tfidf_cosine(text_a: str, text_b: str) -> float:
    """TF-IDF cosine similarity with light synonym expansion (0-100)."""
    a, b = tokenize(text_a), tokenize(text_b)
    if not a or not b:
        return 0.0
    docs = [a, b]
    df: Counter[str] = Counter()
    for doc in docs:
        df.update(set(doc))
    n = len(docs)

    def vector(doc: list[str]) -> dict[str, float]:
        tf = Counter(doc)
        vec = {}
        for term, count in tf.items():
            idf = math.log((n + 1) / (df[term] + 1)) + 1
            vec[term] = (1 + math.log(count)) * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1
        return {k: v / norm for k, v in vec.items()}

    va, vb = vector(a), vector(b)
    dot = sum(v * vb.get(k, 0) for k, v in va.items())
    return round(max(0.0, min(1.0, dot)) * 100, 2)


# Boilerplate that appears in job descriptions but is not a useful ATS keyword.
KEYWORD_STOPWORDS = STOPWORDS | {
    "bachelor", "bachelors", "master", "masters", "degree", "diploma", "phd", "preferred", "plus",
    "applications", "application", "interfaces", "interface", "pipelines", "pipeline",
    "related", "field", "fields", "environment", "environments", "tools", "technologies",
    "systems", "solutions", "products", "platforms", "processes", "practices", "stakeholders",
    "deliver", "delivering", "delivery", "implement", "implementing", "implementation",
    "create", "creating", "manage", "managing", "management", "collaborate", "collaboration",
    "collaborative", "communicate", "communication", "responsibility", "opportunity",
}


def extract_keywords(text: str, limit: int = 30) -> list[dict]:
    """Extract weighted keywords from a job description.

    Taxonomy skills always count. Additional domain terms must appear at least
    twice so that one-off boilerplate ("bachelor's degree ... is preferred") does
    not pollute the matched/missing keyword lists.
    """
    hay = normalize(text)
    skills = extract_skills(hay)
    keyword_map: dict[str, dict] = {}
    for s in skills:
        keyword_map[s["name"].lower()] = {
            "keyword": s["name"], "importance": 3.0, "source": "taxonomy", "category": s["category"]
        }
    # Trailing punctuation is stripped so terms like "pipelines." stay clean.
    words = [w for w in re.findall(r"[a-z][a-z0-9+#]*", hay)
             if w not in KEYWORD_STOPWORDS and len(w) > 2]
    counts = Counter(words)
    for word, count in counts.most_common(80):
        key = word.lower()
        if key in keyword_map or key in KEYWORD_STOPWORDS:
            continue
        if count < 2:
            continue
        keyword_map[key] = {
            "keyword": word.title() if len(word) > 3 else word,
            "importance": min(2.0, 0.6 + count * 0.18),
            "source": "frequency",
            "category": "Domain term",
        }
    ordered = sorted(keyword_map.values(), key=lambda x: (-x["importance"], x["keyword"].lower()))
    return ordered[:limit]


SECTION_HEADERS = {
    "summary": ["summary", "professional summary", "profile", "objective", "about me", "career objective"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history", "career history"],
    "education": ["education", "academic background", "qualifications", "academic qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "competencies", "technologies", "technical expertise"],
    "projects": ["projects", "personal projects", "academic projects", "project experience"],
    "certifications": ["certifications", "certificates", "licenses", "certification"],
    "languages": ["languages", "language proficiency", "spoken languages"],
    "contact": ["contact", "contact information", "personal details"],
    "awards": ["awards", "achievements", "honors"],
}


def split_sections(text: str) -> dict[str, str]:
    """Detect resume sections by header lines."""
    lines = (text or "").splitlines()
    sections: dict[str, list[str]] = {k: [] for k in SECTION_HEADERS}
    current = "summary"
    for line in lines:
        stripped = line.strip()
        low = re.sub(r"[^a-z ]", "", stripped.lower()).strip()
        matched = None
        for section, headers in SECTION_HEADERS.items():
            if low and any(low == h or low.startswith(h + " ") for h in headers) and len(low) < 45:
                matched = section
                break
        if matched:
            current = matched
            continue
        if stripped:
            sections.setdefault(current, []).append(stripped)
    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def format_analysis(text: str, sections: dict[str, str]) -> tuple[float, list[str]]:
    """Return formatting score 0-100 and concrete formatting issues."""
    score = 100.0
    issues: list[str] = []
    words = len(re.findall(r"\b\w+\b", text or ""))
    if words < 180:
        score -= 18
        issues.append("Resume is quite short; add more detail to your experience and projects.")
    elif words > 1400:
        score -= 10
        issues.append("Resume is very long; consider trimming to 1-2 pages.")
    for key in ("summary", "experience", "education", "skills"):
        if not sections.get(key):
            score -= 12
            issues.append(f"Missing or unclear '{key}' section.")
    if not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        score -= 10
        issues.append("No professional email address found.")
    if not re.search(r"(\+?\d[\d\s().-]{7,}\d)", text):
        score -= 6
        issues.append("No phone number found.")
    if not re.search(r"(?m)^\s*[-•*▪]", text):
        score -= 8
        issues.append("Use bullet points for experience and projects to improve readability.")
    if re.search(r"\b(I|my|me)\b", text):
        score -= 5
        issues.append("Avoid first-person pronouns; use concise action-oriented phrases.")
    if not re.search(r"\b(19|20)\d{2}\b", text):
        score -= 8
        issues.append("Add dates to your experience and education entries.")
    quantified = len(re.findall(r"\b\d+%|\$\d+|\b\d{2,}\+?\s*(users|clients|people|projects|hours|k|m)\b", normalize(text)))
    if quantified == 0:
        score -= 7
        issues.append("Add measurable achievements (e.g. 'improved performance by 30%').")
    return round(max(0.0, min(100.0, score)), 2), issues


def relevance_score(resume_text: str, jd_text: str) -> float:
    """Experience/education relevance using concept overlap in those sections."""
    sections = split_sections(resume_text)
    focus = " ".join([sections.get("experience", ""), sections.get("projects", ""), sections.get("education", "")])
    if not focus:
        focus = resume_text
    return tfidf_cosine(focus, jd_text)


def dedupe_preserve(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out
