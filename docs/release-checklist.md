# Release Checklist — Albus v2.0.0

Use this checklist when cutting a new release. Perform steps in order.

---

## Pre-Release

- [ ] All feature branches merged to `main`
- [ ] `CHANGELOG.md` updated with all notable changes
- [ ] `VERSION` file updated to the new version number
- [ ] Version bumped in:
  - [ ] `backend/app/config.py` — `APP_VERSION`
  - [ ] `backend/main.py` — FastAPI `version` parameter and root endpoint
- [ ] `backend/.env.example` updated with any new config variables
- [ ] Security scan (bandit) passes: `cd backend && bandit -r . -q`
- [ ] Dependency scan (safety) reviewed: `cd backend && safety check`
- [ ] All 132 tests pass: `cd backend && python -m pytest tests/ -q`
- [ ] Test coverage reviewed: `cd backend && python -m pytest tests/ --cov=.`
- [ ] No flaky tests identified (run full suite 3x)
- [ ] Docker images build successfully:
  - [ ] `docker build -t albus-backend backend/`
  - [ ] `docker build -t albus-frontend frontend/`
- [ ] `docker-compose.yml` (dev) starts without errors
- [ ] `docker-compose.prod.yml` syntax valid: `docker compose -f docker-compose.prod.yml config`

## Release

- [ ] Git tag created: `git tag -a v2.0.0 -m "Albus v2.0.0 — AI Proctored Assessment Platform"`
- [ ] Tag pushed: `git push origin v2.0.0`
- [ ] GitHub Release created with release notes from `docs/release-notes-v2.0.md`
- [ ] Docker images built and pushed by CI/CD:
  - [ ] `ghcr.io/yash249114/ai-proctoring-platform/backend:v2.0.0`
  - [ ] `ghcr.io/yash249114/ai-proctoring-platform/frontend:v2.0.0`
- [ ] Image digest verified in GitHub Packages

## Deploy: Staging

- [ ] `IMAGE_TAG=v2.0.0` deployed to staging environment
- [ ] Health check passes: `curl -f https://staging.albus.example.com/health`
- [ ] Smoke tests pass on staging:
  - [ ] Register company, login, create assessment, start exam, submit
  - [ ] WebSocket connects and heartbeat works
  - [ ] Metrics endpoint returns data
  - [ ] Grafana dashboards show new data
- [ ] Rollback tested: `docker compose up -d backend:previous-tag`

## Deploy: Production

- [ ] Production deploy triggered (GitHub Actions on tag push)
- [ ] Health check passes: `curl -f https://albus.example.com/health`
- [ ] Canary verification (if using blue-green):
  - [ ] 10% traffic routed to new version
  - [ ] Error rate < 1% for 15 minutes
  - [ ] P99 latency < 500ms
- [ ] Full rollout completed
- [ ] All production smoke tests pass (same as staging)
- [ ] Monitors green:
  - [ ] Grafana dashboard shows no anomalies
  - [ ] Sentry error rate normal
  - [ ] Prometheus alerting silence lifted
  - [ ] Service-level objectives (SLOs) met

## Post-Release

- [ ] Release notes published to internal wiki / Slack
- [ ] On-call engineer notified of new deployment
- [ ] Backup verified: `ls -la /opt/albus/backups/` shows today's backup
- [ ] Monitoring thresholds reviewed against baseline
- [ ] Release branch (if any) merged back to `main`
- [ ] `CHANGELOG.md` prepared for next version (`## [Unreleased]`)
- [ ] Version bumped in `backend/app/config.py` to next development version (e.g., `2.1.0-dev`)

## Rollback Plan

If production issues are detected during rollout:

1. **Immediate**: `docker compose up -d backend:previous-tag` (or use deploy script with previous IMAGE_TAG)
2. **Verify**: Check health endpoint and error rate
3. **Root cause**: Investigate and document in GitHub issue
4. **Fix**: Create hotfix branch, follow same release process
5. **Communicate**: Update status page, notify stakeholders

## Contacts

| Role | Contact |
|------|---------|
| Release Manager | @yash249114 |
| DevOps Lead | @yash249114 |
| QA Lead | @yash249114 |
| On-Call Engineer | See PagerDuty schedule |
