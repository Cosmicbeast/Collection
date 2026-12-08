# Agent Architecture Blueprint — Warehouse Manager Copilot

> **Status**: Blueprint (Design Only — No application code until blueprint is approved)  
> **Reference**: Adapted from `0xAgamy/enterprise_agent_platform` (multi-agent LangGraph + Coordinator + FastAPI + Streamlit + YAML prompts + `interrupt()`/`Command` HITL), simplified for local **SQLite** and upgraded with **universal HITL gating**, **idempotency**, and **audit logging**.

---

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    UI["frontend/app.py (Streamlit Chat UI)"] -->|"HTTP / SSE Stream"| API["apps/api/app.py (FastAPI: /agent, /hitl, /audit)"]
    API -->|"Invoke / Resume Thread"| LG["apps/agents/graph.py (LangGraph + SqliteSaver)"]

    START(("START")) --> COORD["Coordinator Agent (Plan + Follow-Up Context + Max Iter = 8)"]
    COORD -->|"01-10 Read-Only"| INS["Insights Agent (Max Iter = 3)"]
    COORD -->|"11-30 Actions"| EXE["Execution Agent (Max Iter = 4)"]

    INS --> RTOOLS["Deterministic Read Tools (insights_tools.py)"]
    RTOOLS -->|"Exact Figures & Dates"| INS
    INS -->|"Done -> Return Results"| COORD

    EXE -->|"Missing Info?"| CLARIFY["Ask Clarifying Question (END Turn)"]
    EXE -->|"All Slots Filled"| HITL{"Universal HITL Gate: interrupt(Preview)"}
    HITL -->|"Rejected"| SANITIZE["Sanitize Tool Call + Log REJECTED -> END"]
    HITL -->|"Approved"| GUARD["Guardrails: Pydantic + WH-01 Scope + Idempotency"]
    GUARD --> WTOOLS["Mock System Write Tools (ERP/WMS/TMS/Desk)"]
    WTOOLS -->|"Ref ID + Status + Audit Log"| EXE
    EXE -->|"Done -> Return Result"| COORD

    COORD -->|"Final Response"| END(("END"))
```

---

## 2. End-to-End Request Flows (Read vs. Approve vs. Reject)

```mermaid
sequenceDiagram
    actor Manager
    participant UI as Streamlit UI
    participant API as FastAPI (/agent & /hitl)
    participant Coord as Coordinator Agent
    participant Ins as Insights Agent
    participant Exe as Execution Agent
    participant Gate as HITL Gate
    participant Guard as Guardrails & Mock Tools
    participant DB as SQLite (warehouse.db)

    Note over Manager,DB: 1. Read-Only Insight (Activities 01-10)
    Manager->>UI: "Which picking bins are low on stock?"
    UI->>API: POST /agent/chat (thread_id, message)
    API->>Coord: Invoke StateGraph
    Coord->>Ins: Route READ task
    Ins->>Guard: call get_low_or_oos_skus()
    Guard->>DB: SELECT from skus, bins, inventory_batches
    DB-->>Guard: Deterministic rows
    Guard-->>Ins: JSON figures + log READ in audit_logs
    Ins-->>Coord: Answer with dates, figures, recommendation
    Coord-->>API: Stream final answer
    API-->>UI: Display insight

    Note over Manager,DB: 2. Follow-Up Action (Activities 11-30)
    Manager->>UI: "Assign replenishment for that SKU to Ravi"
    UI->>API: POST /agent/chat (thread_id, message)
    API->>Coord: Resolve context ("that SKU" from history)
    Coord->>Exe: Delegate ACTION task
    Exe->>Guard: Validate SKU, stock, bin capacity, staff_id
    Exe->>Gate: Route tool call to HITL Gate
    Gate-->>API: interrupt(ActionPreview) -> paused state saved in SqliteSaver
    API-->>UI: Render Preview Card (Approve / Reject buttons)

    alt Manager Clicks Reject
        Manager->>UI: Click Reject
        UI->>API: POST /hitl (thread_id, approved=false)
        API->>Gate: Resume with approved=false
        Gate->>DB: Insert REJECTED row in audit_logs ONLY (business tables untouched)
        Gate->>Gate: Sanitize dangling tool_call from AIMessage
        Gate-->>UI: "Action rejected. Warehouse data unchanged."
    else Manager Clicks Approve
        Manager->>UI: Click Approve
        UI->>API: POST /hitl (thread_id, approved=true)
        API->>Gate: Resume with approved=true
        Gate->>Guard: Check idempotency_key + WH-01 scope + constraints
        Guard->>DB: Persist task/change + idempotency_key + SUCCESS audit_log
        DB-->>Guard: Committed (e.g., TASK-101)
        Guard-->>Exe: Reference ID + Status
        Exe-->>Coord: Return result
        Coord-->>UI: "Replenishment task TASK-101 created (Status: OPEN)."
    end
