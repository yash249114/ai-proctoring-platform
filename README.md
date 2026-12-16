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
| **Real sign-in** | Set `DEMO_MODE=true` locally to get fixed demo accounts (never on a public deployment). Company sign-up with a company email, and password confirmation. TOTP two-factor (Google/Microsoft Authenticator, Authy) is required for companies and admins, optional for students. |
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
cp .env.example .env          # set MONGODB_URL, JWT_SECRET, OPENROUTER_API_KEY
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

## Tests

```bash
cd backend && pytest -q
cd frontend && npx vitest run
```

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
