# Maintenance Guide

Routine maintenance procedures for the Albus AI Proctoring Platform.

---

## 1. Daily Operations

### Health Check
```bash
# Quick health check
curl -f https://albus.example.com/health

# Check Docker service status
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Check disk usage
df -h /var/lib/docker
```

### Review Logs
```bash
# Backend logs (last 50 lines, follow mode)
docker logs --tail=50 -f albus-backend-1

# Check for errors
docker logs albus-backend-1 | grep -i "error\|exception\|traceback"

# Check rate limit hits
docker logs albus-backend-1 | grep "429\|rate limit"
```

---

## 2. Weekly Tasks

### Database Index Review
```bash
# Connect to MongoDB and review index usage
docker exec -it albus-mongo-1 mongosh ai_proctoring_prod
db.examsessions.aggregate([{ $indexStats: {} }])
db.assessments.aggregate([{ $indexStats: {} }])
```

### Backup Verification
```bash
# Verify latest backup exists and is valid
ls -la /opt/albus/backups/latest/
mongorestore --dry-run --gzip /opt/albus/backups/latest/
```

### Grafana Dashboard Review
- Check all dashboards for data gaps
- Verify alert rules are firing correctly
- Review dashboard usage (remove unused dashboards)

### Dependency Updates
```bash
# Check for outdated Python packages
cd backend && pip list --outdated

# Check for npm vulnerabilities (if applicable)
cd frontend && npm audit
```

---

## 3. Monthly Tasks

### Certificate Renewal
```bash
# Check SSL certificate expiry
openssl s_client -connect albus.example.com:443 -servername albus.example.com </dev/null 2>/dev/null | openssl x509 -noout -dates

# Renew if < 30 days remaining (Let's Encrypt)
certbot renew --dry-run
```

### Security Audit
```bash
# Run security scanners
cd backend && bandit -r . -f json -o bandit-report.json
cd backend && safety check --full-report

# Review and update security policy
```

### Log Rotation Verification
```bash
# Check Docker log sizes
docker system df

# Verify log rotation is working (check /var/lib/docker/containers/*/*.log)
ls -lh /var/lib/docker/containers/*/*.log 2>/dev/null
```

### Resource Usage Review
```bash
# Check resource trends
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"

# Monitor over time (basic)
for i in {1..5}; do
  date
  docker stats --no-stream --format "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | tail -n +1
  sleep 10
done
```

---

## 4. Quarterly Tasks

### Full Disaster Recovery Drill
1. Spin up a staging environment from latest backup
2. Verify all services start correctly
3. Run the full test suite
4. Perform E2E smoke tests
5. Document any issues found
6. Update recovery time objective (RTO) and recovery point objective (RPO)

### Version Upgrade Review
- Review deprecation notices in dependencies
- Plan major version upgrades (Python, MongoDB, Redis)
- Update `requirements.txt` with latest compatible versions
- Run full test suite after upgrades

### Capacity Planning
```bash
# Analyze growth trends
# MongoDB data size
docker exec albus-mongo-1 mongosh --eval "db.stats()" | grep "dataSize"

# Log volume
du -sh /var/lib/docker/containers/*/*.log 2>/dev/null | sort -rh | head -5

# Review Prometheus metrics for growth patterns
```

### Documentation Review
- Verify deployment guide reflects current setup
- Update runbook with any new incident patterns
- Review and update escalation contacts
- Verify all checklists are still accurate

---

## 5. Emergency Procedures

### Immediate Rollback
```bash
# Rollback backend to previous version
export PREVIOUS_TAG=v1.0.0  # or use git sha
docker compose -f docker-compose.prod.yml up -d backend:${PREVIOUS_TAG}

# Verify
curl -f https://albus.example.com/health
```

### Database Restore
```bash
# Stop backend
docker compose -f docker-compose.prod.yml stop backend

# Restore from backup
mongorestore --gzip --drop \
  --host $MONGO_HOST \
  --port $MONGO_PORT \
  --username $MONGO_USER \
  --password $MONGO_PASS \
  --authenticationDatabase admin \
  --db $DATABASE_NAME \
  /opt/albus/backups/latest/

# Restart backend
docker compose -f docker-compose.prod.yml start backend
```

### Server Reboot
```bash
# Graceful shutdown
docker compose -f docker-compose.prod.yml down --timeout 60
sudo reboot

# After reboot
docker compose -f docker-compose.prod.yml up -d
./scripts/backup.sh  # Force backup after reboot
```

---

## 6. Monitoring Maintenance

### Grafana
```bash
# Backup Grafana configuration
docker exec albus-grafana-1 tar czf /tmp/grafana-backup.tar.gz /etc/grafana/

# Restart Grafana
docker compose -f docker-compose.prod.yml restart grafana
```

### Prometheus
```bash
# Check Prometheus targets
curl http://localhost:9090/api/v1/targets | python -m json.tool

# Trigger configuration reload
curl -X POST http://localhost:9090/-/reload
```

### Loki
```bash
# Check Loki readiness
curl http://localhost:3100/ready

# Query recent logs
curl -G -s "http://localhost:3100/loki/api/v1/query_range" \
  --data-urlencode 'query={job="docker"}' \
  --data-urlencode 'limit=10' | python -m json.tool
```

---

## 7. Contact Information

| Service | Contact |
|---------|---------|
| MongoDB Support | MongoDB Atlas support portal |
| OpenRouter / AI | OpenRouter Discord / email |
| GitHub Actions | GitHub Support |
| Docker / GHCR | Docker Hub support |
| Cloud Provider | Cloud provider support portal |

---

## 8. Maintenance Windows

| Type | Window | Expected Downtime |
|------|--------|-------------------|
| Regular updates | Wed 02:00–04:00 UTC | 5 minutes (rolling) |
| Database migration | Sat 03:00–05:00 UTC | 15 minutes |
| Major upgrade | Scheduled 2 weeks in advance | 1–4 hours |
| Emergency | Immediate | As needed |

All maintenance windows should be announced in `#maintenance` Slack channel at least 24 hours in advance (except emergencies).
