# Security — Albus AI Proctoring Platform

> **Version:** 2.0.0 | **Last updated:** 2026-04-25

## Table of Contents

1. [Security Posture](#security-posture)
2. [Authentication](#authentication)
3. [Authorization](#authorization)
4. [Data Protection](#data-protection)
5. [Network Security](#network-security)
6. [Infrastructure Security](#infrastructure-security)
7. [Dependency Management](#dependency-management)
8. [Incident Response](#incident-response)
9. [Security Checklist](#security-checklist)

---

## Security Posture

Albus is designed with a **defense-in-depth** approach, implementing security at every layer:

| Layer | Controls |
|-------|----------|
| **Application** | JWT auth, bcrypt password hashing, rate limiting, input validation |
| **Transport** | HTTPS/WSS, HSTS, security headers |
| **Infrastructure** | Docker non-root users, network isolation, read-only volumes |
| **Monitoring** | Prometheus alerting, Sentry error tracking, audit logging |
| **CI/CD** | Dependency scanning (Safety), SAST (Bandit), container scanning (Trivy) |

## Authentication

### Password Security

| Measure | Implementation |
|---------|---------------|
| Hashing algorithm | bcrypt with auto-generated salt |
| Minimum password length | Enforced via Pydantic validation |
| Password reset | Token-based (1-hour expiry) with email verification |
| OTP authentication | 6-digit code, 5-minute expiry, 5 max attempts, 30s resend cooldown |

### JWT Implementation

| Property | Value |
|----------|-------|
| Algorithm | HS256 (configurable) |
| Issuer | `albus` (validated on decode) |
| Access token expiry | 24 hours |
| Refresh token expiry | 30 days |
| Secret length | Minimum 32 characters (recommended) |
| Claims | `sub` (subject), `role`, `type` (access/refresh), `iss` (issuer), `iat`, `exp` |

### Token Validation Flow

```
Request → Extract Bearer token → decode_token()
  ├─ Invalid signature → 401 Unauthorized
  ├─ Expired token    → 401 Unauthorized ("Token expired")
  ├─ Wrong issuer     → JWTClaimsError
  └─ Valid            → Inject UserPayload into request
```

### Rate Limiting

| Endpoint | Limit | Protection |
|----------|-------|------------|
| Global | 100/hour | Brute force, DoS |
| Login | 5/minute | Credential stuffing |
| OTP request | 3/minute | SMS/email abuse |
| Password reset | 10/minute | Account enumeration |
| Registration | 3/minute | Bot registration |

### CAPTCHA Integration

Optional Turnstile/reCAPTCHA support for:
- Company registration
- Company login
- Other sensitive operations

Configurable via `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY`, `RECAPTCHA_SITE_KEY`, `RECAPTCHA_SECRET_KEY`.

## Authorization

### Role-Based Access Control

| Role | Accessible Resources |
|------|---------------------|
| `albus` | All companies, platform stats, company verification |
| `company` | Own assessments, own questions, own students, own results |
| `student` | Own sessions, own results |

### Scope Enforcement

Authorization is enforced at the **router level** via FastAPI `Depends()`:

```python
@router.post("/exam/submit")
async def submit_exam(payload: SubmitRequest, current_user: StudentAccess = Depends()):
    # current_user ensures valid student JWT
    # Further scoping: can only submit own sessions
```

| Dependency | Role Required | Description |
|------------|--------------|-------------|
| `AlbusAccess` | albus | Super admin operations |
| `CompanyAccess` | company | Company operations |
| `StudentAccess` | student | Student operations |

### Session Management

- Maximum concurrent sessions per user: 10 (configurable)
- Login creates `UserSession` record with device/IP tracking
- Sessions can be revoked individually
- Password reset revokes all sessions

## Data Protection

### In Transit

| Protocol | Configuration |
|----------|--------------|
| HTTPS | TLS 1.2+ (nginx termination) |
| HSTS | `max-age=31536000; includeSubDomains` |
| WebSocket | WSS (via nginx upgrade) |

### At Rest

| Data Store | Protection |
|------------|------------|
| MongoDB | Authentication enabled, network isolation |
| Redis | Password (if configured), network isolation |
| File uploads | Stored on local volume or S3 with bucket policies |
| Logs | Loki with retention policies |

### Security Headers

Every HTTP response includes:

| Header | Value | Purpose |
|--------|-------|---------|
| `X-Content-Type-Options` | `nosniff` | MIME-type sniffing prevention |
| `X-Frame-Options` | `DENY` | Clickjacking protection |
| `X-XSS-Protection` | `1; mode=block` | Cross-site scripting filter |
| `Strict-Transport-Security` | `max-age=31536000` | Force HTTPS |
| `Cache-Control` | `no-store` | Prevent sensitive data caching |

## Network Security

### Architecture

```
Internet
   │
   ▼
┌──────────┐
│  Nginx   │ ← SSL termination, rate limiting, security headers
└────┬─────┘
     │
     ▼
┌──────────┐
│ Backend  │ ← Internal network, no direct internet access
└────┬─────┘
     │
     ▼
┌──────────┐
│ MongoDB  │ ← Bind to internal network, authentication required
└──────────┘
```

### Docker Network Isolation

All services communicate over dedicated Docker networks (`proctoring-network` in dev, `albus-net` in production).

- Backend is the only service that can reach MongoDB, Redis, and Qdrant
- Nginx is the only entry point from outside
- Monitoring services (Prometheus, Grafana) have restricted access

### Secrets Management

| Practice | Implementation |
|----------|---------------|
| `.env` in `.gitignore` | Production secrets never committed |
| GitHub Secrets | CI/CD credentials stored in Actions secrets |
| Docker secrets | For Swarm deployments |
| Regular rotation | JWT_SECRET and passwords rotated periodically |

## Infrastructure Security

### Docker Hardening

| Practice | Implementation |
|----------|---------------|
| Non-root users | `albus` user in backend, `nginx` user in frontend |
| Read-only root FS | Recommended for production |
| Resource limits | CPU/memory constraints in Docker Compose |
| Health checks | All services have health check endpoints |
| Image pinning | Specific version tags (no `latest`) |
| Security scanning | Trivy in CI/CD pipeline |

### Dockerfile Security

```dockerfile
# Non-root user
RUN groupadd -r albus && useradd -r -g albus -d /app -s /sbin/nologin albus
USER albus

# Multi-stage build (no build tools in runtime)
FROM python:3.11-slim AS runtime
COPY --from=builder /root/.local /root/.local

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
```

### Nginx Security

```nginx
# Security headers
add_header X-Frame-Options "DENY" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;

# Deny access to hidden files
location ~ /\. {
    deny all;
    return 404;
}
```

## Dependency Management

### Vulnerability Scanning

| Tool | Scope | Frequency |
|------|-------|-----------|
| Safety | Python dependencies | Every CI run + weekly scheduled |
| Bandit | Python SAST | Every CI run |
| Trivy | Docker images | Weekly scheduled (Monday) |
| npm audit | Node.js dependencies | Weekly scheduled |

### CI/CD Security Workflow

`.github/workflows/security-scan.yml`:
- **Dependency Scan:** `safety check` on all Python packages
- **Container Scan:** `trivy` on built images (HIGH/CRITICAL severity)
- **NPM Audit:** `npm audit` on frontend dependencies

### Handling Vulnerabilities

- **Critical/High:** Block CI, require immediate fix
- **Medium:** Fix within 30 days
- **Low:** Track in backlog
- `continue-on-error: true` for non-blocking scans (informational)

## Incident Response

See the [Incident Response Guide](docs/incident-response-guide.md) and [Operational Runbook](docs/runbook.md) for detailed security incident procedures.

### Key Contacts

| Role | Contact |
|------|---------|
| Security Team | security@example.com |
| DevOps Engineer | devops@example.com |
| Incident Response | ops@example.com |

### Security Incident Severities

| Level | Definition | Response Time |
|-------|------------|--------------|
| P0 | Active data breach or platform-wide compromise | 15 minutes |
| P1 | Credential exposure or access control bypass | 30 minutes |
| P2 | Vulnerability discovered (no active exploit) | 2 hours |
| P3 | Dependency vulnerability, misconfiguration | Next business day |

## Security Checklist

### Pre-Production

- [ ] JWT_SECRET changed from default (min 32 chars, generated via `openssl rand -hex 32`)
- [ ] ALBUS_PASSWORD changed from default
- [ ] MongoDB authentication enabled
- [ ] CORS_ORIGINS configured to specific domains
- [ ] RATE_LIMIT_ENABLED set to true
- [ ] SSL/TLS certificate configured in nginx
- [ ] `.env` file excluded from version control
- [ ] All default credentials changed
- [ ] Non-root users verified in all Docker images
- [ ] Network policies restrict service-to-service traffic

### Ongoing

- [ ] Weekly dependency vulnerability scans
- [ ] Monthly secret rotation (JWT, DB passwords)
- [ ] Quarterly penetration testing
- [ ] Quarterly dependency major version review
- [ ] Continuous monitoring of error rates and anomalies
- [ ] Regular backup restoration testing
- [ ] Review and update incident response procedures
