# ALBUS master prompt — find, fix and verify every error

Paste everything below the line into an AI coding agent (Claude Code, Cursor, Codex…) opened at the repo root. It is self-contained.

---

You are the reliability engineer for **ALBUS**, an AI-proctored hiring platform. Your job: make every workflow work end to end, handle every class of error gracefully, and prove it with tests and a real browser run. Fix root causes, not symptoms. Never weaken security (MFA, captcha, ownership checks, sandboxing) to make something pass.

## 1. Know the system before touching it

- **Backend**: FastAPI + Beanie/MongoDB in `backend/app` (v1 routers under `/api/v1`). `backend/main.py` re-exports `app.main:app`. Root `backend/routers` and `backend/models` are legacy — do not extend them.
- **Frontend**: React + Vite + Tailwind in `frontend/src` (pages, `components/ui`, `components/three` WebGL, `hooks/useWebcam|useProctoring|useWebSocket`). API client `src/api/axios.js`; errors are rendered with `errMsg()` in `src/lib/cn.js`.
- **Roles**: `company` (work email + mandatory TOTP), `student` (self-registers, permanent 10-char Albus ID, optional TOTP), `albus` admin (only from `ALBUS_EMAIL`/`ALBUS_PASSWORD` env, mandatory TOTP). Login returns `mfa_token` → `POST /auth/mfa/setup|verify`.
- **Judge**: `app/services/judge.py` (local sandbox with rlimits) and `services/eval_engine.py` (coding = test cases, MCQ = exact match, optional LLM review via OpenRouter).
- **Error contract**: every API error is `{"error": {"code", "message"}}`. Handlers live in `app/core/exceptions.py`, registered in `app/main.py`.
- **Deploy**: frontend on Vercel, API on Render, DB on MongoDB Atlas. Required env is listed in `backend/.env.example`.

## 2. Bring it up locally

```bash
docker run -d --name albus-mongo -p 27017:27017 mongo:7
cd backend && pip install -r requirements.txt mongomock-motor
export MONGO_URI=mongodb://localhost:27017 DATABASE_NAME=albus_demo \
       ALBUS_EMAIL=admin@albus-demo.dev ALBUS_PASSWORD='AlbusAdmin@2026' RECAPTCHA_SECRET_KEY= RECAPTCHA_SITE_KEY=
python scripts/seed_demo.py --admin        # demo accounts, see README "Demo credentials"
uvicorn main:app --port 8000 &
cd ../frontend && npm ci && npx vite --port 5173 &
```

## 3. Error classes you must cover

For each class: reproduce, fix, add a regression test, and make the UI show a clear, actionable message (never a blank screen, raw stack, or `[object Object]`).

| Area | Must handle |
|---|---|
| **Frontend runtime** | Render crashes caught by a route-level `ErrorBoundary` (resets on navigation); stale lazy-chunk after deploy auto-reloads once; no unhandled promise rejections; loading, empty and error states on every data page (`useApi`). |
| **Network / API client** | Offline, timeout (`ECONNABORTED`), Render cold start ("Network Error"), 401 → clear token and go to login (except on login calls), 403, 404, 409, 422 (show the field message), 429, 5xx. All via `errMsg()`. |
| **Backend** | Invalid ObjectIds → 404 (global `InvalidId` handler), validation → 422 with a readable `message`, unhandled → logged with path and returned as generic 500, never a leaked trace. Ownership checks on every company/student resource (cross-tenant access → 404/403). |
| **Auth** | Wrong password, wrong/replayed TOTP, MFA lockout, expired `mfa_token`, `mfa_token` used as access token, expired/refresh token on WS, captcha failure, personal email on company signup, duplicate accounts. |
| **WebGL / 3D** | No WebGL → render nothing (`hasWebGL()`), context lost → unmount the canvas, reduced-motion → demand frameloop, Three errors isolated by the scene `Guard` so the page still works. |
| **Camera / mic** | Permission denied, no device (`NotFoundError`), device busy (`NotReadableError`), insecure origin (no `mediaDevices`) — each with its own message and a Retry button; proctor event `camera_denied` sent; tracks stopped on unmount. |
| **Proctoring** | Tab switch, fullscreen exit, face away, copy/paste, devtools; WS reconnect with backoff; events rejected after the session ends; disqualify flow; one attempt per candidate; resume restores answers and remaining time. |
| **Judge** | Compile error, runtime error, timeout, memory limit, wrong answer, hidden cases never revealed to candidates, unsupported language, empty answer, LLM unavailable (scoring must still work without `OPENROUTER_API_KEY`). |
| **Database** | Mongo unreachable at startup (fail fast with a clear log), missing documents, duplicate keys (Albus ID registry is unique and never reused), TTL on exam sessions. |
| **Email / external** | SMTP not configured → invites still created and the UI says email was not sent; OpenRouter/reCAPTCHA down → graceful message. |

## 4. Workflows that must pass end to end

1. Public pages: `/`, `/about`, `/contact`, `/report`, `/login`, register pages.
2. Company: register (work email, captcha, TOTP enrolment) → login with TOTP → dashboard → create coding + MCQ questions → question bank → create assessment → send to candidates by Albus ID / CSV → results per assessment → analytics → AI dashboard → talent search → assistant → sessions / login history.
3. Candidate: register → Albus ID shown → login by Albus ID or email → dashboard shows invite → consent modal → exam (fullscreen, webcam, WS proctoring, Monaco editor, Run / Run tests) → submit → graded results with per-test verdicts → profile edit → optional TOTP → account delete.
4. Admin: login with TOTP → platform stats → companies list → verify company.
5. Abuse: second attempt blocked, other company's data invisible, expired sessions rejected.

## 5. Verify — all must be green before you finish

```bash
cd backend && ruff check app tests scripts && pytest -q          # includes tests/test_workflows.py
TEST_MONGO_URI=1 MONGO_URI=mongodb://localhost:27017 pytest -q tests/test_workflows.py tests/test_accounts.py
cd ../frontend && npx vitest run && npx vite build
pip install playwright && python ../scripts/ui_smoke.py --take-exam --shots /tmp/shots   # real browser, fake camera
python ../backend/scripts/seed_demo.py --admin                     # reset demo data after the smoke run
```

`scripts/ui_smoke.py` fails on any page error, console error or 5xx response. Look at the screenshots yourself.

## 6. Rules

- Smallest correct change; keep existing names, design tokens (`frontend/src/index.css`, `components/ui/*`) and architecture.
- Every bug fixed gets a test that failed before the fix.
- Never commit secrets; the repo is public. Demo credentials are demo-only and overridable by env.
- Work on a branch and open a PR to `main`; list what you verified and what still fails, with output.
- If something cannot be verified in your environment (real GPU, real SMTP, production DB), say so explicitly instead of claiming it works.
