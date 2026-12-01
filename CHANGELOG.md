# Changelog

All notable changes to the Albus AI Proctoring Platform are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.0.0] - 2026-04-25

### Added
- Real-time WebSocket proctoring engine (tab switch, phone detection, face-away tracking)
- AI evaluation pipeline (OpenRouter integration with Gemma, GPT-4, Claude)
- Multi-tenant architecture: Companies, Students, Assessments, Questions
- RESTful API with versioned routes (`/api/v1`)
- JWT-based authentication with role-based access control (admin, company, student)
- Reactive frontend with React 18 + Vite + TailwindCSS
- OpenTelemetry observability stack (traces, metrics, logs)
- Prometheus metrics endpoint at `/metrics`
- Grafana dashboards with auto-provisioning (Albus Overview)
- Sentry error tracking with 10% sample rate
- Langfuse LLM observability wrapper (no-op fallback)
- Rate limiting via `slowapi` (100 req/min root, 10 req/min sensitive endpoints)
- MongoDB database with Beanie ODM (9 document models)
- Redis cache layer with connection pooling
- Qdrant vector database for semantic search
- Health check and readiness endpoints (`/health`)
- CORS middleware with configurable origins
- Static file serving for uploads (webcam snapshots)
- Background task scheduler (APScheduler) for auto-submitting expired sessions
- Docker multi-stage builds for backend and frontend
- Nginx reverse proxy with security headers and SPA routing
- Docker Compose files for development and production
- Production-ready monitoring stack (OTEL Collector, Prometheus, Loki, Grafana)
- MongoDB and node exporters for infrastructure monitoring
- Automated backup script with S3 sync support
- CI/CD pipeline with GitHub Actions (lint, security, test, build, deploy)
- Security scanning workflow (Safety, Bandit, Trivy, npm audit)
- Python test suite: 132 tests (unit, integration, e2e, WebSocket)
- Playwright E2E configuration for browser-based testing
- Load testing scripts (Locust and K6)
- Deployment guide with blue-green strategy support
- Runbook with severity levels, runbooks, and escalation contacts
- Multi-stage Dockerfiles with non-root users for security hardening

### Changed
- Migrated from single `main.py` to structured `app/main.py` with modular routers
- Replaced passlib with bcrypt directly for password hashing
- Pinned all Docker images to specific versions for deterministic builds
- Upgraded MongoDB from 6 to 7 (jammy)
- Refactored config into Pydantic BaseSettings with environment variable support
- Enhanced logging with JSON format and structured output
- Improved error handling with custom exception hierarchy

### Fixed
- WebSocket connection lifecycle (proper accept/disconnect handling)
- Test concurrency issues (unique emails via uuid, correct ObjectId handling in mocks)
- AsyncMock usage in tests (MagicMock vs AsyncMock for ws.accept compatibility)
- OTEL collector config (traces pipeline to debug exporter, environment attribute)
- Loki config (TSDB schema v13, boltdb → tsdb store)
- Prometheus target (mongo-exporter port corrected to 9216)
- Grafana dashboard (datasource refs added, graph → timeseries migration)
- Docker healthcheck for backend (HTTP endpoint, not shell command)
- Frontend nginx log dir permissions for non-root user
- CI/CD deploy conditions (proper github.ref checks, tag-based tagging)
- Security scan workflow (pinned trivy action to @0.29.0)
- Docker Compose production (backup env vars, network name, image pinning)

### Security
- Non-root user in all Docker images (albus/nginx)
- Security headers in nginx config (HSTS, CSP, X-Frame-Options, etc.)
- Rate limiting on sensitive endpoints
- Configurable CORS origins
- Environment variable validation in Pydantic config
- Dependency scanning in CI/CD pipeline
- Container image scanning with Trivy

---

## [1.0.0] - 2026-04-24

### Added
- Initial MVP: AI proctored assessment platform
- Basic exam session management
- Simple authentication flow
- Core evaluation engine
- Fundamental WebSocket support
