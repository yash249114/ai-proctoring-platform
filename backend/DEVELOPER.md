# Backend Developer Guide — Albus 2.0

## Quick Start

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # edit secrets
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for Swagger UI.

## Test Suite

```bash
pytest tests/ -k "not knowledge and not rag" -v   # 121 tests, ~18s
pytest tests/ -k "not knowledge and not rag" --cov=app --cov-report=term-missing
```

## Code Quality

```bash
ruff check app/ tests/        # zero errors target
ruff format app/ tests/       # auto-format
mypy app/ --ignore-missing-imports --no-strict-optional
```

## API Routes (22 total)

### v1 (prefixed `/api/v1`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/company/register` | — | Register company |
| POST | `/api/v1/auth/company/login` | — | Company login |
| POST | `/api/v1/auth/student/login` | — | Student login |
| GET | `/api/v1/company/me` | Bearer (company) | Company profile |
| GET | `/api/v1/company/assessments` | Bearer (company) | List company assessments |
| GET | `/api/v1/company/questions` | Bearer (company) | List company questions |
| POST | `/api/v1/assessments/create` | Bearer (company) | Create assessment |
| GET | `/api/v1/assessments/{id}` | Bearer (company) | Get assessment |
| PUT | `/api/v1/assessments/{id}` | Bearer (company) | Update assessment |
| DELETE | `/api/v1/assessments/{id}` | Bearer (company) | Delete assessment |
| POST | `/api/v1/assessments/{id}/send` | Bearer (company) | Send to students |
| POST | `/api/v1/questions/create` | Bearer (company) | Create question |
| GET | `/api/v1/questions/{id}` | Bearer (company) | Get question |
| PUT | `/api/v1/questions/{id}` | Bearer (company) | Update question |
| DELETE | `/api/v1/questions/{id}` | Bearer (company) | Delete question |
| POST | `/api/v1/exam/start` | Bearer (student) | Start exam |
| POST | `/api/v1/exam/submit` | Bearer (student) | Submit exam |
| POST | `/api/v1/exam/disqualify` | Bearer (company) | Disqualify student |
| GET | `/api/v1/student/dashboard` | Bearer (student) | Student dashboard |
| POST | `/api/v1/scraper/fetch` | Bearer (company) | Fetch question from URL |
| WS | `/api/v1/ws/{session_id}?token=` | Query param | WebSocket session |

### Legacy (no prefix, only `albus_auth` kept)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/albus/login` | — | Admin login |
| GET | `/albus/companies` | Bearer (albus) | List companies |
| POST | `/albus/companies/{id}/verify` | Bearer (albus) | Verify company |
| GET | `/albus/stats` | Bearer (albus) | Platform stats |

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Root status |
| GET | `/health` | Health check |

## Architecture Layers

```
HTTP Request
  → FastAPI Router (app/api/v1/routers/)
    → Dependencies (app/core/dependencies.py) — auth guards
      → Service Logic (inline in router or app/services/)
        → Repository (app/repositories/) — optional data access
          → Document Model (app/models/) — Beanie ODM
            → MongoDB
```

- **Routers**: Handle HTTP, call services, return responses
- **Dependencies**: JWT decode, role check, token extraction
- **Services**: Business logic (eval_engine, proctor_service, etc.)
- **Repositories**: Data access abstraction (find/find_all/count/create/update/delete)
- **Models**: Beanie Document classes with indexes
- **Schemas**: Pydantic request/response models

## WebSocket Protocol

Connect: `ws://host/api/v1/ws/{session_id}?token={jwt}`

### Client → Server messages:
- `{"type": "heartbeat"}` — keepalive
- `{"type": "proctor_event", "event": "tab_switch", "severity": "low", "gap_seconds": 5}` — proctoring event
- `{"type": "code_change", "question_id": "q1", "code": "...", "language": "python"}` — code snapshot (throttled 5s)
- `{"type": "answer_update", "question_id": "q1", "answer": "..."}` — answer save
- `{"type": "webcam_snapshot", "image": "data:image/jpeg;base64,..."}` — webcam frame

### Server → Client messages:
- `{"type": "heartbeat", "message": "ping"}` — server ping (30s idle)
- `{"type": "error", "message": "..."}` — error notification
- Redis Pub/Sub messages for real-time updates

## Background Tasks

- `auto_submit_expired_sessions`: Runs every 5 min, submits sessions past their duration limit
- AI evaluation via `BackgroundTasks.add_task(evaluate_submission, ...)` on exam submit

## Deployment

- Entry point: `app.main:app`
- Required env: `MONGO_URI`, `JWT_SECRET`, `ALBUS_EMAIL`, `ALBUS_PASSWORD`
- Optional: `REDIS_URL`, `OPENROUTER_API_KEY`, `GMAIL_*`, `S3_*`
