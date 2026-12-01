# Production Deployment Checklist

Use this checklist before deploying Albus to production. Verify every item before going live.

---

## 1. Infrastructure

- [ ] **Domain** — DNS A/AAAA records point to production VPS/load balancer IP
- [ ] **SSL/TLS** — Valid certificate provisioned (Let's Encrypt / commercial CA)
- [ ] **Firewall** — Only ports 80, 443 (public), 22 (admin) are open
- [ ] **Resource sizing** — VPS meets minimum: 4 CPU, 8 GB RAM, 50 GB SSD
- [ ] **Docker** — Docker Engine 24+ and Docker Compose v2 installed
- [ ] **Docker** — Docker daemon configured with `log-driver: json-file`, max-size 10m, max-file 3
- [ ] **GitHub Secrets** — `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `SENTRY_DSN`, `LANGFUSE_*`, `SLACK_WEBHOOK`, `SMTP_*` configured in repo secrets
- [ ] **CI/CD** — GitHub Actions has `contents: read` and `packages: write` permissions
- [ ] **Container registry** — `ghcr.io` accessible from production VPS (or mirror configured)

## 2. Environment Configuration (`backend/.env`)

- [ ] `MONGO_URI` — MongoDB connection string with credentials
- [ ] `DATABASE_NAME` — Production database name (e.g., `ai_proctoring_prod`)
- [ ] `REDIS_URL` — Redis connection string
- [ ] `JWT_SECRET` — Strong random secret (64+ characters)
- [ ] `ENCRYPTION_KEY` — Fernet key for sensitive data encryption
- [ ] `OPENROUTER_API_KEY` — Valid API key with sufficient credits
- [ ] `SENTRY_DSN` — Sentry project DSN (if using Sentry)
- [ ] `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` — Langfuse credentials (if using)
- [ ] `OTEL_EXPORTER_OTLP_ENDPOINT` — OTLP collector endpoint
- [ ] `CORS_ORIGINS` — Comma-separated list of allowed origins (e.g., `https://albus.example.com`)
- [ ] `ALBUS_EMAIL` / `ALBUS_PASSWORD` — Super admin credentials
- [ ] `SMTP_*` — SMTP server config for email notifications
- [ ] `ENVIRONMENT` — Set to `production`
- [ ] `RELEASE_VERSION` — Current version (e.g., `2.0.0`)
- [ ] `DEBUG` — Set to `False`

## 3. Docker Images

- [ ] Backend image built and pushed to `ghcr.io/yash249114/ai-proctoring-platform/backend:v2.0.0`
- [ ] Frontend image built and pushed to `ghcr.io/yash249114/ai-proctoring-platform/frontend:v2.0.0`
- [ ] Image tags verified: `docker pull ghcr.io/.../backend:v2.0.0 && docker run --rm -it <image> python -c "import app; print('OK')"`
- [ ] No `:latest` tags used in `docker-compose.prod.yml` — always pin to versioned tags
- [ ] `IMAGE_TAG` environment variable set correctly in deployment

## 4. Database

- [ ] MongoDB 7 running with authentication enabled
- [ ] MongoDB user created with `readWrite` role on the production database
- [ ] MongoDB replication (replica set) configured for HA (optional but recommended)
- [ ] Redis 7 running with `requirepass` set
- [ ] Initial schema migration completed (admin user seeded)
- [ ] Database indexes verified (check application logs at startup)

## 5. Secrets & Security

- [ ] `.env` file NOT committed to git (verify `.gitignore` includes `.env`)
- [ ] JWT secret rotated from defaults
- [ ] Encryption key generated and stored securely
- [ ] CORS origins limited to actual frontend domains
- [ ] Rate limits configured appropriately for production traffic
- [ ] HTTPS enforced at nginx/reverse proxy level
- [ ] `HSTS` header set (`max-age=31536000; includeSubDomains`)
- [ ] Content Security Policy header verified
- [ ] Security scanning (bandit, safety, trivy) passes — check last CI run

## 6. Observability

- [ ] OTEL Collector running and receiving traces
- [ ] Prometheus scraping all targets (backend, otel-collector, mongo-exporter, node-exporter)
- [ ] Grafana dashboards loading with data
- [ ] Loki receiving logs from Docker json-file driver
- [ ] Sentry errors appearing in Sentry dashboard
- [ ] Grafana alert rules configured and firing correctly
- [ ] At least one test alert sent and received (email/Slack/PagerDuty)

## 7. Monitoring

- [ ] Uptime monitoring configured (Pingdom / UptimeRobot / custom)
- [ ] Grafana alerts for: HTTP error rate > 5%, P99 latency > 2s, disk > 85%
- [ ] MongoDB replication lag alert (if replica set)
- [ ] Prometheus recording rules configured
- [ ] Dashboard access restricted (Grafana auth enabled)

## 8. Backup

- [ ] `scripts/backup.sh` configured with correct `MONGO_HOST`, `MONGO_USER`, `MONGO_PASS`
- [ ] Backup directory exists and is writable
- [ ] Cron job installed: `0 2 * * * /opt/albus/scripts/backup.sh`
- [ ] S3 bucket configured (if using cloud backups)
- [ ] Restore tested: `mongorestore --gzip < backup/2026-04-25/`
- [ ] Backup monitoring: Prometheus pushgateway metric `backup_last_success_timestamp`

## 9. Load Balancing & Scaling

- [ ] Health check endpoint (`/health`) passes on all backend instances
- [ ] Session affinity NOT required (stateless JWT auth)
- [ ] Backend can scale horizontally (verify with 2+ replicas)
- [ ] Rate limiter uses Redis backend (shared state across replicas)
- [ ] WebSocket connections sticky to instance (or use Redis pub/sub)

## 10. Final Verification

- [ ] `POST /api/v1/auth/company/register` returns 200
- [ ] `POST /api/v1/auth/company/login` returns JWT token
- [ ] `GET /` returns `{"status": "running", "version": "2.0.0"}`
- [ ] `GET /health` returns `{"status": "healthy"}`
- [ ] `GET /metrics` returns Prometheus-formatted metrics
- [ ] Frontend loads in browser without console errors
- [ ] WebSocket connection established on exam start
- [ ] Exam can be started, submitted, and evaluated end-to-end
- [ ] All 132 tests pass: `cd backend && python -m pytest tests/ -q`
