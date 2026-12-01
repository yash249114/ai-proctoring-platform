# Architecture — Albus AI Proctoring Platform

> **Version:** 2.0.0 | **Last updated:** 2026-04-25

## Table of Contents

1. [System Overview](#system-overview)
2. [Component Architecture](#component-architecture)
3. [Backend Architecture](#backend-architecture)
4. [Frontend Architecture](#frontend-architecture)
5. [Data Flow](#data-flow)
6. [Infrastructure Stack](#infrastructure-stack)
7. [Key Design Decisions](#key-design-decisions)

## System Overview

Albus is a **multi-tenant, AI-proctored assessment platform** architected as a modern full-stack web application. It uses a **RESTful API + WebSocket** backend, a **React SPA** frontend, **MongoDB** as the primary database, **Redis** for caching and session management, and **Qdrant** for vector search. The entire stack runs in Docker containers orchestrated via Docker Compose, with a comprehensive observability stack (OpenTelemetry, Prometheus, Grafana, Loki, Sentry).

## Component Architecture

```
                         ┌──────────┐
                         │  Client   │
                         │ (Browser) │
                         └────┬──────┘
                              │ HTTPS / WSS
                         ┌────▼──────┐
                         │   Nginx   │
                         │  Reverse  │
                         │   Proxy   │
                         └────┬──────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
        ┌─────▼─────┐  ┌─────▼─────┐  ┌──────▼──────┐
        │  Backend   │  │  Backend  │  │   Backend   │
        │ (Replica 1)│  │ (Replica 2)│  │ (Replica 3) │
        │  :8000     │  │  :8000    │  │   :8000     │
        └─────┬─────┘  └─────┬─────┘  └──────┬──────┘
              │               │               │
              └───────────────┼───────────────┘
                              │
    ┌─────────────────────────┼─────────────────────────┐
    │                         │                         │
   ┌▼──────────┐       ┌─────▼──────┐           ┌──────▼──────┐
   │  MongoDB  │       │   Redis    │           │    Qdrant   │
   │  :27017   │       │  :6379     │           │   :6333     │
   │ (Primary) │       │ (Cache/Pub)│           │ (Vector DB) │
   └───────────┘       └────────────┘           └─────────────┘

   ┌──────────────────────────────────────────────────────────────┐
   │                     Monitoring Stack                         │
   │  OTEL Collector (:4317/:4318)                                │
   │     ├─→ Prometheus (:9090) → Grafana (:3001)                 │
   │     ├─→ Loki (:3100) → Grafana                               │
   │     └─→ Debug exporter                                       │
   │  mongo-exporter (:9216)    node-exporter (:9100)              │
   │  Sentry (error tracking)   Langfuse (LLM observability)      │
   └──────────────────────────────────────────────────────────────┘
```

## Backend Architecture

### Application Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                          │
├─────────────────────────────────────────────────────────────────┤
│  Routers (7 v1 + 1 legacy)                                      │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌──────┐ ┌──────┐ │
│  │Company │ │Student │ │Assessm.│ │Question│ │ Exam │ │ WS   │ │
│  └────────┘ └────────┘ └────────┘ └────────┘ └──┬───┘ └──────┘ │
│                                                  │              │
├─────────────────────────────────────────────────────────────────┤
│  Middleware              │  Auth (JWT)  │  Rate Limiting          │
│  (CORS, Security Headers,│  (bcrypt,    │  (slowapi, 100/h)       │
│   Request Timing)       │   jose)      │                         │
├─────────────────────────────────────────────────────────────────┤
│  Services Layer                                                 │
│  ┌────────────────┐ ┌──────────────┐ ┌──────────────────────┐   │
│  │ Proctor Service│ │ Eval Engine  │ │ WS Connection Manager│   │
│  │ (thresholds,   │ │ (OpenRouter, │ │ (session→ws mapping) │   │
│  │  DQ logic)     │ │  MCQ match)  │ │                      │   │
│  └────────────────┘ └──────────────┘ └──────────────────────┘   │
│  ┌────────────────┐ ┌──────────────┐ ┌──────────────────────┐   │
│  │ Scraper Service│ │ Email Service│ │ Code Execution       │   │
│  │ (LC, GFG, CC)  │ │ (SMTP/HTML)  │ │ (Docker sandbox) †   │   │
│  └────────────────┘ └──────────────┘ └──────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  Data Layer                                                     │
│  ┌────────────────┐ ┌──────────────┐ ┌──────────────────────┐   │
│  │  9 Beanie ODM  │ │ Repositories│ │ Redis Cache Client   │   │
│  │  Document Models│ │ (base + 4)  │ │ (connection pool)    │   │
│  └────────────────┘ └──────────────┘ └──────────────────────┘   │
│  ┌────────────────┐ ┌──────────────┐                            │
│  │ Storage Abstrac│ │ Event Bus    │                            │
│  │ (Local / S3)   │ │ (in-process) │                            │
│  └────────────────┘ └──────────────┘                            │
├─────────────────────────────────────────────────────────────────┤
│  Infrastructure                                                 │
│  Background Scheduler (APScheduler) · OpenTelemetry · Prometheus│
└─────────────────────────────────────────────────────────────────┘

† Docker sandbox code execution is disabled by default (EXECUTION_ENABLED=false)
```

### Document Models (MongoDB via Beanie ODM)

| Model | Collection | Key Fields | Purpose |
|-------|-----------|------------|---------|
| `Albus` | `albus` | email, hashed_password, role | Super admin |
| `Company` | `companies` | name, email, verified, assessment_count | Tenant organizations |
| `Student` | `students` | email, name, college_id, company_id | Exam candidates |
| `Question` | `questions` | type, title, description, difficulty, tags, correct_answer | Question bank |
| `Assessment` | `assessments` | title, question_ids, duration, status, company_id | Exam configuration |
| `ExamSession` | `sessions` | session_id, student_id, status, proctor_log, answers, violation_count | Active exam state |
| `Submission` | `submissions` | session_id, total_score, per_question_scores, proctoring_summary | Graded results |
| `Contact` | `contacts` | email, subject, message | Support inquiries |
| `Report` | `reports` | email, issue_type, description | Issue reports |

### API Routers

| Router | Prefix | Endpoints | Auth |
|--------|--------|-----------|------|
| `company.py` | `/api/v1` | register, login, OTP, forgot/reset password, profile, sessions | Public / Company |
| `student.py` | `/api/v1` | login, profile, dashboard | Public / Student |
| `assessment.py` | `/api/v1` | CRUD, send, company listing | Company |
| `question.py` | `/api/v1` | CRUD, list by company, import from URL | Company |
| `exam.py` | `/api/v1` | start, submit, disqualify | Student / Company |
| `ws.py` | `/api/v1` | WebSocket: proctoring, code changes, snapshots | Student (JWT in query) |
| `admin.py` | `/api/v1` | Admin operations | Albus (super admin) |
| `albus_auth.py` | (legacy) | Albus login | Public |

### Key Design Patterns

- **Repository Pattern:** `BaseRepository<T>` with `find`, `find_all`, `create`, `update`, `delete` — concrete implementations for Company, Student, Question, Assessment
- **Dependency Injection:** FastAPI `Depends()` for auth (CompanyAccess, StudentAccess), DB sessions
- **Background Tasks:** FastAPI `BackgroundTasks` for async evaluation after submission; APScheduler for auto-submitting expired sessions
- **Event Bus:** In-process event bus (`app/events/`) for decoupled intra-service communication
- **Storage Abstraction:** `BaseStorage` with LocalStorage and S3Storage implementations, selected via `STORAGE_BACKEND` env var

## Frontend Architecture

### Component Tree

```
App.jsx
  ├── ErrorBoundary
  │   └── BrowserRouter
  │       └── AuthProvider (AuthContext)
  │           └── ToastContainer
  │               └── Routes (React.lazy)
  │                   ├── LandingPage          (Public)
  │                   ├── LoginSelector        (Public)
  │                   ├── AlbusLogin           (Public)
  │                   ├── CompanyLogin         (Public)
  │                   ├── CompanyRegister      (Public)
  │                   ├── StudentLogin         (Public)
  │                   ├── AlbusDashboard       (Protected: albus)
  │                   ├── CompanyDashboard     (Protected: company)
  │                   ├── StudentDashboard     (Protected: student)
  │                   ├── ExamPage             (Protected: student)
  │                   ├── ResultsPage          (Protected: student)
  │                   └── ... (other pages)
```

### State & Data Flow

- **Auth State:** Managed via `AuthContext` — JWT stored in `localStorage`, verified on mount via `/albus/me`, `/company/me`, or `/student/me`
- **HTTP Client:** Axios instance with `baseURL: "/api"`, request interceptor adds `Authorization: Bearer {token}`, response interceptor handles 401 → logout
- **WebSocket:** Connected during exams; manages heartbeat, reconnection (exponential backoff 1.5×, max 30s), and message routing
- **Exam State:** Local React state managed via custom hooks (`useWebSocket`, `useProctoring`, `useTimer`, `useFullscreen`)

### Key Hooks

| Hook | Purpose |
|------|---------|
| `useWebSocket` | WS connection lifecycle, heartbeat, reconnection, message send/receive |
| `useProctoring` | Tab visibility detection, window blur, webcam snapshot scheduling |
| `useTimer` | Countdown timer, auto-submit on expiry, warning state at <5 min |
| `useFullscreen` | Fullscreen enforcement, exit tracking, proctor event on exit limit |
| `useDebounce` | Generic debounce (default 300ms) |

## Data Flow

### Exam Lifecycle

```
1. Company creates assessment with questions
         │
2. Company sends assessment to students
   → Creates student accounts with auto-generated passwords
   → Sends credentials via email
         │
3. Student logs in → Dashboard shows pending assessments
         │
4. Student clicks "Start Exam"
   → POST /api/v1/exam/start
   → Creates ExamSession (UUID, status: "active")
   → Returns session_id + questions
         │
5. WebSocket connection established
   → WS /api/v1/ws/{session_id}?token={jwt}
   → Proctoring events flow continuously
         │
   ├─ Tab switch detected → proctor_event → check_disqualify()
   ├─ Phone detected      → proctor_event → check_disqualify()
   ├─ Face away           → proctor_event → check_disqualify()
   ├─ Webcam snapshot     → saved to storage every 30s
   └─ Code change         → saved to session.answers
         │
6. Student submits (or timer expires → auto-submit)
   → POST /api/v1/exam/submit
   → Status: "submitted"
   → Background task: evaluate_submission()
         │
7. Evaluation runs asynchronously
   → For each coding question: LLM call via OpenRouter
   → For each MCQ: exact string comparison
   → Submission created with per-question scores
   → WebSocket: "evaluation_complete" event
         │
8. Student views results
   → GET /exam/results/{session_id}
   → Shows scores, AI feedback, proctoring summary
```

### Authentication Flow

```
                    ┌──────────┐
                    │  Client  │
                    └────┬─────┘
                         │ POST /api/v1/auth/{role}/login
                         ▼
              ┌─────────────────────┐
              │  Verify credentials  │
              │  + CAPTCHA check     │
              └──────────┬──────────┘
                         │ Valid
                         ▼
              ┌─────────────────────┐
              │  Create Access Token │
              │  (JWT, exp: 24h)    │
              │  Create Refresh Token│
              │  (JWT, exp: 30d)    │
              └──────────┬──────────┘
                         │
               ┌─────────▼─────────┐
               │  Store in localStorage│
               │  Return to client     │
               └─────────────────────┘
                         │
              Subsequent requests:
              Authorization: Bearer <access_token>
                         │
                         ▼
              ┌─────────────────────┐
              │  decode_token()     │
              │  Verify iss, exp,   │
              │  signature          │
              └──────────┬──────────┘
                         │ Valid
                         ▼
              ┌─────────────────────┐
              │  Inject UserPayload │
              │  via Depends()      │
              └─────────────────────┘
```

## Infrastructure Stack

### Docker Services (Production)

| Service | Image | Replicas | Resources | Purpose |
|---------|-------|----------|-----------|---------|
| **backend** | ghcr.io/.../backend | 3 | 1 CPU, 1 GB | FastAPI app |
| **frontend** | ghcr.io/.../frontend | 1 | — | Nginx-served SPA |
| **mongo** | mongo:7-jammy | 1 | — | Primary database |
| **redis** | redis:7-alpine | 1 | — | Cache + pub/sub |
| **qdrant** | qdrant/qdrant:v1.13.0 | 1 | — | Vector search |
| **otel-collector** | otel/opentelemetry-collector-contrib:0.116.0 | 1 | — | Traces, metrics, logs pipeline |
| **prometheus** | prom/prometheus:v2.55.0 | 1 | — | Metrics storage (30d retention) |
| **grafana** | grafana/grafana:11.4.0 | 1 | — | Dashboards (auto-provisioned) |
| **loki** | grafana/loki:3.4.0 | 1 | — | Log aggregation |
| **mongo-exporter** | percona/mongodb_exporter:0.40 | 1 | — | MongoDB metrics |
| **node-exporter** | prom/node-exporter:v1.8.2 | 1 | — | Host metrics |
| **backup** | mongo:7-jammy | 1 | — | Daily mongodump |

### Observability Pipeline

```
Application (OpenTelemetry SDK)
     │
     ├─ Traces ──→ OTEL Collector (gRPC :4317 / HTTP :4318)
     │                │
     │                ├─→ Prometheus (metrics, :8889)
     │                ├─→ Loki (logs, :3100)
     │                └─→ Debug exporter
     │
     ├─ Metrics ──→ Prometheus (:9090) ──→ Grafana (:3001)
     │                │
     │                └─ Alert rules (via Grafana)
     │
     ├─ Logs ──→ Loki (:3100) ──→ Grafana
     │
     └─ Errors ──→ Sentry
```

### CI/CD Pipeline

```
GitHub Actions
  │
  ├─ Lint & Format (black, isort, flake8, mypy)  ← quality gate
  ├─ Security Scan (safety, bandit)               ← quality gate
  ├─ Tests (pytest, Python 3.11 + 3.12)          ← quality gate
  ├─ Docker Build & Push to GHCR                 ← main / tags only
  │   ├─ backend:sha, backend:latest, backend:tag
  │   └─ frontend:sha, frontend:latest, frontend:tag
  ├─ Staging Deploy                               ← main branch
  └─ Production Deploy                            ← version tags
```

## Key Design Decisions

### Why FastAPI over Django/Flask?
- Native async support for WebSocket proctoring and concurrent LLM calls
- Automatic OpenAPI docs (Swagger/ReDoc) for API consumers
- Pydantic integration for request/response validation

### Why MongoDB + Beanie over PostgreSQL?
- Schema flexibility for heterogeneous proctoring event logs and AI feedback structures
- Document model maps directly to assessment domain objects
- Good horizontal scalability for session-heavy workloads

### Why WebSocket + REST hybrid?
- **REST** for CRUD operations (assessments, questions, users)
- **WebSocket** for real-time exam communication (proctoring events, disqualification, evaluation results)
- Avoids polling overhead and enables sub-second event delivery during exams

### Why OpenRouter over direct API calls?
- Single API interface to multiple LLMs (Gemma, GPT-4, Claude)
- Built-in fallback and load balancing across providers
- Cost optimization through model selection per use case

### Why separate legacy routers?
- Gradual migration from monolithic `main.py` to modular `app/` structure
- `albus_auth.py` remains in legacy `routers/` because it lacks a v1 equivalent
- All other functionality migrated to `app/api/v1/routers/`