```

---

## 3. Agent & Component Responsibilities

### A. Coordinator Agent (`apps/agents/coordinator/coordinator_agent.py`)
- **Role**: Front-door router and synthesizer.
- **Responsibilities**:
  1. Reads the latest user message and conversation history (`AgentState.messages`).
  2. Resolves follow-up references (e.g., *"that SKU"*, *"assign it to Ravi"*, *"also check dock slots"*).
  3. Produces a structured `CoordinatorAgentResponse`: `plan` (1 or more `Delegation` steps), `next_agent` (`insights_agent`, `execution_agent`, or `end`), `final_answer`, and `answer`.
  4. Handles **composite requests** (e.g., *"Check what is low and replenish it"*) by delegating to `insights_agent` first, receiving its output back, and then delegating to `execution_agent`.
- **Loop Guard**: Hard cap at `coordinator_agent.iterations <= 8`.

### B. Insights Agent (`apps/agents/insights/insights_agent.py`)
- **Role**: Strictly **read-only** analyst covering Activities `01–10`.
- **Responsibilities**:
  1. Bound **only** to read-only deterministic tools in `insights_tools.py` (physically cannot call write tools).
  2. Never calculates metrics inside the prompt—all totals, variances, percentages, capacities, and rankings come from SQL/Python functions.
  3. Always includes relevant **dates**, **exact figures**, **status**, and **actionable recommendations**.
  4. Explicitly reports empty/missing records instead of inventing numbers.
- **Loop Guard**: Hard cap at `insights_agent.iterations <= 3`.

### C. Execution Agent (`apps/agents/execution/execution_agent.py`)
- **Role**: Careful action preparer covering Activities `11–30`.
- **Responsibilities**:
  1. Checks if any required argument is missing or ambiguous (e.g., missing operator name, destination bin, or ambiguous SKU). If missing/ambiguous, asks a clarifying question **without** calling any write tool.
  2. Once all required slots are known, calls pre-validation checks (`WH-01` scope, IDs exist, positive quantity, unreserved stock, bin capacity) and emits a structured tool call.
  3. **Never executes writes directly**—every tool edge from `execution_agent` goes to `hitl_gate`.
- **Loop Guard**: Hard cap at `execution_agent.iterations <= 4`.

### D. Universal HITL Approval Gate (`apps/agents/hitl/hitl_gate.py`)
- **Key Upgrade over `0xAgamy`**: Instead of gating only one hardcoded tool (`reserve_warehouse_items`), **100% of Execution Agent actions (`11–30`)** pass through `hitl_gate`.
- **How Pause/Resume Works**:
  1. Builds a human-readable `ActionPreview` (action type, target IDs, SKU/qty/bins, owner, expected effect).
  2. Calls LangGraph `interrupt(preview_payload)`, saving state into `SqliteSaver` (`checkpoints.db`).
  3. On resume via `POST /hitl`:
     - **If `approved=True`**: Returns `Command(goto="execution_tools")` so the validated tool runs with an `idempotency_key`.
     - **If `approved=False`**: Logs a `REJECTED` event to `audit_logs` (leaving all business tables untouched), **sanitizes** the unexecuted `tool_calls` from the last `AIMessage` (preventing invalid-tool-call LLM API errors on future turns), and ends the turn cleanly.

### E. Guardrails & Mock System Layer (`apps/agents/tools/guardrails.py` & `apps/services/mock_systems/`)
Every write tool passes through a shared guardrail pipeline before committing to SQLite:
1. **Pydantic Input Validation**: Enforces types, enums, and positive quantities (`qty > 0`).
2. **Warehouse Scope Guard**: All operational reads/writes are restricted to the managed warehouse (`WH-01`); `WH-02` is permitted **only** as a transfer target/source in Activity `20`.
3. **Domain Integrity Checks**: Verifies IDs exist, checks unreserved stock (`on_hand - reserved >= qty`), checks target bin free capacity (`occupied + qty <= capacity`), and checks dock slot overlaps.
4. **Idempotency Check**: Computes/checks `idempotency_key` in `idempotency_keys` table; if already executed, returns the original Reference ID & status without creating duplicate rows.
5. **Per-Call Transactional SQLite Connection**: Uses `with get_db_connection() as conn:` (fixing `0xAgamy`'s global connection bug) with rollback on error.
6. **Simulated Tool Failure Hook**: Config flag (`SIMULATE_TOOL_FAILURE`) allows tests to trigger deterministic tool errors and confirm the copilot never claims success when a write fails.
7. **Audit Log**: Records every read/write/approval/rejection/error into `audit_logs`.

---

## 4. State & Prompt Design

### Typed `AgentState` (`apps/agents/models/agents_state.py`)
- `messages`: Annotated message history (`add_messages`)
- `thread_id`: Conversation identifier (matches `SqliteSaver` checkpoint key)
- `coordinator_agent`: `iterations`, `plan: list[Delegation]`, `next_agent`, `final_answer`
- `insights_agent`: `iterations`, `tool_calls`, `final_answer`
- `execution_agent`: `iterations`, `tool_calls`, `pending_preview`, `final_answer`
- `answer`: Final user-facing response text
- `trace_id`: Correlation ID linked to `audit_logs`

### YAML Prompts (`apps/agents/prompts/`)
- `coordinator.yml`, `insights.yml`, `execution.yml` loaded via `apps/helpers/prompt_management.py`.
- Model client configured via `apps/helpers/config.py` + `.env` (supports Gemini / OpenAI / Ollama; API keys never committed to code).

---

## 5. Decision Log (Locked Defaults)

| Decision | Choice | Reason |
| :--- | :--- | :--- |
| **API + UI Split** | Thin FastAPI (`apps/api/`) + Streamlit (`frontend/`) | Clean backend/frontend separation matching `enterprise_agent_platform` and SSE/HITL resume flow. |
| **Database & Checkpointer** | Local SQLite (`warehouse.db`) + LangGraph `SqliteSaver` (`checkpoints.db`) | Zero-setup persistence required by §5 without Postgres/Docker overhead. |
| **Action Requests (`18, 19, 20`)** | Create tracked `REQUEST` rows (`status = SUBMITTED`) without immediate `on_hand` deduction | Matches exact wording (*"raise/create/request"*) in §4 and preserves inventory auditability. |
| **Rejection Integrity** | Business tables 100% unchanged; `audit_logs` records `REJECTED` event | Satisfies *"rejected approval must leave data unchanged"* while preserving an audit trail. |
| **Time & "Today" Clock** | Configurable `DEMO_TODAY` (defaults to current local date) | Ensures `01`, `02`, `10`, and `14+` days of seed data remain valid whenever evaluated. |
