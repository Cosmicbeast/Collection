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

## Technology Stack & Choices Rationale (§7)

| Layer | Choice | Why Chosen (vs. Alternatives) |
| :--- | :--- | :--- |
| **Agent Orchestration** | **LangGraph + `SqliteSaver`** | Stateful conditional routing across `Coordinator`, read-only `InsightsAgent`, and approval-gated `ExecutionAgent`, with native `interrupt()` / `Command` pause-and-resume persistence across turns (preferred over stateless single-prompt chains or heavy multi-service brokers). |
| **LLM Integration** | **Configurable provider (`llm_client.py`)** | Defaults to `gemini-3.5-flash-lite` (`thinking_level="minimal"`) with clean `.env` switching for OpenAI or local Ollama, keeping API keys outside source code (`python-dotenv` / `pydantic-settings`). |
| **Backend API** | **FastAPI** | Clean async-ready REST separation (`/agent/chat`, `/hitl`, `/audit/*`) with OpenAPI schema generation and `TestClient` testability instead of coupling business logic directly inside UI callbacks. |
| **Persistence & Mock Systems** | **SQLite (`warehouse.db`)** | Zero-setup relational integrity (`FOREIGN KEY`, `CHECK` constraints, transactions) for 22 ERP/OMS, WMS, TMS/HR, Service Desk, idempotency, and audit tables (preferred over flat JSON/CSV for ACID transactions or PostgreSQL for effortless local evaluation). |
| **Validation & Contracts** | **Pydantic v2** | Strict schema validation for all structured Coordinator outputs, HITL previews, and 20 execution tool contracts (`PositiveInt`, literals, explicit error messages). |
| **Web UI** | **Streamlit (`frontend/app.py`)** | Rapid Control Center interface with native `st.chat_message`, `st.dataframe`, interactive `Approve & Execute` / `Reject` cards, KPI strip, and `Warehouse & Audit Explorer` tabs (lighter than building a separate React/Next.js frontend). |
| **Testing & Tooling** | **`uv` + `pytest` + Streamlit `AppTest`** | Fast reproducible dependency resolution (`uv.lock`), deterministic offline tests (`StubCopilotLLM` + isolated SQLite DBs), and headless UI verification. |

---

## Submission Deliverables Map (§8)

| Deliverable | Location |
| :--- | :--- |
| **1. Requirements, Assumptions & Plan** | [docs/requirements_and_plan.md](docs/requirements_and_plan.md) |
| **2. Architecture, Agents, ERD & Contracts** | [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md), [docs/STRUCTURE.md](docs/STRUCTURE.md), [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md), [docs/TOOL_CONTRACTS.md](docs/TOOL_CONTRACTS.md) |
| **3. Runnable Code, Sample Data & README** | `apps/`, `frontend/`, `apps/services/stores/sqlite_db/seed.py`, `README.md` |
| **4. Tests & Results (All 30 + Failure Cases)** | `tests/` (`test_slice1.py`, `test_insights.py`, `test_execution_all.py`, `test_ui.py`) & [docs/test_results.md](docs/test_results.md) |
| **5. AI Usage Evidence** | [docs/ai_usage_log.md](docs/ai_usage_log.md) |
| **6. Demo Walkthrough & Limitations** | [demo/DEMO_SCRIPT.md](demo/DEMO_SCRIPT.md) |
| **Learning Notes & Progress Tracker** | [study_notes/study.md](study_notes/study.md), [study_notes/progress.md](study_notes/progress.md), [study_notes/TASKS.md](study_notes/TASKS.md) |
