# Albus AI Proctoring Platform — Deployment Guide

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Environment Setup](#environment-setup)
3. [Docker Build](#docker-build)
4. [Database Setup](#database-setup)
5. [Production Deployment](#production-deployment)
6. [Monitoring Stack](#monitoring-stack)
7. [Backup & Recovery](#backup--recovery)
8. [CI/CD Pipeline](#cicd-pipeline)

---

## Prerequisites

- Docker Engine 24+
- Docker Compose 2.20+
- Git
- 4+ GB RAM, 2+ vCPUs
- Domain with DNS (production)
- SSL certificate (production)

### Required Tools

```bash
# Install Docker
curl -fsSL https://get.docker.com | sh

# Install Compose plugin
docker compose version  # should show v2.20+

# Clone repository
git clone https://github.com/yash249114/ai-proctoring-platform.git
cd ai-proctoring-platform
```

---

## Environment Setup

### 1. Create Environment File

```bash
cp .env.example .env
# Edit .env with your values
```

### 2. Required Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb://mongo:27017` |
| `JWT_SECRET` | JWT signing secret (min 32 chars) | `change-me-in-production` |
| `OPENROUTER_API_KEY` | OpenRouter API key | _(required)_ |
| `ALBUS_EMAIL` | Super admin email | `admin@albus.ai` |
| `ALBUS_PASSWORD` | Super admin password | _(required)_ |
| `MAIL_USERNAME` | SMTP username | _(required for email)_ |
| `MAIL_PASSWORD` | SMTP password | _(required for email)_ |
| `SENTRY_DSN` | Sentry error tracking DSN | _(optional)_ |
| `OTLP_ENDPOINT` | OpenTelemetry collector endpoint | `http://otel-collector:4318` |

### 3. Generate Strong Secrets

```bash
# Generate JWT_SECRET
openssl rand -hex 32

# Generate admin password
openssl rand -base64 24
```

---

## Docker Build

### Development Build

```bash
# Build and start everything
docker compose up --build -d

# View logs
docker compose logs -f backend
```

### Production Build

```bash
# Build optimized images
docker compose -f docker-compose.prod.yml build

# Push to registry
docker tag backend:latest ghcr.io/yash249114/ai-proctoring-platform/backend:latest
docker push ghcr.io/yash249114/ai-proctoring-platform/backend:latest
```

### Multi-arch Build

```bash
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  --push \
  -t ghcr.io/yash249114/ai-proctoring-platform/backend:latest \
  ./backend
```

---

## Database Setup

### MongoDB

```bash
# Connect to MongoDB
mongosh --host localhost --port 27017 -u admin -p password

# Create indexes
use ai_proctoring
db.sessions.createIndex({ "session_id": 1 }, { unique: true })
db.sessions.createIndex({ "student_id": 1, "status": 1 })
db.assessments.createIndex({ "company_id": 1 })
db.students.createIndex({ "email": 1 }, { unique: true })
```

### Redis (for caching and rate limiting)

```bash
# Verify Redis
redis-cli -h localhost ping
# Should return: PONG
```

---

## Production Deployment

### Docker Compose (Swarm)

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.prod.yml albus

# Verify
docker service ls
docker service ps albus_backend
```

### Kubernetes (Kustomize)

```bash
kubectl apply -k kustomize/production

# Verify
kubectl get pods -n albus-production
kubectl rollout status deployment/backend -n albus-production
```

### Blue-Green Deployment

1. Deploy new version to `green` stack
2. Run smoke tests
3. Switch traffic via load balancer
4. Keep `blue` as rollback target

---

## Monitoring Stack

### Access Dashboards

| Service | URL | Default Credentials |
|---------|-----|---------------------|
| Grafana | `http://localhost:3001` | `admin` / `password` |
| Prometheus | `http://localhost:9090` | — |
| Loki | `http://localhost:3100` | — |

### Pre-configured Dashboards

- **Albus Overview** — HTTP rates, latency, active sessions
- **Database** — MongoDB performance, slow queries
- **AI Evaluation** — LLM latency, token usage, error rates
- **Proctoring** — Violation rates, disqualification events

### Alerting Rules

| Alert | Condition | Severity |
|-------|-----------|----------|
| High Error Rate | error_rate > 5% | critical |
| High Latency | p99 > 2s | warning |
| Low Disk Space | disk_free < 10% | critical |
| Service Down | healthcheck fails 3x | critical |

---

## Backup & Recovery

### Automated Backups

Backups run daily at 02:00 UTC via the `backup` service in docker-compose.

```bash
# View backup status
ls -la backups/mongo/

# Manual backup
docker compose exec backup /backup.sh
```

### Recovery

```bash
# Restore from latest backup
mongorestore \
  --host mongo \
  --username admin \
  --password password \
  --drop \
  --gzip \
  backups/mongo/latest/ai_proctoring/

# Restore specific backup
mongorestore \
  --host mongo \
  --username admin \
  --password password \
  --drop \
  --gzip \
  backups/mongo/20250101-020000/ai_proctoring/
```

### Backup Retention

| Backup Type | Retention | Storage |
|-------------|-----------|---------|
| Local | 7 days | Docker volume |
| S3 (optional) | 30 days | AWS S3 |

---

## CI/CD Pipeline

### Workflows

| Workflow | Trigger | Actions |
|----------|---------|---------|
| `ci-cd.yml` | Push to `main` | Lint → Test → Build → Deploy |
| `security-scan.yml` | Weekly + PR | Vulnerability scan |

### Quality Gates

1. ✅ All tests pass
2. ✅ No critical security vulnerabilities
3. ✅ Code coverage > 80%
4. ✅ Linting passes (black, isort, flake8)
5. ✅ Type checking passes (mypy)

### Rollback

```bash
# Revert to previous version
IMAGE_TAG=previous-commit ./scripts/deploy.sh production previous-commit

# Or via kubectl
kubectl rollout undo deployment/backend -n albus-production
```

---

## Troubleshooting

### Common Issues

| Issue | Cause | Resolution |
|-------|-------|------------|
| Backend won't start | MongoDB not ready | Check `docker compose logs mongo` |
| Healthcheck fails | Missing env vars | Verify `.env` has all required values |
| High memory usage | Too many workers | Reduce `--workers` in Dockerfile CMD |
| Slow AI eval | Rate limited | Check OpenRouter quota |
| Email not sending | Wrong app password | Generate new Gmail app password |

### Debug Mode

```bash
# Enable debug logging
docker compose exec backend python -c "
from config import LOG_LEVEL
import logging
logging.getLogger().setLevel(logging.DEBUG)
print('Debug logging enabled')
"
```

---

## Security

### Secrets Management

- Never commit `.env` to git
- Use GitHub Secrets for CI/CD
- Rotate JWT_SECRET and passwords regularly
- Use Gmail App Passwords, not account passwords

### Network Security

- Services bind to `127.0.0.1` where possible
- Internal traffic uses Docker networks
- Nginx handles SSL termination
- Rate limiting on auth endpoints

### Compliance Checklist

- [ ] SSL/TLS enabled for all external endpoints
- [ ] Database access restricted to backend only
- [ ] File uploads scanned for malware
- [ ] Audit logging enabled
- [ ] Backups encrypted
- [ ] Rate limiting configured
- [ ] Security headers set
- [ ] Docker non-root user

---

## Performance Tuning

### Docker Resource Limits

```yaml
deploy:
  resources:
    limits:
      cpus: "1.0"
      memory: 1G
    reservations:
      cpus: "0.25"
      memory: 512M
```

### Uvicorn Workers

```bash
# Formula: 2 * CPU cores + 1
# Adjust in Dockerfile CMD
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### MongoDB Performance

```bash
# Enable profiling for slow queries
mongosh --eval 'db.setProfilingLevel(1, 100)'
# Check for slow queries
mongosh --eval 'db.system.profile.find({millis: {$gt: 100}}).pretty()'
```
