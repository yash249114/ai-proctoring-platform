# Albus Platform — Operational Runbook

> **See also:** [Incident Response Guide](./incident-response-guide.md) for detailed response procedures, escalation contacts, and postmortem templates.

## Component Architecture

```
                         ┌──────────┐
                         │  Client   │
                         │ (Browser) │
                         └────┬─────┘
                              │ HTTPS / WSS
                         ┌────▼─────┐
                         │  Nginx   │
                         │ (Reverse │
                         │  Proxy)  │
                         └────┬─────┘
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
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
   ┌────▼────┐         ┌─────▼─────┐         ┌──────▼──────┐
   │  MongoDB │         │   Redis   │         │    Qdrant   │
   │  :27017  │         │  :6379    │         │   :6333     │
   └──────────┘         └───────────┘         └─────────────┘

   ┌─────────────────────────────────────────────────────────┐
   │                    Monitoring Stack                      │
   │  OTEL Collector (:4317/:4318) → Prometheus (:9090)       │
   │                              → Loki (:3100)               │
   │                                     → Grafana (:3001)    │
   │  mongo-exporter (:9216)    node-exporter (:9100)         │
   └─────────────────────────────────────────────────────────┘
```

---

## Incident Response

### Severity Levels

| Level | Description | Response Time |
|-------|-------------|---------------|
| P0 | Platform down for all users | 15 min |
| P1 | Feature degraded for many users | 30 min |
| P2 | Isolated issue / non-critical | 2 hours |
| P3 | Minor / cosmetic | Next business day |

---

## Runbooks

### RB-P0-01: Backend Service Down

**Symptoms:** 502 Bad Gateway, healthcheck fails, all users affected

**Steps:**

1. **Check service status**
   ```bash
   docker compose -f docker-compose.prod.yml ps
   ```

2. **Check logs**
   ```bash
   docker compose -f docker-compose.prod.yml logs --tail=100 backend
   ```

3. **Check dependencies**
   ```bash
   docker compose -f docker-compose.prod.yml ps mongo redis
   ```

4. **Restart service**
   ```bash
   docker compose -f docker-compose.prod.yml restart backend
   ```

5. **If restart fails, rollback**
   ```bash
   export IMAGE_TAG=<previous-tag>
   docker compose -f docker-compose.prod.yml up -d backend
   ```

### RB-P0-02: MongoDB Down

**Symptoms:** Authentication failures, blank pages, 500 errors

**Steps:**

1. **Check MongoDB status**
   ```bash
   docker compose -f docker-compose.prod.yml logs --tail=50 mongo
   ```

2. **Check disk space**
   ```bash
   docker compose -f docker-compose.prod.yml exec mongo df -h /data/db
   ```

3. **Restart MongoDB**
   ```bash
   docker compose -f docker-compose.prod.yml restart mongo
   ```

4. **Verify data integrity**
   ```bash
   docker compose -f docker-compose.prod.yml exec mongo mongosh --eval 'db.adminCommand("ping")'
   docker compose -f docker-compose.prod.yml exec mongo mongosh --eval 'db.stats()'
   ```

5. **If corrupted, restore from backup**
   ```bash
   docker compose -f docker-compose.prod.yml stop backend
   mongorestore --gzip --drop \
     --host localhost --port 27017 \
     --username $MONGO_USER --password $MONGO_PASS \
     --authenticationDatabase admin \
     --db ai_proctoring_prod \
     /opt/albus/backups/latest/
   docker compose -f docker-compose.prod.yml start backend
   ```

### RB-P0-03: AI Evaluation Failures

**Symptoms:** "Evaluation failed" errors, empty scores, degraded results

**Steps:**

1. **Check OpenRouter status**
   ```bash
   curl -I https://openrouter.ai/api/v1
   ```
   or visit https://status.openrouter.ai

2. **Check API key validity**
   ```bash
   docker compose -f docker-compose.prod.yml exec backend python -c "
   from config import OPENROUTER_API_KEY
   print(f'API Key configured: {bool(OPENROUTER_API_KEY)}')
   "
   ```

3. **Check rate limits**
   - Monitor OpenRouter dashboard
   - Check `evaluations_total` metric in Prometheus

4. **Fallback to backup model**
   - Update `OPENROUTER_MODEL` in `.env`
   - Restart backend: `docker compose -f docker-compose.prod.yml restart backend`

