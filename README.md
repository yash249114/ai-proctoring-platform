<div align="center">

<img src="assets/banner.svg" alt="Albus - AI-proctored coding assessments" width="100%"/>

# Albus

### AI-proctored coding assessments, done right.

Live proctoring · Sandboxed multi-language judge · LLM code review · Recruiter analytics

[**Live demo →  ai-proctoring-platform.vercel.app**](https://ai-proctoring-platform.vercel.app)

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![React](https://img.shields.io/badge/React_18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Tailwind](https://img.shields.io/badge/Tailwind-0F172A?style=for-the-badge&logo=tailwindcss&logoColor=38BDF8)](https://tailwindcss.com/)
[![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=threedotjs&logoColor=white)](https://threejs.org/)
[![Vercel](https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://ai-proctoring-platform.vercel.app)

</div>

---

## Why Albus

Remote coding tests are easy to game and hard to grade. Albus closes both gaps: a browser-native proctor watches the session in real time, a sandboxed judge runs every submission against hidden test cases, and an LLM reviews code quality so recruiters get a signal, not just a score.

## Features

| | |
|---|---|
| **Real-time proctoring** | Tab-switch, focus-loss, face and phone detection streamed over WebSockets with a live integrity score. |
| **Real compiler + judge** | Python, JavaScript, C, C++ and Java run in an isolated sandbox with time/memory limits. Hidden test cases never leak their I/O. |
| **Monaco IDE** | VS Code-grade editor with per-language starter code, run-against-samples and submit. |
| **LLM evaluation** | OpenRouter-backed review of correctness, complexity and style, blended with judge results. |
| **Company workspace** | Create tests, invite candidates by email, track results and analytics dashboards. |
| **Admin console** | Platform-wide oversight of companies, reports and contact requests. |
| **Real sign-in** | Company sign-up with a company email, password confirmation and reCAPTCHA. TOTP two-factor (Google/Microsoft Authenticator, Authy) is required for companies and admins, optional for students. |
| **Albus ID** | Every student gets a permanent, unique 10-character ID (a-z, 0-9). Companies search it, open the profile and send an assessment link by email. |
| **AI assistant** | Streaming chat with several models (Llama, DeepSeek, Gemma, Mistral, Qwen) for students and recruiters. |
| **Premium UI** | 3D WebGL welcome scene, motion-driven transitions, dark-first design system. |

## Architecture

```mermaid
flowchart LR
  subgraph Client["React + Vite (Vercel)"]
    UI[Dashboards] --- IDE[Monaco IDE]
    IDE --- PR[Proctor agent]
  end
  subgraph API["FastAPI (Render)"]
    R[REST routers] --- WS[WebSocket hub]
    R --- J[Sandboxed judge]
    R --- L[LLM evaluator]
  end
  Client -- /api --> R
  PR -- events --> WS
  R --> DB[(MongoDB · Beanie)]
  L --> OR[OpenRouter]
```

## Tech stack

- **Frontend:** React 18, Vite, TailwindCSS, Monaco Editor, React Three Fiber, Framer Motion, Recharts
- **Backend:** FastAPI, Beanie/Motor, WebSockets, JWT auth
- **Data:** MongoDB (primary), Redis (sessions), Qdrant (optional, RAG)
- **AI:** OpenRouter LLMs for code evaluation
- **Deploy:** Vercel (frontend), Render (API), Docker Compose (self-host)

## Quick start

```bash
# Backend
cd backend
pip install -r requirements.txt
cp .env.example .env          # set MONGO_URI, JWT_SECRET, OPENROUTER_API_KEY
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

All settings are listed in [`backend/.env.example`](backend/.env.example).

Or run everything with Docker:

```bash
docker compose up --build
```

## Demo credentials

For interviews and demos. One idempotent script creates (or resets) a verified company with full access, two candidates, a question bank, an active assessment, one graded attempt with a proctoring log, and one fresh attempt you can take live.

```bash
cd backend
python scripts/seed_demo.py --admin   # safe to re-run; resets the demo attempts
python scripts/seed_demo.py --otp     # current 6-digit authenticator code
```

| Role | Sign in at | Email | Password | 2FA |
|---|---|---|---|---|
| Company (full access) | `/company/login` | `demo.company@albus-demo.dev` | `AlbusDemo@2026` | TOTP |
| Candidate, exam ready to take | `/student/login` | `demo.candidate@albus-demo.dev` | `AlbusDemo@2026` | none |
| Candidate, finished + graded | `/student/login` | `demo.finished@albus-demo.dev` | `AlbusDemo@2026` | none |
| Platform admin | `/albus/login` | your `ALBUS_EMAIL` | your `ALBUS_PASSWORD` | TOTP (with `--admin`) |

Add the authenticator secret `ALBUSDEMOINTERVIEWKEYFORDEMOS234` to Google/Microsoft Authenticator (manual entry, time-based), or run `--otp`. ALBUS has no paid tiers: every feature is enabled for every company, so the demo company sees everything.

These are demo-only values and are public. On any shared deployment set `DEMO_PASSWORD` and `DEMO_TOTP_SECRET` (base32, 32 chars) before seeding, and never reuse them elsewhere. The admin account always comes from `ALBUS_EMAIL`/`ALBUS_PASSWORD`.

## Tests

```bash
cd backend && pytest -q                 # includes full hiring-workflow tests
cd frontend && npx vitest run
python scripts/ui_smoke.py --take-exam  # real-browser run of every workflow (needs playwright + seeded demo)
```

To have an AI agent find and fix errors across the whole stack, use [`docs/ALBUS_MASTER_PROMPT.md`](docs/ALBUS_MASTER_PROMPT.md).

## Project structure

```
backend/    FastAPI app, routers, judge, proctoring services
frontend/   React app, design system (components/ui), pages
docs/       Deployment, runbook, AI evaluation guides
config/     Observability and infra config
```

## Docs

[Architecture](ARCHITECTURE.md) · [API](API.md) · [Deployment](docs/deployment-guide.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

## License

MIT © Yashwanth
