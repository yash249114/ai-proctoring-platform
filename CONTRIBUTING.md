# Contributing — Albus AI Proctoring Platform

> **Version:** 2.0.0

Thank you for your interest in contributing to Albus! This document provides guidelines and instructions for development.

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Development Setup](#development-setup)
3. [Project Structure](#project-structure)
4. [Code Style](#code-style)
5. [Testing](#testing)
6. [Pull Request Process](#pull-request-process)
7. [Commit Conventions](#commit-conventions)
8. [Documentation](#documentation)

## Code of Conduct

This project adheres to the [Contributor Covenant](https://www.contributor-covenant.org/). By participating, you are expected to uphold this code. Please report unacceptable behavior to the maintainers.

## Development Setup

### Prerequisites

- Python 3.11+
- Node.js 20+
- MongoDB 7 (or Docker)
- Redis 7 (or Docker)

### Backend Setup

```bash
cd backend
cp .env.example .env

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Full Stack with Docker

```bash
docker compose up --build -d
```

## Project Structure

See [ARCHITECTURE.md](ARCHITECTURE.md) for a detailed breakdown.

**Key directories:**

| Directory | Purpose |
|-----------|---------|
| `backend/app/api/v1/routers/` | API route handlers (7 routers) |
| `backend/app/core/` | Auth, middleware, exceptions, logging |
| `backend/app/models/` | Beanie ODM document models (9 models) |
| `backend/services/` | Business logic (proctor, eval, scraper, email) |
| `backend/tests/` | Pytest test suite (132 tests) |
| `frontend/src/pages/` | Page components (20 pages) |
| `frontend/src/components/` | Reusable UI, exam, and AI components |
| `frontend/src/hooks/` | Custom React hooks |
| `config/` | Monitoring and infrastructure configs |
| `docs/` | Documentation |
| `.github/workflows/` | CI/CD pipeline definitions |

## Code Style

### Backend (Python)

- **Line length:** 120 characters
- **Formatter:** [Black](https://black.readthedocs.io/)
- **Imports:** [isort](https://pycqa.github.io/isort/) (compatible with Black)
- **Linter:** [Ruff](https://docs.astral.sh/ruff/) (configured in `backend/ruff.toml`)
- **Type checker:** [mypy](http://mypy-lang.org/) (strict mode preferred)
- **Naming:** `snake_case` for functions/variables, `PascalCase` for classes, `UPPER_CASE` for constants

```python
# ✅ Good
class CompanyRepository(BaseRepository[Company]):
    async def find_by_email(self, email: str) -> Company | None:
        return await Company.find_one(Company.email == email)

# ❌ Avoid
class company_repository:
    def FindByEmail(self, email):
        return Company.find({"email": email})
```

**Run linting:**
```bash
cd backend
ruff check app/ tests/
black --check --diff app/ tests/
isort --check-only --diff app/ tests/
mypy app/ --ignore-missing-imports --explicit-package-bases
```

### Frontend (JavaScript/JSX)

- **Framework:** React 18 with functional components and hooks
- **Styling:** TailwindCSS utility classes (custom `index.css` for globals)
- **Animations:** Framer Motion
- **Naming:** `PascalCase` for components, `camelCase` for functions/variables
- **File structure:** One component per file, named exports

```jsx
// ✅ Good
export function StatCard({ label, value, icon, trend }) {
  return (
    <div className="stat-card">
      <span className="text-gray-400">{label}</span>
      <span className="text-2xl font-bold">{value}</span>
    </div>
  );
}
```

**Run linting:**
```bash
cd frontend
npx eslint src/
```

## Testing

### Backend Tests

```bash
cd backend

# Run all tests
pytest tests/ -v

# Run specific categories
pytest tests/ -k "not slow" -v           # Exclude slow tests
pytest tests/test_auth.py -v             # Single test file
pytest tests/ -m unit -v                 # Unit tests only
pytest tests/ --cov=. --cov-report=html  # With coverage

# With Docker services (MongoDB + Redis)
docker compose up -d mongo redis
pytest tests/ -v
```

### Test Categories

| Marker | Description | Requirements |
|--------|-------------|--------------|
| `unit` | Fast tests, no external deps | None |
| `integration` | Require MongoDB | Running MongoDB |
| `e2e` | Full stack tests | Running stack |
| `slow` | Long-running tests | CI exclusion marker |

### Frontend Tests

```bash
cd frontend
npm test            # Run once
npm run test:watch  # Watch mode
```

### Writing Tests

- **Backend:** Use pytest with `pytest-asyncio` for async tests
- **Database isolation:** Tests use `ai_proctoring_test` database (set in `conftest.py`)
- **Unique data:** Use `uuid` for emails and IDs to avoid collisions
- **WebSocket:** Mock `WebSocket` with `AsyncMock` for WS handler tests

## Pull Request Process

1. **Fork the repository** and create a feature branch from `main`
2. **Make your changes** following the code style guidelines
3. **Write tests** for new functionality or bug fixes
4. **Run the full test suite** and ensure all tests pass
5. **Run linting** and fix any issues
6. **Submit a pull request** with a clear description of changes

### PR Title Convention

```
type(scope): brief description
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`, `security`

**Examples:**
- `feat(proctor): add face detection timeout config`
- `fix(auth): handle expired token correctly in middleware`
- `docs(api): add WebSocket protocol documentation`
- `security(deps): upgrade beanie to fix CVE-2026-XXXX`

### PR Checklist

- [ ] Tests added/updated and passing
- [ ] Linting clean (ruff, black, isort, mypy)
- [ ] No new security vulnerabilities
- [ ] Documentation updated (if applicable)
- [ ] Changes are backwards compatible
- [ ] Commit messages follow conventions

## Commit Conventions

We follow [Conventional Commits](https://www.conventionalcommits.org/) with the same types as PR titles:

```
feat(proctor): add tab switch detection

- Track visibility API state changes
- Send proctor_event via WebSocket
- Add configurable gap threshold
- Update disqualification logic

Closes #42
```

## Documentation

- **Code:** Self-documenting code with clear naming. Document public APIs with docstrings.
- **API docs:** Automatically generated from FastAPI route decorators and Pydantic schemas
- **Architecture docs:** See `ARCHITECTURE.md` for system-level decisions
- **README:** Update for visible changes (new features, config changes, dependency changes)

## Questions?

- Open a [GitHub Discussion](https://github.com/yash249114/ai-proctoring-platform/discussions)
- Check existing issues and PRs for similar topics
- Refer to `ARCHITECTURE.md`, `API.md`, and the `docs/` directory for detailed documentation