### RB-P1-01: High Latency (> 2s p99)

**Symptoms:** Slow page loads, WebSocket disconnections, timeouts

**Steps:**

1. **Identify bottleneck via monitoring**
   - Check Grafana: HTTP Latency p99 panel
   - Check Sentry for slow transactions
   - Identify slow endpoints: `docker compose -f docker-compose.prod.yml logs backend | grep "slow\|timeout\|5xx"`

2. **Check database performance**
   ```bash
   docker compose -f docker-compose.prod.yml exec mongo mongosh --eval 'db.currentOp({secs_running: {$gt: 5}})'
   ```

3. **Check Redis cache hit ratio**
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli INFO stats | grep hits
   ```

4. **Scale horizontally**
   Update `deploy.replicas` in `docker-compose.prod.yml` and apply:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --scale backend=5 backend
   ```

5. **Clear Redis cache**
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli FLUSHALL
   ```

### RB-P1-02: Disk Space Running Low

**Symptoms:** Monitoring alerts, service crashes

**Steps:**

1. **Check disk usage**
   ```bash
   docker system df
   df -h /var/lib/docker
   du -sh /opt/albus/backups/
   ```

2. **Clean Docker artifacts**
   ```bash
   docker system prune -af --volumes
   ```

3. **Rotate logs**
   ```bash
   truncate -s 0 /var/lib/docker/containers/*/*.log
   ```

4. **Clean old backups**
   ```bash
   find /opt/albus/backups/ -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec rm -rf {} \;
   ```

5. **Increase retention if needed**
   - Update `max-size` and `max-file` in docker-compose logging config
   - Reduce Prometheus retention: `--storage.tsdb.retention.time=15d`

### RB-P1-03: WebSocket Disconnections

**Symptoms:** Students disconnected mid-exam, proctoring events not received

**Steps:**

1. **Check connection count**
   ```bash
   docker compose -f docker-compose.prod.yml logs backend | grep "WS connected\|WS disconnected" | tail -20
   ```

2. **Check WebSocket errors**
   ```bash
   docker compose -f docker-compose.prod.yml logs backend | grep "WS error\|WebSocket"
   ```

3. **Check nginx WebSocket proxy headers**
   Verify nginx config includes:
   ```nginx
   proxy_set_header Upgrade $http_upgrade;
   proxy_set_header Connection "upgrade";
   ```

4. **Check Redis pub/sub** (if multi-replica)
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli PUBSUB CHANNELS
   ```

5. **Restart backend**
   ```bash
   docker compose -f docker-compose.prod.yml restart backend
   ```

### RB-P1-04: Redis Down

**Symptoms:** Rate limiting errors, cache misses, slow responses

**Steps:**

1. **Check Redis status**
   ```bash
   docker compose -f docker-compose.prod.yml logs --tail=20 redis
   ```

2. **Check memory usage**
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli INFO memory | grep used_memory_human
   ```

3. **Restart Redis**
   ```bash
   docker compose -f docker-compose.prod.yml restart redis
   ```

4. **Verify connectivity**
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli PING
   ```

### RB-P2-01: Deployment Rollback

**Trigger:** Failed healthcheck after deployment

**Steps:**

1. **Rollback via deploy script**
   ```bash
   export IMAGE_TAG=<previous-tag>
   docker compose -f docker-compose.prod.yml up -d backend frontend
   ```

2. **Verify rollback**
   ```bash
   curl -f https://albus.example.com/health
   docker compose -f docker-compose.prod.yml logs --tail=20 backend
   ```

3. **Monitor for stability**
   - Check Grafana dashboard for 5 minutes
   - Verify error rate returns to baseline

### RB-P2-02: Rate Limiting Issues

**Symptoms:** Legitimate users receiving 429 Too Many Requests

**Steps:**

1. **Check rate limit logs**
   ```bash
   docker compose -f docker-compose.prod.yml logs backend | grep "429\|rate limit\|slowapi"
   ```

2. **Adjust rate limits**
   Update `RATE_LIMIT_*` environment variables in `.env`:
   ```
   RATE_LIMIT_DEFAULT=200/minute
   RATE_LIMIT_SENSITIVE=30/minute
   ```

3. **Restart backend**
   ```bash
   docker compose -f docker-compose.prod.yml restart backend
   ```

---

## Monitoring & Alerts

### Key Metrics

| Metric | Good | Warning | Critical |
|--------|------|---------|----------|
| HTTP error rate | < 1% | 1-5% | > 5% |
| P99 latency | < 500ms | 500ms-2s | > 2s |
| Active exam sessions | — | — | > 1000 |
| DB connection pool | < 80% | 80-90% | > 90% |
| Disk usage | < 70% | 70-85% | > 85% |
| CPU usage | < 60% | 60-80% | > 80% |
| Memory usage | < 70% | 70-85% | > 85% |
| WebSocket connections | — | > 500 | > 1000 |
| AI evaluation success rate | > 95% | 90-95% | < 90% |

### Dashboard Access

| Environment | URL |
|-------------|-----|
| Production Grafana | http://localhost:3001 (or via reverse proxy) |

Default credentials: `admin` / `password` (change immediately in production)

### Alert Channels

1. **Email** — `ops@example.com`
2. **Slack** — `#albus-alerts` webhook
3. **PagerDuty** — Critical (P0) alerts

### Prometheus Alert Rules (configure in Grafana)

```yaml
# High error rate
- alert: HighErrorRate
  expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
  for: 5m
  severity: critical

# High latency
- alert: HighLatency
  expr: histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m])) > 2
  for: 5m
  severity: warning

# Service down
- alert: ServiceDown
  expr: up{job="backend"} == 0
  for: 1m
  severity: critical
```

---

## Backup & Recovery

### Schedule

| Backup | Frequency | Retention | Location |
|--------|-----------|-----------|----------|
| MongoDB full | Daily 02:00 UTC | 7 days | Local volume |
| MongoDB full | Daily 02:00 UTC | 30 days | S3 bucket |
| Config files | On deploy | 90 days | Git |
| Docker images | On build | indefinite | GHCR |

### Backup Verification

```bash
# List backups
ls -la /opt/albus/backups/

# Verify a backup is valid
mongorestore --dry-run --gzip /opt/albus/backups/2026-04-25/

# Test full restore
mongorestore --gzip --drop \
  --host localhost --port 27017 \
  --db test_restore \
  /opt/albus/backups/2026-04-25/
```

### Testing Recovery Monthly

1. Restore backup to staging environment
2. Run smoke tests
3. Verify data integrity

---

## Maintenance

### Weekly

- Review error logs in Grafana/Loki
- Check disk usage
- Verify backup completion
- Review active exam sessions and proctor violations

### Monthly

- Update dependencies: `pip list --outdated`
- Run safety check: `safety check`
- Rotate secrets (JWT, DB passwords)
- Review performance metrics and capacity trends
- Test disaster recovery (staging restore)
- Review Grafana dashboard usage

### Quarterly

- Penetration testing
- Full security audit (bandit + safety + trivy)
- Capacity planning
- Review and update documentation
- Certificate renewal check (Let's Encrypt: 90-day certs)
- Dependency major version upgrades planning

---

## Quick Reference

### Common Commands

```bash
# View all services
docker compose -f docker-compose.prod.yml ps

# Check backend logs
docker compose -f docker-compose.prod.yml logs --tail=100 -f backend

# Restart a service
docker compose -f docker-compose.prod.yml restart <service>

# Full restart (no data loss)
docker compose -f docker-compose.prod.yml down --timeout 60
docker compose -f docker-compose.prod.yml up -d

# Update to new version
export IMAGE_TAG=v2.0.0
docker compose -f docker-compose.prod.yml up -d backend frontend

# Check resource usage
docker stats

# MongoDB shell
docker compose -f docker-compose.prod.yml exec mongo mongosh ai_proctoring_prod

# Redis CLI
docker compose -f docker-compose.prod.yml exec redis redis-cli

# Run backup manually
./scripts/backup.sh
```

### Important Paths

| Item | Path |
|------|------|
| Production Compose | `docker-compose.prod.yml` |
| Backend code | `backend/` |
| Config | `backend/.env` |
| Backups | `/opt/albus/backups/` |
| OTEL config | `config/otel-collector.yml` |
| Prometheus config | `config/prometheus.yml` |
| Grafana dashboards | `config/grafana/dashboards/` |
| Scripts | `scripts/` |
| Documentation | `docs/` |
| Uploads (webcam) | `uploads/webcam/` |

---

## Contact

| Role | Contact |
|------|---------|
| DevOps Engineer | devops@example.com |
| Security Team | security@example.com |
| Incident Response | ops@example.com |
