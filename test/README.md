# Warehouse Manager Copilot (Based on `project2` Blueprint)

Local modular-monolith implementation scaffolded from [project2/Warehouse_Manager_Copilot_Blueprint](../project2/Warehouse_Manager_Copilot_Blueprint/blueprint/01-architecture.md):
- **Backend**: Python + FastAPI + LangGraph + SQLite (`backend/`)
- **LLM Gateway**: Gemini free primary + Groq free fallback (`backend/agents/gateway.py`)
- **Frontend**: React + Vite (`frontend/`)
- **Scope**: `INS-01`–`INS-10`, `ACT-11`–`ACT-30`, and `EXT-01`

## Folder Layout

```text
test/
├── backend/
│   ├── core/          # Settings (Asia/Kolkata), clock injection, typed errors
│   ├── db/            # SQLite schema, connection (PRAGMA foreign_keys=ON), seed
│   ├── models/        # Typed contracts (ok/empty/missing_data, ready/needs_input, committed/stale)
│   ├── mock_systems/  # ERP/OMS, WMS, TMS/HR, Task Desk, Outbox
│   ├── services/      # Read, Recommendation, Preparation, Approval, Execution, Context
│   ├── agents/        # Model gateway (Gemini -> Groq), Coordinator, Insights, Execution, Graph
│   └── api/           # FastAPI (/conversations, /previews/{id}/approve|reject|edit, /records, /outbox, /audit)
├── frontend/          # React UI (chat, preview lock, approve/reject/edit, records, audit)
├── tests/             # Slice 0-7 test suite
├── docs/              # Blueprint & traceability docs
├── progress.md        # Slice 0-7 milestone tracker
├── pyproject.toml
├── .env.example
└── .gitignore
```

## Quick Start (Slice 0)

```powershell
uv sync
Copy-Item .env.example .env
uv run pytest -v
uv run uvicorn backend.api.app:app --reload
```
