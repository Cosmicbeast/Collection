# Warehouse Manager Copilot (WH-01)

Multi-agent Warehouse Manager Copilot built with **LangGraph**, **FastAPI**, **SQLite**, **Pydantic**, and **Streamlit** (currently at **Slice 1**: Insights Activity `04` + HITL-gated Execution Activity `16`).

## Setup & Run

```powershell
# 1. Install dependencies into .venv
uv sync

# 2. Configure environment variables (never commit .env)
Copy-Item .env.example .env
# Edit .env to set LLM_PROVIDER (gemini | openai | ollama) and your API key

# 3. Run automated offline tests
uv run pytest -v

# 4. Terminal 1: Start FastAPI backend
uv run uvicorn apps.api.app:app --reload

# 5. Terminal 2: Start Streamlit UI
uv run streamlit run frontend/app.py
```

## Architecture & Learning Docs

- [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md)
- [docs/STRUCTURE.md](docs/STRUCTURE.md)
- [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md)
- [study.md](study.md)
