# Incident Response Guide

Standard operating procedures for responding to production incidents in the Albus AI Proctoring Platform.

---

## 1. Incident Classification

| Severity | Response Time | Definition | Examples |
|----------|---------------|------------|----------|
| **P0** | 15 minutes | Complete service outage or data loss | Backend down, MongoDB unreachable, data corruption |
| **P1** | 30 minutes | Major feature degradation | AI evaluation failing, WebSocket disconnects, high error rate |
| **P2** | 2 hours | Partial degradation | Slow page loads, some users affected, non-critical features down |
| **P3** | Next business day | Minor issues | Cosmetic bugs, documentation errors, non-urgent feature requests |

---

## 2. Incident Response Flow

```
                        ┌─────────────────┐
                        │  Alert Triggered │
                        │  (Grafana/Pager) │
                        └────────┬────────┘
                                 │
                        ┌────────▼────────┐
                        │  Acknowledge    │
                        │  (within 5 min) │
                        └────────┬────────┘
                                 │
                        ┌────────▼────────┐
                        │  Classify       │
                        │  (P0/P1/P2/P3)  │
                        └────────┬────────┘
                                 │
                    ┌────────────┴────────────┐
                    │                         │
              ┌─────▼─────┐           ┌───────▼───────┐
              │  P0 / P1  │           │   P2 / P3     │
              │ (IMMEDIATE│           │ (Sprint queue)│
              │  RESPONSE)│           └───────┬───────┘
              └─────┬─────┘                   │
                    │                  ┌──────▼──────┐
              ┌─────▼─────┐            │ Log issue   │
              │ Mitigate   │            │ in tracker  │
              │ or rollback│            └──────┬──────┘
              └─────┬─────┘                   │
                    │                  ┌──────▼──────┐
              ┌─────▼─────┐            │ Assign to   │
              │ Resolve    │            │ sprint      │
              └─────┬─────┘            └─────────────┘
                    │
              ┌─────▼─────┐
              │ Postmortem │
              │ (within 5  │
              │  business  │
              │  days)     │
              └───────────┘
```

---

## 3. Communication

### During Incident

1. **Acknowledge** the alert within the response time
2. **Classify** severity and announce in `#incidents` Slack channel
3. **Post updates** every 30 minutes (P0) or 60 minutes (P1) in the incident thread
4. **Declare** when mitigated/resolved
5. **Update** status page (if public-facing)

### Template: Incident Update

```
🔴 Incident Update — [INCIDENT-123]

Severity: P0
Service: Backend API
Status: Investigating / Mitigating / Resolved / Monitoring

Impact: [describe user-visible impact]
Action: [what we're doing]
ETA: [expected resolution time, if known]

Next update: [time]
```

---

## 4. Response Runbooks

### RB-IR-01: Complete Backend Outage

**Symptoms:** 503s on all endpoints, `/health` returns non-200

**Steps:**
1. Check Docker: `docker ps | grep backend` — is container running?
2. Check logs: `docker logs --tail=100 albus-backend-1`
3. Check resource usage: `docker stats albus-backend-1`
4. If OOM: increase `--memory` limit in docker-compose
5. If MongoDB connection error: verify MongoDB is up: `docker ps | grep mongo`
6. If code error: rollback to previous image tag
7. Restart: `docker compose restart backend`
8. Verify health: `curl -f http://localhost:8000/health`

### RB-IR-02: Database Failure

**Symptoms:** Backend logs show `MongoError`, `/health` returns unhealthy

**Steps:**
1. Check MongoDB: `docker exec albus-mongo-1 mongosh --eval "db.adminCommand('ping')"`
2. Check disk: `docker exec albus-mongo-1 df -h /data/db`
3. If disk full: extend volume or prune old backups
4. If MongoDB crashed: `docker compose restart mongo`
5. Check replication lag (if replica set): `rs.status()`
6. Restore from backup if data corruption: see backup.sh
7. Verify: `curl -f http://localhost:8000/health`

### RB-IR-03: AI Evaluation Failures

**Symptoms:** Exam submission returns errors, evaluations stuck in "pending"

**Steps:**
1. Check OpenRouter API key: `echo $OPENROUTER_API_KEY | wc -c`
2. Check OpenRouter status: https://status.openrouter.ai
3. Check rate limits: `docker logs albus-backend-1 | grep "429\|rate limit"`
4. If quota exceeded: top up OpenRouter credits
5. If provider down: switch `EVALUATION_PROVIDER` in .env to alternative
6. Retry failed evaluations: `docker exec albus-backend-1 python -m scripts.retry_evaluations`

### RB-IR-04: WebSocket Issues

**Symptoms:** Students disconnected from exams, proctoring not working

**Steps:**
1. Check WS connections: `docker logs albus-backend-1 | grep "WS connected\|WS disconnected"`
2. Check nginx/proxy WebSocket support (upgrade headers)
3. Verify Redis pub/sub if using multi-instance deployment
4. Restart backend: `docker compose restart backend`
5. Verify: open browser dev tools, confirm WS connection on exam start

### RB-IR-05: High Latency

**Symptoms:** API response times > 2s P99

**Steps:**
1. Check current latency: `curl -w '%{time_total}' -o /dev/null -s https://albus.example.com/health`
2. Check Grafana dashboard for bottleneck (DB, AI, or app code)
3. Check CPU/memory: `docker stats`
4. Check MongoDB slow queries: `docker logs albus-mongo-1 | grep "slow query"`
5. If DB bottleneck: review indexes, add `.explain()` to slow queries
6. If code bottleneck: enable profiling, review Sentry traces
7. Scale horizontally: increase backend replica count

---

## 5. Postmortem Process

After every P0 or P1 incident, conduct a postmortem within 5 business days.

### Template

```markdown
# Postmortem: [INCIDENT-123]

Date: YYYY-MM-DD
Severity: P0/P1
Duration: HH:MM
Impact: [users affected, features down, data loss]

## Timeline
- HH:MM — Alert triggered
- HH:MM — Engineer acknowledged
- HH:MM — Root cause identified
- HH:MM — Mitigation applied
- HH:MM — Service restored

## Root Cause
[What caused the incident]

## Contributing Factors
[What made it worse or delayed response]

## Action Items
- [ ] [Action] — Owner — Due date
- [ ] [Action] — Owner — Due date

## Lessons Learned
[What went well, what could be improved]
```

---

## 6. Escalation Contacts

| Role | Contact | Backup |
|------|---------|--------|
| Primary On-Call | @yash249114 | N/A |
| DevOps | @yash249114 | N/A |
| Backend Engineer | @yash249114 | N/A |
| Database Admin | @yash249114 | N/A |
| Security Officer | @yash249114 | N/A |
| Management | @yash249114 | N/A |
