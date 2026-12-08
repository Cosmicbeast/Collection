# Project Folder Structure Blueprint — Warehouse Manager Copilot

> **Status**: Blueprint (Design Only — No application code until blueprint is approved)  
> **Reference**: Adapted from `0xAgamy/enterprise_agent_platform` (`apps/`, `frontend/`, `demo/`, `pyproject.toml`), omitting Qdrant/RAG, Postgres/Alembic, Docker, and FastMCP while adding required `tests/` and `docs/`.

---

## 1. Folder Structure Diagram

```mermaid
flowchart TD
    Root["project1/"] --> Apps["apps/"]
    Root --> Frontend["frontend/"]
    Root --> Tests["tests/"]
    Root --> Docs["docs/"]
    Root --> Demo["demo/"]
    Root --> PyProject["pyproject.toml & requirements.txt"]
    Root --> EnvEx[".env.example"]
    Root --> GitIgnore[".gitignore"]
    Root --> Readme["README.md"]

    Apps --> Agents["agents/"]
    Apps --> API["api/"]
    Apps --> Helpers["helpers/"]
    Apps --> Services["services/"]

    Agents --> Graph["graph.py (StateGraph + SqliteSaver)"]
    Agents --> Coord["coordinator/coordinator_agent.py"]
    Agents --> Ins["insights/insights_agent.py"]
    Agents --> Exe["execution/execution_agent.py"]
    Agents --> Hitl["hitl/hitl_gate.py"]
    Agents --> Models["models/ (agents_state.py, schemas.py)"]
    Agents --> Prompts["prompts/ (coordinator.yml, insights.yml, execution.yml)"]
    Agents --> Tools["tools/"]

    Tools --> Guard["guardrails.py"]
    Tools --> InsTools["insights_tools.py (01-10)"]
    Tools --> InbTools["inbound_tools.py (11-14)"]
    Tools --> InvTools["inventory_tools.py (15-20)"]
    Tools --> OutTools["outbound_tools.py (21-26)"]
    Tools --> OpsTools["ops_desk_tools.py (27-30)"]

    API --> APIApp["app.py"]
    API --> APIRoutes["routes/ (agent_route.py, hitl_route.py, audit_route.py)"]
    API --> APIDeps["dependencies/dependencies.py"]
    API --> APIModels["models/schema.py"]

    Helpers --> Config["config.py"]
    Helpers --> PromptMgmt["prompt_management.py"]

    Services --> Stores["stores/sqlite_db/ (database.py, schema.sql, seed.py)"]
    Services --> Mocks["mock_systems/ (erp_oms.py, wms.py, tms_hr.py, service_desk.py)"]

    Frontend --> FApp["app.py (Streamlit Chat + Approve/Reject UI)"]
    Frontend --> FCore["core/config.py"]

    Tests --> TIns["test_insights.py (01-10)"]
    Tests --> TExe["test_execution.py (11-30)"]
    Tests --> TSafe["test_safety_gates.py (missing, reject, error, duplicate)"]
```

---

## 2. Module Responsibilities

