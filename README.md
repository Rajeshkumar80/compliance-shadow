# Compliance Shadow

India-only regulatory compliance platform. Built overnight.

## Structure

```
backend/app/            FastAPI app
backend/app/agents/     LangGraph agents
backend/app/ingest/     document extraction (pdf, docx, txt)
backend/app/rules/      rule loader, schema, filters
backend/app/scan/       repo cloning and scanners
backend/app/store/      mongo, sqlite, vector stores
backend/tests/
frontend/src/           React + TypeScript + Vite + Tailwind
rules/regulations/      generated regulation rules (JSON)
rules/code/             generated code rules (Semgrep YAML + mapping)
rules/sources_cache/    fetched source texts (for quote checking)
rules/gold/             gold evaluation set
scripts/                generation and evaluation scripts
docs/overnight/         overnight build pack
```

## Quick Start

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m uvicorn app.main:app --port 8000

# Frontend
cd frontend
npm ci && npm run dev
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| MONGO_URI | (unset) | MongoDB connection string; unset = SQLite |
| PINECONE_API_KEY | (unset) | Pinecone key; unset = Chroma local |
| LLM_BASE_URL | http://localhost:11434/v1 | Ollama/OpenAI-compatible endpoint |
| LLM_MODEL | qwen2.5:7b-instruct | Model name |
| LANGCHAIN_API_KEY | (unset) | LangSmith tracing (optional) |

## License

Internal use only.