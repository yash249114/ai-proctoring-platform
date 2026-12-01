<div align="center">

# 🧠 Albus — AI Proctored Assessment Platform

**Enterprise-grade, AI-powered proctored assessment platform for coding exams**  
Real-time monitoring · LLM-based code evaluation · Multi-tenant · Production-ready

[![CI/CD](https://img.shields.io/github/actions/workflow/status/yash249114/ai-proctoring-platform/ci-cd.yml?branch=main&label=CI%2FCD&logo=github)](https://github.com/yash249114/ai-proctoring-platform/actions)
[![Security Scan](https://img.shields.io/github/actions/workflow/status/yash249114/ai-proctoring-platform/security-scan.yml?branch=main&label=Security&logo=github)](https://github.com/yash249114/ai-proctoring-platform/actions)
[![Version](https://img.shields.io/badge/version-2.0.0-blue?logo=semver)](VERSION)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://www.docker.com/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

</div>

## Overview

Albus is a full-stack, AI-proctored assessment platform purpose-built for **coding exams**. It combines **real-time WebSocket proctoring** (tab-switch detection, face tracking, phone detection) with **LLM-powered code evaluation** via OpenRouter to deliver a complete remote assessment solution.

Three user roles — **Albus (super admin)**, **Company (recruiter/educator)**, and **Student (test taker)** — each with dedicated dashboards, authentication flows, and API scopes.

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│  Frontend   │─────▶│   Backend    │─────▶│   MongoDB    │
│  (React 18) │      │  (FastAPI)   │      │  (Primary)   │
└─────────────┘      └──────┬───────┘      └──────────────┘
       │                     │                      │
       │ WebSocket           │ Redis                │ Qdrant
       ▼                     ▼                      ▼
┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│  Proctoring │      │  Session     │      │  Vector DB   │
│  (Real-time)│      │  Cache       │      │  (AI/RAG)    │
└─────────────┘      └──────────────┘      └──────────────┘

            ┌──────────────────────────────────────────┐
            │          Observability Stack              │
            │  OTEL Collector → Prometheus + Loki       │
            │                       → Grafana + Sentry   │
            └──────────────────────────────────────────┘
```

## Features

### 🛡️ AI Proctoring
- **Real-time WebSocket** monitoring during exams
- Tab-switch detection with gap tracking
- Face-away detection and phone detection events
- Fullscreen enforcement with exit tracking
- Automated disqualification based on configurable thresholds
- Periodic webcam snapshots (every 30s)

### 🤖 AI Evaluation
- **LLM-powered code grading** via OpenRouter (Gemma, GPT-4, Claude)
- MCQ evaluation with exact-match scoring
- Per-question feedback with confidence scores
- Complexity analysis (time & space)
- Auto-submission on timer expiry

### 👥 Multi-Tenant Architecture
- **Albus** — Super admin dashboard, company management, platform oversight
- **Company** — Assessment creation, question bank, student management, results analytics
- **Student** — Exam dashboard, real-time proctored exams, results with AI feedback

### 📊 Observability & Monitoring
- OpenTelemetry tracing (traces, metrics, logs)
- Prometheus metrics with pre-configured dashboards
- Grafana dashboards (auto-provisioned)
- Loki log aggregation
- Sentry error tracking
- Langfuse LLM observability

### 🔧 Infrastructure
- Docker Compose for dev & production
- Multi-stage Docker builds (non-root users)
- GitHub Actions CI/CD (lint → test → build → deploy)
- Automated MongoDB backups with S3 sync
- Prometheus alert rules and Grafana auto-provisioning

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.11+, FastAPI, Uvicorn (ASGI) |
| **Database** | MongoDB 7 (Motor + Beanie ODM) |
| **Cache** | Redis 7 (AOF persistence) |
| **Vector DB** | Qdrant 1.13 (semantic search / RAG) |
| **Frontend** | React 18, Vite 5, TailwindCSS 3, Framer Motion |
| **Code Editor** | Monaco Editor (VS Code core) |
| **Charts** | Recharts |
| **AI / LLM** | OpenRouter (Gemma, GPT-4, Claude) |
| **Auth** | JWT (access + refresh), bcrypt, OTP |
| **Scraping** | BeautifulSoup4, httpx (LeetCode, CodeChef, GFG) |
| **Email** | SMTP (STARTTLS) with HTML templates |
| **Rate Limiting** | slowapi |
| **Background Tasks** | APScheduler |
| **Container** | Docker, Docker Compose (dev + prod) |
| **CI/CD** | GitHub Actions → GHCR |
| **Monitoring** | OpenTelemetry, Prometheus, Grafana, Loki |
| **Error Tracking** | Sentry |
| **LLM Observability** | Langfuse |
| **Load Testing** | Locust, k6 |
| **Testing** | Pytest, Playwright, Vitest |

## Quick Start

### Prerequisites

- Python 3.11+, Node.js 20+
- Docker & Docker Compose 2.20+ (for full stack)
- MongoDB 7 and Redis 7 (for local dev)

### Development

```bash
# Clone the repository
git clone https://github.com/yash249114/ai-proctoring-platform.git
cd ai-proctoring-platform

# Backend setup
cd backend
cp .env.example .env           # configure environment variables
pip install -r requirements.txt
uvicorn app.main:app --reload  # runs on :8000

# Frontend setup (in a separate terminal)
cd frontend
npm install
npm run dev                    # runs on :5173

# Or run the full stack with Docker
docker compose up --build -d
```

### Production

```bash
docker compose -f docker-compose.prod.yml up -d
```

See [Deployment Guide](docs/deployment-guide.md) for complete production setup (SSL, secrets, scaling).

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `MONGO_URI` | Yes | `mongodb://localhost:27017` | MongoDB connection string |
| `JWT_SECRET` | Yes | `change-me-in-production` | JWT signing key (min 32 chars) |
| `OPENROUTER_API_KEY` | Yes | — | OpenRouter API key for LLM evaluation |
| `ALBUS_EMAIL` | Yes | `admin@albus.ai` | Super admin email |
| `ALBUS_PASSWORD` | Yes | — | Super admin password |
| `MAIL_USERNAME` | For email | — | SMTP username |
| `MAIL_PASSWORD` | For email | — | SMTP password |
| `REDIS_URL` | No | `redis://localhost:6379/0` | Redis connection |
| `SENTRY_DSN` | No | — | Sentry error tracking |
| `OTLP_ENDPOINT` | No | `http://otel-collector:4318` | OpenTelemetry collector |

## Directory Structure

```
ai-proctoring-platform/
├── backend/                      # FastAPI application
│   ├── app/
│   │   ├── api/v1/routers/       # 7 REST routers + WebSocket
│   │   ├── core/                 # Auth, middleware, exceptions, logging
│   │   ├── models/               # 9 Beanie ODM document models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── repositories/         # Data access layer (base + 4 impls)
│   │   ├── services/             # Email service
│   │   ├── cache/                # Redis cache client
│   │   ├── storage/              # File storage abstraction (local/S3)
│   │   ├── events/               # In-process event bus
│   │   ├── workers/              # Background task scheduler
│   │   └── utils/                # Pagination, helpers
│   ├── services/                 # Legacy: proctor, eval, ws_manager, scraper, email
│   ├── routers/                  # Legacy: albus_auth only
│   ├── models/                   # Legacy: re-export shims
│   ├── tests/                    # 132 pytest tests
│   ├── main.py                   # Legacy entry point
│   └── app/main.py               # Production entry point
├── frontend/                     # React SPA
│   ├── src/
│   │   ├── pages/                # 20 lazy-loaded page components
│   │   ├── components/           # UI library, exam, AI, layout components
│   │   ├── context/              # Auth context & hooks
│   │   ├── hooks/                # useWebSocket, useProctoring, useTimer, etc.
│   │   └── api/                  # Axios instance, AI API
│   ├── tests/                    # Vitest tests
│   └── Dockerfile                # Multi-stage nginx build
├── config/                       # Infrastructure configuration
│   ├── prometheus.yml            # Metrics scraper config
│   ├── loki.yml                  # Log aggregation config
│   ├── otel-collector.yml        # OpenTelemetry pipeline
│   └── grafana/                  # Auto-provisioned dashboards & datasources
├── scripts/                      # deploy, backup, entrypoint
├── tests/load/                   # Locust + k6 load testing
├── docs/                         # Documentation
├── docker-compose.yml            # Development stack
├── docker-compose.prod.yml       # Production stack (11 services)
└── .github/workflows/            # CI/CD + Security Scan
```

## Documentation

| Document | Description |
|----------|-------------|
| [Architecture](ARCHITECTURE.md) | System architecture, component design, data flow |
| [API Reference](API.md) | REST API endpoints, authentication, WebSocket protocol |
| [AI Pipeline](AI.md) | Proctoring & evaluation pipeline, model details |
| [Deployment Guide](docs/deployment-guide.md) | Production deployment, env vars, scaling |
| [Security](SECURITY.md) | Security model, encryption, authentication |
| [Operational Runbook](docs/runbook.md) | Incident response, runbooks, monitoring |
| [Incident Response Guide](docs/incident-response-guide.md) | P0–P3 procedures, postmortem templates |
| [Maintenance Guide](docs/maintenance-guide.md) | Daily/weekly/monthly/quarterly procedures |
| [Contributing](CONTRIBUTING.md) | Development setup, code style, PR process |
| [Roadmap](ROADMAP.md) | Future plans and milestones |

## CI/CD Pipeline

```
Push → Lint & Format → Security Scan → Unit/Integration Tests (3.11, 3.12)
   → Docker Build & Push to GHCR → Staging Deploy → Production Deploy (tags)
```

**Quality gates:** linting clean, no critical vulnerabilities, all tests pass, coverage > 80%.

## License

[MIT](LICENSE) © 2026 Albus AI Proctoring Platform
