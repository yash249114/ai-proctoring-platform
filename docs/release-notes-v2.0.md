# Albus v2.0.0 — AI Proctored Assessment Platform

**Release Date:** 2026-04-25

We are excited to announce **Albus v2.0.0**, the first production-ready release of our AI-powered proctored assessment platform. This release transforms the MVP into an enterprise-grade system with comprehensive observability, CI/CD, security hardening, and operational tooling.

---

## What's New

### Real-Time Proctoring Engine
- WebSocket-based live proctoring with tab switch, phone detection, and face-away tracking
- Configurable violation thresholds with automatic disqualification
- Webcam snapshot capture and code change monitoring
- Proctor event logging and audit trail

### AI-Powered Evaluation
- Integration with OpenRouter (Gemma, GPT-4, Claude) for automated coding assessment
- MCQ evaluation with exact-match and confidence scoring
- Configurable evaluation criteria with weighted scoring

### Enterprise Observability
- **OpenTelemetry** distributed tracing (gRPC/HTTP exporters)
- **Prometheus** metrics (HTTP rate, latency, WS messages, evaluations)
- **Grafana** dashboards auto-provisioned with 6 panels
- **Loki** log aggregation with TSDB schema v13
- **Sentry** error tracking with 10% sample rate
- **Langfuse** LLM observability with no-op fallback

### Infrastructure & DevOps
- Multi-stage Docker builds (backend 3.11-slim, frontend nginx:1.27-alpine)
- Production Docker Compose with monitoring stack
- CI/CD pipeline (lint → security → test → build → deploy staging/production)
- Automated MongoDB backups with S3 sync
- Blue-green deployment support via deploy script
- Health checks on all critical services

### Security Hardening
- Non-root user in all containers (albus/nginx)
- Security headers via nginx (HSTS, CSP, X-Frame-Options)
- Rate limiting (100 req/min root, 10 req/min sensitive)
- Container image scanning (Trivy) and dependency auditing (Safety)
- Secrets management via environment variables

### Testing & Quality
- 132 automated tests (unit, integration, e2e, WebSocket)
- WebSocket endpoint test coverage (connect, heartbeat, messages)
- E2E auth flow and health check tests
- Load testing scripts (Locust, K6)
- Playwright E2E configuration

---

## Breaking Changes

None. v2.0.0 is the first versioned release. The MVP was unversioned.

---

## Upgrade Notes

If coming from the unversioned MVP:

1. **Environment variables** — rename `.env` variables per `backend/.env.example`
2. **MongoDB** — update to `mongo:7-jammy` for compatibility
3. **Docker Compose** — migrate from ad-hoc setup to `docker-compose.prod.yml`
4. **Observability** — configure OTLP, Prometheus, and Loki endpoints in `.env`

---

## Deployment

```bash
# Clone
git clone https://github.com/yash249114/ai-proctoring-platform.git
cd ai-proctoring-platform

# Configure
cp backend/.env.example backend/.env
# Edit .env with your secrets

# Deploy
docker compose -f docker-compose.prod.yml up -d
```

See [Deployment Guide](./deployment-guide.md) for full instructions.

---

## Documentation

- [Deployment Guide](./deployment-guide.md)
- [Runbook](./runbook.md)
- [Production Checklist](./production-checklist.md)
- [Release Checklist](./release-checklist.md)
- [Incident Response Guide](./incident-response-guide.md)
- [Maintenance Guide](./maintenance-guide.md)

---

## What's Next

- Real-time notification system for proctor alerts
- Advanced analytics dashboard with ML-based cheating detection
- Kubernetes Helm chart for大规模 deployment
- Multi-region active-active deployment support
- SOC 2 compliance documentation

---

_Albus — AI Proctored Assessment Platform_
