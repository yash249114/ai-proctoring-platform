# API Reference — Albus AI Proctoring Platform

> **Version:** 2.0.0 | **Base URL:** `/api/v1` | **OpenAPI:** Available at `/docs` (Swagger) and `/redoc` (ReDoc)

## Table of Contents

1. [Authentication](#authentication)
2. [Company Endpoints](#company-endpoints)
3. [Student Endpoints](#student-endpoints)
4. [Assessment Endpoints](#assessment-endpoints)
5. [Question Endpoints](#question-endpoints)
6. [Exam Endpoints](#exam-endpoints)
7. [Admin Endpoints](#admin-endpoints)
8. [WebSocket Protocol](#websocket-protocol)
9. [Error Handling](#error-handling)
10. [Rate Limiting](#rate-limiting)

---

## Authentication

### JWT Token-Based Auth

All authenticated endpoints require a Bearer token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

### Token Types

| Token | Expiry | Usage |
|-------|--------|-------|
| Access Token | 24 hours | API authentication |
| Refresh Token | 30 days | Token renewal |

### Token Claims

```json
{
  "sub": "user@example.com",
  "role": "company",
  "type": "access",
  "iss": "albus",
  "iat": 1714000000,
  "exp": 1714086400
}
```

### Roles

| Role | Description |
|------|-------------|
| `albus` | Super admin — platform-wide access |
| `company` | Recruiter/educator — owns assessments & students |
| `student` | Test taker — can take exams and view results |

### Token Renewal

Refresh endpoints vary by role:

- **Albus:** `POST /albus/refresh`
- **Company:** `POST /auth/company/refresh`
- **Student:** `POST /auth/student/refresh`

---

## Company Endpoints

### Register Company

```
POST /auth/company/register
```

**Request:**
```json
{
  "company_name": "Acme Corp",
  "email": "hr@acme.com",
  "password": "securePassword123",
  "confirm_password": "securePassword123",
  "turnstile_token": "optional-captcha-token"
}
```

**Response (201):**
```json
{
  "message": "Company registered successfully",
  "company": {
    "id": "...",
    "company_name": "Acme Corp",
    "email": "hr@acme.com"
  }
}
```

### Company Login

```
POST /auth/company/login
```

**Request:**
```json
{
  "email": "hr@acme.com",
  "password": "securePassword123",
  "turnstile_token": "optional-captcha-token"
}
```

**Response (200):**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "role": "company",
  "company_info": {
    "id": "...",
    "company_name": "Acme Corp",
    "email": "hr@acme.com"
  }
}
```

### OTP Authentication

```
POST /auth/company/otp-request
POST /auth/company/otp-verify
```

**OTP Request:**
```json
{ "email": "hr@acme.com" }
```

**OTP Verify:**
```json
{ "email": "hr@acme.com", "otp": "123456" }
```

### Password Reset

```
POST /auth/company/forgot-password
POST /auth/company/reset-password
```

**Forgot Password:**
```json
{ "email": "hr@acme.com" }
```

**Reset Password:**
```json
{
  "email": "hr@acme.com",
  "token": "reset-token-from-email",
  "new_password": "newSecurePassword456"
}
```

### Company Profile

```
GET /company/me
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "id": "...",
  "company_name": "Acme Corp",
  "email": "hr@acme.com",
  "verified": true,
  "assessment_count": 12
}
```

### Session Management

```
GET  /company/sessions              # List active sessions
POST /company/sessions/{id}/revoke  # Revoke a session
GET  /company/login-history         # Last 50 login attempts
```

---

## Student Endpoints

### Student Login

```
POST /auth/student/login
```

**Request:**
```json
{
  "username": "john.doe",
  "password": "tempPassword123"
}
```

**Response (200):**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "role": "student",
  "student_info": {
    "id": "...",
    "name": "John Doe",
    "email": "john@example.com"
  }
}
```

### Student Dashboard

```
GET /student/dashboard
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "assessments": [
    {
      "id": "...",
      "title": "Python Fundamentals",
      "status": "pending",
      "duration_minutes": 60,
      "scheduled_at": "2026-05-01T10:00:00Z"
    }
  ],
  "total_assessments": 5,
  "completed": 2,
  "active": 1
}
```

---

## Assessment Endpoints

### Create Assessment

```
POST /assessments/create
```

**Headers:** `Authorization: Bearer <company-token>`

**Request:**
```json
{
  "title": "Python Fundamentals",
  "description": "Basic Python assessment for interns",
  "question_ids": ["q1", "q2", "q3"],
  "duration_minutes": 60,
  "scheduled_at": "2026-05-01T10:00:00Z",
  "status": "draft"
}
```

### Get Assessment

```
GET /assessments/{id}
```

### Update Assessment

```
PUT /assessments/{id}
```

### Delete Assessment

```
DELETE /assessments/{id}
```

### Send Assessment to Students

```
POST /assessments/{id}/send
```

**Headers:** `Authorization: Bearer <company-token>`

**Request:**
```json
{
  "students": [
    {
      "name": "John Doe",
      "college_id": "CS2023001",
      "email": "john@example.com"
    }
  ]
}
```

**Response:**
```json
{
  "message": "Assessment sent successfully",
  "students_created": 5,
  "students": [
    {
      "name": "John Doe",
      "email": "john@example.com",
      "password": "autoGenPass123"
    }
  ]
}
```

### List Company Assessments

```
GET /company/assessments
```

---

## Question Endpoints

### Create Question

```
POST /questions/create
```

**Headers:** `Authorization: Bearer <company-token>`

**Request (coding):**
```json
{
  "type": "coding",
  "title": "Two Sum",
  "description": "Given an array of integers nums...",
  "constraints": "2 <= nums.length <= 10^4",
  "sample_input": "nums = [2,7,11,15], target = 9",
  "sample_output": "[0,1]",
  "difficulty": "easy",
  "tags": ["array", "hash-map"]
}
```

**Request (MCQ):**
```json
{
  "type": "mcq",
  "title": "Time Complexity of QuickSort",
  "description": "What is the average time complexity of QuickSort?",
  "options": ["O(n)", "O(n log n)", "O(n²)", "O(log n)"],
  "correct_answer": "O(n log n)",
  "difficulty": "medium",
  "tags": ["algorithms", "sorting"]
}
```

### Import Question from URL

```
POST /questions/import
```

**Request:**
```json
{
  "url": "https://leetcode.com/problems/two-sum/",
  "company_id": "..."
}
```

**Supported platforms:** LeetCode, GeeksforGeeks, CodeChef, Codeforces

### List Company Questions

```
GET /questions/{company_id}
```

**Query params:** `?type=coding&difficulty=easy&tag=array`

---

## Exam Endpoints

### Start Exam

```
POST /exam/start
```

**Headers:** `Authorization: Bearer <student-token>`

**Request:**
```json
{
  "assessment_id": "..."
}
```

**Response (200):**
```json
{
  "session_id": "uuid-v4",
  "assessment_title": "Python Fundamentals",
  "duration_minutes": 60,
  "questions": [
    {
      "id": "q1",
      "type": "coding",
      "title": "Two Sum",
      "description": "...",
      "constraints": "...",
      "difficulty": "easy"
    }
  ],
  "started_at": "2026-04-25T12:00:00Z"
}
```

### Submit Exam

```
POST /exam/submit
```

**Headers:** `Authorization: Bearer <student-token>`

**Request:**
```json
{
  "session_id": "uuid-v4",
  "answers": {
    "q1": "def two_sum(nums, target):\n    ...",
    "q2": "O(n log n)"
  }
}
```

**Response (200):**
```json
{
  "message": "Exam submitted successfully",
  "session_id": "uuid-v4",
  "evaluation_pending": true
}
```

### Get Exam Results

```
GET /exam/results/{session_id}
```

**Headers:** `Authorization: Bearer <student-token>`

**Response:**
```json
{
  "session_id": "uuid-v4",
  "total_score": 85.5,
  "per_question_scores": {
    "q1": { "score": 90, "verdict": "correct", "time_complexity": "O(n)", "space_complexity": "O(n)" },
    "q2": { "score": 100, "verdict": "correct" }
  },
  "time_taken_minutes": 45,
  "proctoring_summary": {
    "total_violations": 2,
    "tab_switches": 1,
    "phone_detected": 0,
    "away_count": 1
  }
}
```

### Disqualify Student (Company)

```
POST /exam/disqualify
```

**Headers:** `Authorization: Bearer <company-token>`

**Request:**
```json
{
  "session_id": "uuid-v4",
  "reason": "Multiple tab switches detected"
}
```

---

## Admin Endpoints

### Albus Login

```
POST /albus/login
```

**Request:**
```json
{
  "email": "admin@albus.ai",
  "password": "adminPassword"
}
```

### Admin Dashboard

```
GET /albus/me
GET /albus/stats
```

### Company Management

```
GET  /albus/companies
POST /albus/companies/{id}/verify
```

---

## WebSocket Protocol

### Connection

```
WebSocket /api/v1/ws/{session_id}?token={jwt}
```

Headers are not supported in WebSocket handshake — JWT is passed as a query parameter.

### Client → Server Messages

#### Heartbeat
```json
{ "type": "heartbeat" }
```
Server responds with `{ "type": "heartbeat", "server_time": "..." }`

#### Proctoring Events
```json
{
  "type": "proctor_event",
  "event": "tab_switch",
  "timestamp": "2026-04-25T12:05:00Z",
  "data": {
    "gap_seconds": 12
  }
}
```

**Event types:** `tab_switch`, `phone_detected`, `face_away`, `fullscreen_exit`, `focus_loss`

#### Code Changes
```json
{
  "type": "code_change",
  "question_id": "q1",
  "code": "def two_sum(nums, target):\n    ..."
}
```
Throttled to 1 update per 5 seconds per question.

#### Answer Updates
```json
{
  "type": "answer_update",
  "question_id": "q1",
  "answer": "def two_sum(...)"
}
```

#### Webcam Snapshots
```json
{
  "type": "webcam_snapshot",
  "image": "base64-encoded-jpeg-data"
}
```
Sent every 30 seconds during active exam.

### Server → Client Messages

#### Warnings
```json
{
  "type": "warning",
  "violation_count": 3,
  "message": "Warning: Tab switch detected. 2 switches remaining."
}
```

#### Disqualification
```json
{
  "type": "disqualified",
  "reason": "Phone detected 4 times during assessment"
}
```

#### Evaluation Complete
```json
{
  "type": "evaluation_complete",
  "total_score": 85.5,
  "per_question_scores": {
    "q1": 90,
    "q2": 100
  }
}
```

#### Server Ping
```json
{ "type": "ping" }
```
Sent after 30 seconds of inactivity. Client should respond with heartbeat.

### Connection Lifecycle

```
1. Client connects:  WS /ws/{session_id}?token={jwt}
2. Server validates JWT → accepts or rejects (4001)
3. Server subscribes to Redis pub/sub for cross-instance relay
4. Message exchange (bidirectional)
5. Client disconnects → cleanup (Redis unsub, remove from ConnectionManager)
```

---

## Error Handling

### Standard Error Response

```json
{
  "detail": "Error description message"
}
```

### HTTP Status Codes

| Status | Meaning |
|--------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request — invalid input |
| 401 | Unauthorized — missing/invalid token |
| 403 | Forbidden — insufficient role |
| 404 | Not Found |
| 409 | Conflict — duplicate email, etc. |
| 422 | Validation Error — Pydantic schema violation |
| 429 | Too Many Requests — rate limit exceeded |
| 500 | Internal Server Error |

### Exception Types

| Exception | HTTP Status | Description |
|-----------|------------|-------------|
| `NotFoundError` | 404 | Resource not found |
| `ConflictError` | 409 | Duplicate or conflict |
| `UnauthorizedError` | 401 | Authentication failure |
| `BadRequestError` | 400 | Invalid request data |
| `AppError` | 400+ | Base application error (generic handler) |

---

## Rate Limiting

| Scope | Limit | Applies To |
|-------|-------|------------|
| Global | 100/hour | All endpoints |
| Login | 5/minute | `/auth/*/login` |
| OTP Request | 3/minute | `/auth/*/otp-request` |
| Sensitive | 10/minute | Password reset, registration |

Rate limiting can be disabled via `RATE_LIMIT_ENABLED=false` in development.

When rate limited, the API returns:

```
HTTP 429 Too Many Requests
Retry-After: 60
```

```json
{
  "detail": "Rate limit exceeded: 100 per 1 hour"
}
```
