# Warehouse Manager Copilot (WH-01)

Multi-agent Warehouse Manager Copilot built with **LangGraph**, **FastAPI**, **SQLite**, **Pydantic**, and **Streamlit**, implementing all **30 mandatory activities** (`01–10` read-only Insights + `11–30` HITL-gated Execution) with persistent mock ERP/OMS, WMS, TMS/HR, and Service Desk integrations.

---

## Setup & Run

```powershell
# 1. Install dependencies into .venv
uv sync

# 2. Configure environment variables (never commit .env)
Copy-Item .env.example .env
# Edit .env to set LLM_PROVIDER (gemini | openai | ollama) and your API key

# 3. Seed or reset the 16-day warehouse database (optional; API also auto-seeds on first start)
uv run python -c "from apps.services.stores.sqlite_db.seed import seed_database; print(seed_database())"

# 4. Run all automated tests (offline, no API key required)
uv run pytest -v

# 5. Terminal 1: Start FastAPI backend (http://127.0.0.1:8000)
uv run uvicorn apps.api.app:app --reload

# 6. Terminal 2: Start Streamlit chat UI (http://localhost:8501)
uv run streamlit run frontend/app.py
```

---

## Submission Deliverables Map (§8)

| Deliverable | Location |
| :--- | :--- |
| **1. Requirements, Assumptions & Plan** | [docs/requirements_and_plan.md](docs/requirements_and_plan.md) |
| **2. Architecture, Agents, ERD & Contracts** | [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md), [docs/STRUCTURE.md](docs/STRUCTURE.md), [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md), [docs/TOOL_CONTRACTS.md](docs/TOOL_CONTRACTS.md) |
| **3. Runnable Code, Sample Data & README** | `apps/`, `frontend/`, `apps/services/stores/sqlite_db/seed.py`, `README.md` |
| **4. Tests & Results (All 30 + Failure Cases)** | `tests/` (`test_slice1.py`, `test_insights.py`, `test_execution_all.py`) & [docs/test_results.md](docs/test_results.md) |
| **5. AI Usage Evidence** | [docs/ai_usage_log.md](docs/ai_usage_log.md) |
| **6. Demo Walkthrough & Limitations** | [demo/DEMO_SCRIPT.md](demo/DEMO_SCRIPT.md) |
| **Learning Notes & Progress Tracker** | [study.md](study.md), [progress.md](progress.md) |
