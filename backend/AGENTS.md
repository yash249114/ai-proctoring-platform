# Albus 2.1 Backend — Enterprise AI Proctoring Platform

## Architecture
- **Framework:** FastAPI + Python 3.10
- **Database:** MongoDB via Beanie ODM (12 models in `app/models/`)
- **Auth:** JWT (access + refresh) with bcrypt, OTP, CAPTCHA, session management
- **Cache:** Redis via `app/cache/redis.py`
- **Storage:** S3/MinIO only (`app/storage/base.py`)
- **Background:** APScheduler (`app/workers/tasks.py`)

## Project Structure
```
backend/
├── app/
│   ├── api/v1/routers/     # 9 routers: admin, company, student, assessment, question, exam, execute, scraper, ws
│   ├── core/               # config, auth, exceptions, logging, middleware, dependencies
│   ├── models/             # 12 Beanie models (Albus, Company, Student, Question, Assessment, ExamSession, Submission, Contact, Report, OTP, LoginHistory, UserSession)
│   ├── repositories/       # Data access layer
│   ├── schemas/            # Pydantic request/response models
│   ├── cache/              # Redis cache client
│   ├── storage/            # S3/MinIO storage (no local)
│   ├── events/             # Event bus
│   ├── workers/            # Background tasks
│   └── utils/              # Pagination, CAPTCHA, OTP, device detection, audit, password reset
├── tests/                  # 121 tests, all passing
├── app/main.py             # Production entry point
├── openapi.json            # OpenAPI 3.0 spec (32 routes)
├── postman_collection.json # Postman collection
├── API_REFERENCE.md        # Full API reference
└── DEVELOPER.md            # Developer guide
```

## Commands
- `pytest tests/ -k "not knowledge and not rag"` — 121 tests (0 failed)
- `ruff check app/ tests/` — zero errors
- `uvicorn app.main:app --reload` — dev server

## Auth Features
- Email + Password login with CAPTCHA support (Turnstile/reCAPTCHA)
- Email OTP authentication (request, verify, resend cooldown)
- Forgot password / password reset flow
- Session management (list/revoke sessions)
- Login history tracking (last 50 entries)
- Device detection from User-Agent
- Remember me (30-day tokens)
- Audit logging for all auth events
- Rate limiting on auth endpoints
- Role-based routing (company→dashboard, student→dashboard, admin→portal)

## API Routes (32 total)
- `/admin/...` — Admin portal (separate from public routes)
- `/api/v1/auth/company/...` — Company auth (register, login, OTP, forgot/reset password)
- `/api/v1/company/...` — Company profile, sessions, login history
- `/api/v1/student/...` — Student dashboard
- `/api/v1/assessments/...` — Assessment CRUD
- `/api/v1/questions/...` — Question CRUD
- `/api/v1/exam/...` — Exam start, submit, disqualify
- `/api/v1/execute` — Code execution in Docker sandbox (Python, JS, Java, C, C++)
- `/api/v1/scraper/fetch` — Question scraper
- `/api/v1/ws/...` — WebSocket session with proctoring
- `/albus/...` — Legacy admin routes (backward compat)
