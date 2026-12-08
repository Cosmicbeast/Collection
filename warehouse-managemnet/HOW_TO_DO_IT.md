# How to Build the Warehouse Manager Copilot (In Simple Words)

Don't look at the 30 activities and panic! Almost every single one follows the **exact same 2 patterns**. Once you understand those 2 patterns, building all 30 is just repeating the same formula with different database tables.

---

## The Big Idea (Restaurant Analogy)

Imagine you run a busy warehouse and hire **3 digital helpers**:

1. **The Front-Desk Coordinator (Router)**
   - Listens to what you type in chat.
   - Remembers what you just talked about (follow-up questions).
   - Decides: *"Is the manager asking a question, or asking to change something?"*

2. **The Detective (`Insights Agent` — Read-Only, Activities 01–10)**
   - Can **ONLY read** data. It can never edit, create, or delete anything.
   - Calls Python helper functions to get exact counts, dates, and math.
   - Explains what is happening and what you should fix first.

3. **The Careful Worker (`Execution Agent` — Write Actions, Activities 11–30)**
   - Can create tasks, schedule docks, adjust stock, etc.
   - **Golden Rule**: It is NOT allowed to save anything silently. It must always:
     1. Ask if any detail is missing (e.g., *"Which operator?"*).
     2. Show you a **Preview** of what it is about to do.
     3. Wait for you to click **Approve** or **Reject**.
     4. Save to the database **only if you approve**, then give you a receipt ID (like `TASK-104`).

---

## Key Concepts Explained Simply

### 1. Why Use SQLite Instead of Just JSON/CSV?
- CSV/JSON files get messy fast when you update rows, check bin capacity, or join orders with stock.
- **SQLite** is just **one normal file** (`warehouse.db`) built right into Python—no database server to install!
- You can inspect it easily and run clean SQL queries to update stock or check overdue orders safely.

### 2. Why Python Does the Math (Not the AI)
- **Rule**: Never ask the LLM to add, subtract, or calculate percentages from raw rows. LLMs sometimes make silly math mistakes.
- **How to do it**: Write a regular Python function like `get_picking_efficiency()` that queries SQLite, divides `units_picked / labour_hours`, and returns exact numbers:
  ```json
  {"units_per_hour": 42.5, "pick_accuracy_pct": 97.8}
  ```
- The LLM's only job is to pick the right function and explain the exact numbers in clean English.

### 3. What Are "Mock Integrations"?
- Real warehouses use big software systems:
  - **ERP / OMS** (Orders & daily targets)
  - **WMS** (Stock, bins, batches, counts, picks)
  - **TMS / HR** (Trucks, dock slots, staff & shifts)
  - **Service Desk** (Tasks, tickets, notifications)
- You do **not** connect to real external software. Instead, you write **local Python functions** (or FastAPI endpoints) that pretend to be those 4 systems and save changes into your local SQLite database.

### 4. What Is "Pydantic Validation"? (The Bouncer)
- Before any write function saves to the database, **Pydantic** checks the inputs:
  - Is quantity `> 0`?
  - Does `SKU-05` actually exist?
  - Is there enough free stock (not already reserved for another order)?
  - Does destination bin `BIN-A1` have enough free space?
  - Is the action inside your warehouse (`WH-01`)?
- If any check fails, the tool stops and returns a clear error message instead of corrupting your data.

### 5. What Is "Idempotency"? (No Double Clicks!)
- Suppose you click **Approve** or ask *"Assign unloading to Ravi"* twice by accident because of a slow screen.
- Every write action carries a unique `idempotency_key` (for example, a hash of `action + order_id + user_turn_id`).
- Before writing, the tool checks the `idempotency_keys` table:
  - If that key already ran, it does **not** insert a second row—it just returns the existing Reference ID and says *"Already processed"*.

### 6. Why "Audit Logging" Matters
- Create a simple `audit_logs` table with columns: `timestamp, agent_name, tool_name, inputs_json, decision (approved/rejected/auto_read), status (success/error), reference_id`.
- Every time an agent runs a tool or you approve/reject an action, write 1 row there. This makes debugging easy and proves your system is safe and traceable.

---

## How to Build It Without Getting Overwhelmed

**Do NOT try to write all 30 tools on Day 1.** Follow the **Vertical Slice Method**:

1. **Slice 1 (1 Insight + 1 Action)**:
   - Seed a small database (`seed.py`) with 5 SKUs and 2 staff.
   - Build Activity **04** (low stock check) + Activity **16** (create replenishment task with Approve/Reject).
   - Connect Coordinator + Streamlit UI.
   - Once you can ask *"What's low?"* -> say *"Replenish it and assign to Ravi"* -> click **Approve** -> see `TASK-001` saved in SQLite, **your architecture is 100% working!**

2. **Slice 2 (Fill Out All 10 Insights)**:
   - Expand `seed.py` to 14+ days of realistic data and exceptions.
   - Add Insights **01–10** one by one, testing each with `pytest`.

3. **Slice 3 (Fill Out Remaining Execution Tools)**:
   - Add Actions **11–30** in small batches (Inbound 11–14, Inventory 15–20, Outbound 21–26, Workforce/Tickets 27–30).
   - Notice many tools share the exact same task-creation helper!

4. **Slice 4 (Polish, Failure Tests & Docs)**:
   - Add tests for missing inputs, rejected approvals, simulated tool errors, and duplicate writes.
   - Write your README, architecture notes, AI usage log, and record a 2–3 minute demo.
