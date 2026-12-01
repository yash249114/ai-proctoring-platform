# Albus 2.0 API Reference

**Base URL:** `http://localhost:8000`

---

## Authentication

All protected endpoints require a Bearer token in the `Authorization` header:
```
Authorization: Bearer <access_token>
```

### Roles
| Role | Description |
|------|-------------|
| `albus` | Super admin (full access) |
| `company` | Employer account |
| `student` | Candidate |

---

## Public Endpoints

### Root

**GET /** — Application status.

### Health

**GET /health** — Health check.

---

## Admin Portal (`/admin/...`)

*Not linked from public navigation.*

### POST /admin/login
Admin login (separate from public auth).

**Body:**
```json
{
  "email": "admin@example.com",
  "password": "secret",
  "captcha_token": "optional"
}
```

**Response:**
```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "role": "albus"
}
```

### GET /admin/portal
Admin dashboard — company/student stats + recent activity.

*Requires: albus role*

---

## Legacy Admin

### POST /albus/login
Legacy admin login.

### GET /albus/companies
List all companies. *Requires: albus*

### POST /albus/companies/{company_id}/verify
Verify a company. *Requires: albus*

### GET /albus/stats
Platform statistics. *Requires: albus*

---

## Authentication (`/api/v1/auth/...`)

### POST /api/v1/auth/company/register
Register a new company account.

**Body:**
```json
{
  "company_name": "Acme Corp",
  "email": "admin@acme.com",
  "password": "secure_password",
  "terms_accepted": true,
  "captcha_token": null
}
```

### POST /api/v1/auth/company/login
Company login with email + password.

**Body:**
```json
{
  "email": "admin@acme.com",
  "password": "secure_password",
  "captcha_token": null,
  "remember_me": false
}
```

### POST /api/v1/auth/company/otp-request
Request an OTP for login.

**Body:**
```json
{
  "email": "admin@acme.com",
  "purpose": "login",
  "captcha_token": null
}
```

### POST /api/v1/auth/company/otp-verify
Verify OTP and log in.

**Body:**
```json
{
  "email": "admin@acme.com",
  "otp_code": "123456",
  "purpose": "login",
  "remember_me": false
}
```

### POST /api/v1/auth/company/forgot-password
Send password reset link.

**Body:**
```json
{
  "email": "admin@acme.com",
  "captcha_token": null
}
```

### POST /api/v1/auth/company/reset-password
Reset password with token.

**Body:**
```json
{
  "email": "admin@acme.com",
  "token": "reset-token-from-email",
  "new_password": "new_secure_password"
}
```

### POST /api/v1/auth/student/login
Student login.

**Body:**
```json
{
  "username": "student1",
  "password": "secret",
  "captcha_token": null,
  "remember_me": false
}
```

---

## Company Profile (`/api/v1/company/...`)

*Requires: company role*

### GET /api/v1/company/me
Get company profile.

### GET /api/v1/company/sessions
List active sessions.

### POST /api/v1/company/sessions/{session_id}/revoke
Revoke a session.

### GET /api/v1/company/login-history
View login history (last 50 entries).

---

## Assessments (`/api/v1/assessments/...`)

*Requires: company role*

### POST /api/v1/assessments/create
Create assessment.

### GET /api/v1/assessments/{assessment_id}
Get assessment details.

### PUT /api/v1/assessments/{assessment_id}
Update assessment.

### DELETE /api/v1/assessments/{assessment_id}
Delete assessment.

### POST /api/v1/assessments/{assessment_id}/send
Send assessment to students.

---

## Questions (`/api/v1/questions/...`)

*Requires: company role*

### POST /api/v1/questions/create
Create question.

### GET /api/v1/questions/{question_id}
Get question.

### PUT /api/v1/questions/{question_id}
Update question.

### DELETE /api/v1/questions/{question_id}
Delete question.

### GET /api/v1/company/questions
List company questions.

### GET /api/v1/company/assessments
List company assessments.

---

## Exam (`/api/v1/exam/...`)

### POST /api/v1/exam/start
Start exam session. *Requires: student*

### POST /api/v1/exam/submit
Submit exam answers. *Requires: student*

### POST /api/v1/exam/disqualify
Disqualify student. *Requires: company*

---

## Student

### GET /api/v1/student/dashboard
Student dashboard. *Requires: student*

---

## Scraper

### POST /api/v1/scraper/fetch
Fetch question from URL. *Requires: company*

---

## Code Execution

### POST /api/v1/execute
Execute code in Docker sandbox. *Requires: company*

**Body:**
```json
{
  "language": "python",
  "code": "print('hello')",
  "stdin": ""
}
```

**Supported languages:** `python`, `javascript`, `java`, `c`, `cpp`

**Response:**
```json
{
  "stdout": "hello\n",
  "stderr": "",
  "exit_code": 0,
  "memory_mb": 12.5,
  "cpu_time_s": 0.05,
  "timed_out": false
}
```

---

## WebSocket

### WS /api/v1/ws/{session_id}?token={jwt}
Real-time exam session with proctoring events.

---

## Error Format

All errors return:
```json
{
  "error": {
    "code": "error_code",
    "message": "Human-readable message"
  }
}
```

### HTTP Status Codes
| Code | Description |
|------|-------------|
| 400 | Bad request / validation error |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not found |
| 409 | Conflict |
| 422 | Validation error |
| 429 | Rate limited |
| 500 | Internal error |
