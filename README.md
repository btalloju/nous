# Nous — Self-Hosted Personal AI

Nous is a self-hosted personal AI assistant that learns from your documents and remembers what matters to you. You own your data, your knowledge base, and your AI — no subscriptions, no data sharing.

---

## Architecture

```mermaid
graph LR
    Browser["Browser\n(Next.js 15)"] -->|SSE streaming| API["FastAPI\nAgent Loop"]
    API -->|LiteLLM| LLM["LLM Provider\n(Gemini / OpenAI / Anthropic)"]
    API -->|vector search| Qdrant["Qdrant\nVector DB"]
    API -->|SQL| SQLite["SQLite\n(structured data)"]
    Qdrant --> KB["Knowledge Base\n(PDFs, URLs, YouTube)"]
    Qdrant --> Mem["Personal Memory\n(auto-extracted facts)"]
```

---

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, React 19, Tailwind CSS |
| Backend | FastAPI, Python 3.12 |
| LLM | LiteLLM (Gemini, OpenAI, Anthropic) |
| Vector DB | Qdrant |
| Relational DB | SQLite + Alembic |
| Container | Docker Compose |

---

## Setup

```bash
# 1. Clone and configure
git clone <repo-url> nous && cd nous
cp .env.example .env
# Edit .env — set NOUS_PASSWORD, JWT_SECRET, GEMINI_API_KEY

# 2. Start everything
docker compose up --build

# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# API docs: http://localhost:8000/docs
```

---

## Development

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Start dev server (hot reload)
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

### Hot Reload with Docker

```bash
# Uses docker-compose.override.yml automatically
docker compose up
```

---

## Running Tests

```bash
# Backend
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing

# Frontend
cd frontend
npm run lint
npx tsc --noEmit
```

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `NOUS_PASSWORD` | `changeme` | Login password |
| `JWT_SECRET` | — | Secret for signing JWTs (required) |
| `GEMINI_API_KEY` | — | Google AI Studio key |
| `OPENAI_API_KEY` | — | OpenAI key (optional) |
| `ANTHROPIC_API_KEY` | — | Anthropic key (optional) |
| `DEFAULT_MODEL` | `gemini/gemini-2.0-flash` | LiteLLM model string |
| `PLAN_MODEL` | `gemini/gemini-2.0-flash` | Model for plan generation |
| `EMBEDDING_MODEL` | `gemini/text-embedding-004` | Embedding model |
| `QDRANT_URL` | `http://localhost:6333` | Qdrant endpoint |
| `DATABASE_URL` | `sqlite+aiosqlite:////data/nous.db` | SQLAlchemy URL |

---

## Knowledge Modes

Set in the Nous settings page or via `KNOWLEDGE_MODE` env var.

| Mode | Behaviour |
|------|-----------|
| **Strict** | Answers only from your uploaded knowledge base. Refuses to use general LLM knowledge. |
| **Augmented** | Prefers knowledge base, but supplements with general knowledge (clearly flagged). |
| **Open** | Uses knowledge base as context, answers freely from all available information. |

---

## Project Structure

```
nous/
├── .github/workflows/    # CI (lint + test) and Docker build/push
├── backend/
│   ├── app/
│   │   ├── agent/        # Agentic loop, tools, system prompt
│   │   ├── api/          # FastAPI routers (chat, knowledge, memory, …)
│   │   ├── db/           # SQLAlchemy models + Alembic migrations
│   │   ├── llm/          # LiteLLM wrapper (provider-agnostic)
│   │   ├── memory/       # Personal memory extraction + store
│   │   ├── middleware/   # JWT auth
│   │   ├── rag/          # Ingest, retrieval, confidence scoring
│   │   └── schemas/      # Pydantic request/response schemas
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/          # Next.js pages (chat, knowledge, memory, settings)
│       ├── components/   # Shared UI components
│       └── lib/          # API client, shared types
├── docker-compose.yml
├── docker-compose.override.yml  # Dev hot-reload mounts
└── .env.example
```
