# Contributing to Nous

## Dev Setup

```bash
# Clone
git clone <repo-url> nous && cd nous

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Or start everything with Docker:

```bash
cp .env.example .env
# Edit .env — set NOUS_PASSWORD, JWT_SECRET, GEMINI_API_KEY
docker compose up --build
```

## Running Tests

```bash
# Backend tests + coverage
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing

# Frontend type-check + lint
cd frontend
npx tsc --noEmit
npm run lint
```

## Adding a New Tool

1. Add a handler function in `backend/app/agent/tool_handlers.py`
2. Add the tool schema (name, description, parameters) in `backend/app/agent/tools.py`
3. The system prompt (`app/agent/system_prompt.py`) reads available tools dynamically — no changes needed there

## Adding a New API Endpoint

1. Create a new router file in `backend/app/api/` (e.g., `app/api/widgets.py`)
2. Register it in `backend/app/main.py`:
   ```python
   from app.api import widgets
   app.include_router(widgets.router, prefix="/api/widgets", tags=["widgets"])
   ```
3. Add request/response schemas in `backend/app/schemas/` if needed

## PR Requirements

- All tests pass (`pytest tests/ --cov=app --cov-fail-under=70`)
- Coverage stays at or above 70%
- Ruff clean: `ruff check app/ tests/`
- Mypy clean: `mypy app/`
- Frontend lint + type-check pass

## Commit Conventions

Use imperative mood with a scope prefix:

```
feat(rag): add re-ranking step to retriever
fix(auth): handle expired token on first request
test(memory): cover fact deduplication path
docs(readme): add cloud deployment section
```

Common scopes: `auth`, `rag`, `memory`, `agent`, `api`, `db`, `frontend`, `ci`, `docs`.