| Path | Role & Responsibility |
| :--- | :--- |
| **`apps/helpers/config.py`** | Loads `.env` settings (LLM provider/model/key, `DB_PATH`, `CHECKPOINT_DB_PATH`, `MANAGED_WAREHOUSE_ID="WH-01"`, `TRANSFER_WAREHOUSE_ID="WH-02"`, `DEMO_TODAY`, `SIMULATE_TOOL_FAILURE`). |
| **`apps/helpers/prompt_management.py`** | Loads and renders YAML prompts from `apps/agents/prompts/*.yml`. |
| **`apps/services/stores/sqlite_db/schema.sql`** | SQLite DDL defining all ERP/OMS, WMS, TMS/HR, Service Desk, and safety tables. |
| **`apps/services/stores/sqlite_db/database.py`** | Provides per-operation context-managed SQLite connections (`with get_db_connection() as conn:`) with foreign keys enabled and automatic rollback on failure. |
| **`apps/services/stores/sqlite_db/seed.py`** | Deterministic seed script generating `14+` days of activity relative to `DEMO_TODAY`, `15–30` SKUs, `WH-01` + `WH-02`, `5–10` staff, and realistic exceptions. |
| **`apps/services/mock_systems/`** | 4 simulated backend service modules (`erp_oms.py`, `wms.py`, `tms_hr.py`, `service_desk.py`) performing business reads/writes against SQLite. |
| **`apps/agents/models/schemas.py`** | Pydantic models for all tool inputs/outputs, `ActionPreview`, `CoordinatorAgentResponse`, and agent tool-call contracts. |
| **`apps/agents/models/agents_state.py`** | LangGraph `AgentState` and per-agent sub-state (`iterations`, `plan`, `next_agent`, `pending_preview`). |
| **`apps/agents/tools/guardrails.py`** | Centralized validation (`WH-01` scope, ID/stock/capacity checks), `idempotency_keys` deduplication, `audit_logs` writer, and error-simulation hook. |
| **`apps/agents/tools/*.py`** | Tool wrappers organized into 1 read module (`insights_tools.py`) + 4 action modules (`inbound_tools.py`, `inventory_tools.py`, `outbound_tools.py`, `ops_desk_tools.py`). |
| **`apps/agents/coordinator/`** | Intent classifier, multi-turn reference resolver, and multi-step delegation planner. |
| **`apps/agents/insights/`** | Read-only Insights agent bound only to `insights_tools.py`. |
| **`apps/agents/execution/`** | Execution agent handling missing-slot clarification and preview preparation. |
| **`apps/agents/hitl/hitl_gate.py`** | Universal LangGraph `interrupt()` / `Command` gate with rejection audit logging and `AIMessage` sanitization. |
| **`apps/agents/graph.py`** | Wires `StateGraph` nodes, conditional edges, iteration caps, and `SqliteSaver` checkpointer. |
| **`apps/api/`** | FastAPI app exposing `POST /agent/chat`, `POST /hitl`, and `GET /audit` (recent tasks/requests/audit logs for UI sidebar & verification). |
| **`frontend/app.py`** | Simple Streamlit web chat UI with conversation history, formatted insight tables, explicit **Approve / Reject** buttons for paused previews, and a live DB/audit sidebar. |
| **`tests/`** | `pytest` suites covering all 30 activities plus missing data, rejected approval, simulated tool failure, and duplicate request tests. |
| **`docs/` & `demo/`** | Assignment deliverables: requirements/plan, architecture/ERD, test results, AI usage log, and demo screenshots/notes. |

---

## 3. Mapping All 30 Activities to Tool Modules

| Tool Module | Activities Covered | Shared Pattern |
| :--- | :--- | :--- |
| **`insights_tools.py`** | `01, 02, 03, 04, 05, 06, 07, 08, 09, 10` | Read-only deterministic SQL queries & Python metric calculators |
| **`inbound_tools.py`** | `11` (dock appt), `12` (unload/GR task), `13` (GR discrepancy), `14` (QC task) | Inbound dock booking, receipt anomaly logging & task creation |
| **`inventory_tools.py`** | `15` (putaway), `16` (replenish), `17` (cycle count), `18` (stock adj request), `19` (quarantine/disposal request), `20` (stock transfer request) | Capacity/stock-checked warehouse tasks & tracked `STOCK_REQUESTS` |
| **`outbound_tools.py`** | `21` (pick task), `22` (reprioritize order), `23` (packing/verify task), `24` (dispatch dock/load), `25` (handover), `26` (return inspection/restock) | Outbound fulfillment tasks, order priority/status updates & dispatch dock booking |
| **`ops_desk_tools.py`** | `27` (shift coverage/reassign), `28` (maintenance/safety ticket), `29` (update/close/escalate task), `30` (mock daily summary) | Workforce shift updates, ticket/task lifecycle & simulated notifications |
