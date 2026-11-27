# AI Career Assistant & ATS Resume Analyzer

A full-stack career workspace that parses real resumes, computes transparent ATS
compatibility scores, recommends roles from the candidate's actual skills,
rewrites resumes without inventing facts, and prepares mock interview answers.

The application ships with 19 routed pages, a FastAPI REST backend, MySQL 8 as
the primary database, Alembic migrations, and a deterministic local NLP engine
that works with **no API key**. An external LLM can optionally improve wording,
but it never produces or alters scores.

---

## 1. Features

| Module | What it does |
| --- | --- |
| User & resume management | Registration, JWT auth, profile/avatar, secure PDF/DOCX uploads, primary resume, replacement, authenticated downloads |
| ATS analysis | Weighted keyword (32%), skills (24%), semantic (14%), experience (14%), education (6%), formatting (6%) and section-quality (4%) scoring with a visible disclaimer |
| Career recommendations | Skill-gap analysis against real role profiles, ranked role matches, learning resources and week-by-week roadmaps |
| Resume enhancement | Action-verb rewrites, quantified-result prompts and ATS-safe PDF/DOCX export of only supplied facts |
| Interview preparation | Skill-aware question generation, deterministic answer evaluation, session progress and dashboard trend charts |

Every number shown in the UI is computed from the uploaded resume and the
job description. There are no random or hardcoded statistics.

---

## 2. Project layout

```
ai-career-assistant/
├── .env                     # active local configuration (git-ignored)
├── .env.example             # documented configuration template
├── backend/
│   ├── app/
│   │   ├── api/             # auth, users, resumes, ats, career, enhancement,
│   │   │                    # interview, dashboard, dependency injection
│   │   ├── core/            # config, security, rate limiting, error handlers
│   │   ├── database/        # engine, base, MySQL bootstrap, startup init
│   │   ├── models/          # 20 normalized SQLAlchemy tables
│   │   ├── schemas/         # strict Pydantic request/response models
│   │   └── services/        # NLP, ATS scoring, career, enhancement,
│   │                        # interview, file storage, export, AI adapter
│   ├── alembic/versions/    # initial schema migration
│   ├── tests/               # 68 pytest tests (unit + API integration)
│   ├── pytest.ini
│   └── requirements.txt
├── database/
│   ├── mysql/my.ini         # local, project-scoped MySQL 8 configuration
│   └── schema.sql           # full generated MySQL DDL (20 tables)
├── frontend/
│   └── src/{pages,components,context,lib}
└── uploads/                 # stored files (outside the static web root)
```

### Routes (19)

`/`, `/login`, `/register`, `/forgot-password`, `/app/dashboard`,
`/app/profile`, `/app/resumes`, `/app/resumes/upload`, `/app/ats`,
`/app/ats/results/:id`, `/app/ats/history`, `/app/career`,
`/app/career/skill-gap`, `/app/career/roadmap`, `/app/enhancement`,
`/app/interview`, `/app/interview/questions/:id`, `/app/settings`, `/app/help`.

**Demo account:** `demo@career.ai` / `Demo1234`

---

## 3. Quick start

### Prerequisites

- Python 3.11+
- Node.js 20+
- MySQL 8.0+ (a project-local, uninitialized binary installation is supported)

### 3.1 Configure the environment

```powershell
cp .env.example .env
# Edit .env: set a strong SECRET_KEY and your database credentials.
```

### 3.2 Initialize MySQL once

If MySQL is installed but has no initialized data directory:

```powershell
mysqld --initialize-insecure --defaults-file="database\mysql\my.ini"
```

Start the server (leave this terminal running):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe" `
  --defaults-file="C:\Users\admin-pc\Documents\Default Project\ai-career-assistant\database\mysql\my.ini" --console
```

Create the database and a least-privilege application user. Credentials are
read from the environment, never from source code:

```powershell
$env:MYSQL_ROOT_PASSWORD = ""            # local dev root password
$env:MYSQL_APP_PASSWORD = "career_app_dev"
cd backend
.\.venv\Scripts\python.exe -m app.database.setup_mysql
```

### 3.3 Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

API docs: <http://localhost:8000/docs> · Health: <http://localhost:8000/health>

### 3.4 Frontend

```powershell
cd frontend
npm install
npm run dev
```

App: <http://localhost:5173> (Vite proxies `/api` to port 8000).

Production build: `npm run build`.

---

## 4. Database

MySQL 8 is the primary database (20 tables with foreign keys, indexes and
timestamps). The authoritative DDL is `database/schema.sql`; Alembic manages
schema changes (`backend/alembic/versions/086997644a2f_initial_schema.py`).

Tables: `users`, `user_profiles`, `resumes`, `resume_sections`, `resume_skills`,
`job_descriptions`, `ats_analyses`, `ats_analysis_keywords`,
`skill_gap_analyses`, `career_recommendations`, `learning_resources`,
`career_roadmaps`, `roadmap_milestones`, `resume_enhancements`,
`interview_sessions`, `interview_questions`, `interview_answers`,
`user_activity_logs`, `password_reset_tokens`, `refresh_tokens`.

For automated tests only, the suite transparently substitutes a temporary
SQLite database via the `DATABASE_URL` environment variable; application code
and Alembic continue to target MySQL by default.

---

## 5. AI configuration

`LLM_PROVIDER` in `.env` selects one of three modes:

- `local` (default) — deterministic NLP scoring, no network calls, no key.
- `openai` — any OpenAI-compatible `/chat/completions` endpoint (set
  `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`).
- `ollama` — local Ollama server (no API key).

If a provider is unreachable the service logs a warning and falls back to the
local engine. External output is limited to wording suggestions; all scores,
matches and gaps come from the deterministic engine.

---

## 6. Security

- Argon2id password hashing; password policy enforced by Pydantic.
- Short-lived HS256 access tokens; rotating refresh tokens stored only as
  SHA-256 hashes with reuse detection and expiry.
- In-process rate limits on login, registration, password reset and refresh.
  Deployments with multiple uvicorn workers should replace this with Redis.
- Ownership checks on every resource; missing and foreign IDs both return 404
  to prevent enumeration.
- Uploads validated by extension **and** MIME **and** magic bytes; DOCX
  archives are inspected for `word/document.xml` and path traversal.
- Random UUID storage names under `uploads/`, outside the static web root;
  files are served only through authenticated endpoints.
- CORS restricted to the configured frontend origin; security headers added
  to every response; raw database errors never returned to clients.
- No credentials or API keys in source; `setup_mysql.py` reads them from the
  environment and escapes identifiers/values.
- Reset tokens are single-use, hashed at rest and revoke all sessions after a
  password change. In debug mode only, the token is returned in a response
  header so the local flow can be tested without SMTP.

Verified scans: **Bandit** (0 issues), **pip-audit** (0 known vulnerabilities),
**npm audit** (0 vulnerabilities).

---

## 7. Tests and verification

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m bandit -r app -q
.\.venv\Scripts\python.exe -m pip_audit --progress-spinner off
cd ..\frontend
npm run build
$env:Path = "C:\Program Files\nodejs;" + $env:Path
& "C:\Program Files\nodejs\npm.cmd" audit
```

The 68 backend tests cover:

- password hashing, JWT expiry/tampering/type checks, refresh rotation
- rate limiter behaviour
- NLP helpers and deterministic ATS scoring bounds/overlap
- career, interview and enhancement services
- PDF/DOCX parsing and upload signature/MIME/size validation
- every API router, including cross-user 404 access-control checks
- dashboard data being derived from real records

Browser verification covered registration, login, password reset, resume
upload, ATS analysis and results/history, enhancement save/download, interview
answering, all protected routes and responsive layouts.

---

## 8. Troubleshooting

- **`Can't connect to MySQL`** — start `mysqld` with the project `my.ini`
  (section 3.2) and confirm port 3306 is listening.
- **Port 8000/5173 already in use** — stop the previous server or change the
  port in the uvicorn/Vite command and `FRONTEND_ORIGIN`/proxy settings.
- **Reset token missing in UI** — reset tokens are only exposed in the
  response header when `DEBUG=true`; production must send an email instead.
- **Large JS bundle warning** — Vite reports a non-fatal chunk-size advisory;
  the app builds and runs correctly. Split routes with dynamic imports if
  further optimisation is desired.

---

## 9. Project report

A formatted ~20-page MCA project report is available at:

`documentation/AI Career Assistant Documentation - Ahmed Raza - 2610174003 - Final.docx`

It follows the supplied CIRIS report format and includes the certificate,
evaluation, declaration, acknowledgement, seven technical chapters, application
screenshots, conclusion and references.

---

## 10. Free-tier deployment (Render + Neon)

A `render.yaml` blueprint deploys both tiers on Render’s free plan:

- **API:** Python/FastAPI web service, `backend/` root directory.
- **Web:** Vite static site, `frontend/` root directory, built with
  `VITE_API_URL` pointing at the API service hostname.
- **Database:** Neon’s permanently free Postgres tier. Paste the Neon
  connection string into the `DATABASE_URL` prompt when creating the blueprint.

Steps:

1. Create a Neon project and copy its pooled Postgres connection string.
2. In Render, create a new **Blueprint** from this repository’s `main` branch.
3. Provide the Neon `DATABASE_URL` when prompted. `SECRET_KEY` is generated
   automatically and never appears in source control.
4. Render builds and starts both services. The API creates the 20 tables on
   first boot and seeds the public demo account because `SEED_DEMO_DATA=true`.

Demo login (public deployment only): `demo@career.ai` / `Demo1234`.

#### Password reset email

The forgot-password flow sends a real, single-use 30-minute link to
`FRONTEND_ORIGIN/reset-password`.

**Important:** Render free web services block outbound SMTP ports `25`, `465`
and `587`, so Gmail SMTP only works locally. On the free deployment use Brevo's
HTTPS API instead:

1. Create a free Brevo account at <https://www.brevo.com> (300 emails/day).
2. Verify your sender address under **Senders & Domains → Single Senders**.
3. Create an API key under **API Keys**.
4. Set these on the **API** service in Render:

| Variable | Value |
| --- | --- |
| `EMAIL_PROVIDER` | `brevo` |
| `BREVO_API_KEY` | Your Brevo API key |
| `EMAIL_FROM_EMAIL` | The verified sender address |
| `EMAIL_FROM_NAME` | `AI Career Assistant` |
| `FRONTEND_ORIGIN` | Must match the deployed frontend origin used in the link |

Local development can still use the default `EMAIL_PROVIDER=smtp` with
`SMTP_USER`, `SMTP_PASSWORD` (16-character Gmail App Password) and
`SMTP_FROM_EMAIL`. With `DEBUG=false`, an unconfigured provider returns a clear
`503 email_not_configured` instead of falsely claiming that a message was sent.

### Live deployment

- **Web app:** <https://ai-career-assistant-web.onrender.com>
- **API / health:** <https://ai-career-assistant-api-zo8n.onrender.com/health>
- **Source:** <https://github.com/ahmed220805/ai-career-assistant>

`.python-version` pins Python 3.11.9 so Render installs prebuilt dependency
wheels instead of compiling them from source.

Free-tier caveats: Render web services sleep after inactivity, so the first
request after a pause can take ~30–60 seconds. Uploaded files live on the
service’s ephemeral filesystem and are lost on restart; the database is
persistent. For production, use a paid always-on service and object storage.
