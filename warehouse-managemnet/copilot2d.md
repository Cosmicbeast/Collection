# Warehouse Manager Copilot & Real-Time 2D Digital Twin

This specification details the architecture, relational database schema, 2D floorplan visualization engine, and the 30-activity operational workflow required for the Warehouse Manager Copilot.

---

## 1. Spatial Layout Architecture

The warehouse operates on a forward-flow directional grid to eliminate cross-aisle forklift congestion:

```
┌────────────────────────────────────────────────────────────────────────┐
│                              INBOUND DOCKS                             │
│       [ Dock 1 ]           [ Dock 2 ]           [ Dock 3 ]             │
├────────────────────────────────────────────────────────────────────────┤
│                       INBOUND STAGING AREA (STG-IN)                    │
├──────────────────┬───────────────────┬─────────────────────────────────┤
│  ZONE A (Cold)   │   ZONE B (Ambient)│   ZONE C (Bulk Reserve)         │
│  [A-01]  [A-02]  │   [B-01]  [B-02]  │   [C-01]  [C-02]  [C-03]        │
│  [A-03]  [A-04]  │   [B-03]  [B-04]  │   [C-04]  [C-05]  [C-06]        │
├──────────────────┴───────────────────┴─────────────────────────────────┤
│                     ZONE P (Fast-Pick Faces / Shelves)                 │
│  [P-01]  [P-02]  [P-03]  [P-04]  [P-05]  [P-06]  [P-07]  [P-08]        │
├───────────────────────┬───────────────────────┬────────────────────────┤
│  QUARANTINE (QA-01)   │ PACKING BENCHES (PCK) │ MAINTENANCE HAZARD (M) │
│  (Damaged/Expired)    │ [Pack-1]    [Pack-2]  │ (Blocked Aisle / Fork) │
├───────────────────────┴───────────────────────┴────────────────────────┤
│                       OUTBOUND STAGING AREA (STG-OUT)                  │
├────────────────────────────────────────────────────────────────────────┤
│       [ Dock 4 ]           [ Dock 5 ]           [ Dock 6 ]             │
│                             OUTBOUND DOCKS                             │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Relational Database Schema (SQLite)

```sql
-- 1. Zones Configuration
CREATE TABLE IF NOT EXISTS zones (
    zone_id TEXT PRIMARY KEY,
    zone_name TEXT NOT NULL,
    zone_type TEXT NOT NULL CHECK (zone_type IN ('INBOUND_DOCK', 'RESERVE', 'PICK', 'QUARANTINE', 'OUTBOUND_DOCK')),
    temp_type TEXT DEFAULT 'AMBIENT' CHECK (temp_type IN ('AMBIENT', 'COLD_CHAIN')),
    is_blocked INTEGER DEFAULT 0 -- 1 = Closed due to safety/maintenance incident
);

-- 2. Physical Storage Bins (2D Grid Mapped)
CREATE TABLE IF NOT EXISTS bins (
    bin_id TEXT PRIMARY KEY,
    zone_id TEXT NOT NULL,
    x INTEGER NOT NULL,          -- Grid X coordinate (0-10)
    y INTEGER NOT NULL,          -- Grid Y coordinate (0-8)
    width INTEGER DEFAULT 1,     -- Grid width span
    height INTEGER DEFAULT 1,    -- Grid height span
    max_capacity_units INTEGER NOT NULL DEFAULT 100,
    current_units INTEGER NOT NULL DEFAULT 0,
    has_discrepancy INTEGER DEFAULT 0, -- 1 = Count mismatch flagged
    has_quarantine INTEGER DEFAULT 0,  -- 1 = Damaged/expired stock present
    FOREIGN KEY(zone_id) REFERENCES zones(zone_id)
);

-- 3. Inventory Stock Records
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_id TEXT NOT NULL,
    batch_number TEXT NOT NULL,
    bin_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    reserved_quantity INTEGER NOT NULL DEFAULT 0 CHECK (reserved_quantity >= 0),
    expiry_date DATE,
    received_date DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY(bin_id) REFERENCES bins(bin_id)
);

-- 4. Tasks & Audit Desk (Execution Agent Engine)
CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    reference_id TEXT NOT NULL,
    assignee_id TEXT,
    source_bin TEXT,
    destination_bin TEXT,
    quantity INTEGER,
    status TEXT NOT NULL CHECK (status IN ('PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'REJECTED')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 3. Real-Time 2D Digital Twin Component (`warehouse_map.py`)

```python
import sqlite3
import streamlit.components.v1 as components

def get_warehouse_layout_data(db_path: str = "warehouse.db"):
    """Pulls current spatial coordinates and condition flags directly from SQLite."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = """
    SELECT 
        b.bin_id, b.zone_id, b.x, b.y, b.width, b.height,
        b.max_capacity_units, b.current_units,
        b.has_discrepancy, b.has_quarantine,
        z.zone_name, z.is_blocked
    FROM bins b
    JOIN zones z ON b.zone_id = z.zone_id
    """
    bins = cursor.execute(query).fetchall()
    conn.close()
    return bins

def render_warehouse_2d_map(db_path: str = "warehouse.db"):
    """Generates and renders an interactive SVG layout reflecting floor status."""
    bins = get_warehouse_layout_data(db_path)
    
    CELL_SIZE = 75
    PADDING = 12
    SVG_WIDTH = 10 * (CELL_SIZE + PADDING) + 40
    SVG_HEIGHT = 8 * (CELL_SIZE + PADDING) + 60
    
    rectangles_svg = []
    
    for b in bins:
        px = 20 + b['x'] * (CELL_SIZE + PADDING)
        py = 40 + b['y'] * (CELL_SIZE + PADDING)
        pw = b['width'] * CELL_SIZE + (b['width'] - 1) * PADDING
        ph = b['height'] * CELL_SIZE + (b['height'] - 1) * PADDING
        
        utilization = (b['current_units'] / b['max_capacity_units']) if b['max_capacity_units'] > 0 else 0
        pct = int(utilization * 100)
        
        # Color mapping by condition
        if b['is_blocked']:
            bg_color = "#475569" # Hazard/Maintenance blocked
            border_color = "#DC2626"
            status_text = "MAINTENANCE"
        elif b['has_quarantine']:
            bg_color = "#7F1D1D" # Expired/Damaged stock
            border_color = "#F87171"
            status_text = "QUARANTINE"
        elif utilization >= 0.85:
            bg_color = "#EF4444" # Critical congestion
            border_color = "#B91C1C"
            status_text = f"CRITICAL ({pct}%)"
        elif utilization >= 0.70:
            bg_color = "#F59E0B" # High capacity
            border_color = "#D97706"
            status_text = f"HIGH ({pct}%)"
        elif utilization == 0:
            bg_color = "#1E293B" # Empty slot
            border_color = "#64748B"
            status_text = "EMPTY"
        else:
            bg_color = "#10B981" # Normal operating levels
            border_color = "#047857"
            status_text = f"{pct}%"

        badge_svg = ""
        if b['has_discrepancy']:
            badge_svg = f"""
            <circle cx="{px + pw - 10}" cy="{py + 10}" r="8" fill="#FACC15" stroke="#000" stroke-width="1.5"/>
            <text x="{px + pw - 10}" y="{py + 14}" font-size="11" font-weight="bold" fill="#000" text-anchor="middle">!</text>
            """

        rect_svg = f"""
        <g class="bin-group">
            <title>Bin: {b['bin_id']} ({b['zone_name']})&#10;Stock: {b['current_units']}/{b['max_capacity_units']} ({pct}%)&#10;Condition: {status_text}</title>
            <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" ry="8"
                  fill="{bg_color}" stroke="{border_color}" stroke-width="2" opacity="0.95" />
            <text x="{px + pw/2}" y="{py + ph/2 - 3}" font-size="13" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{b['bin_id']}</text>
            <text x="{px + pw/2}" y="{py + ph/2 + 14}" font-size="10" fill="#E2E8F0" text-anchor="middle">{status_text}</text>
            {badge_svg}
        </g>
        """
        rectangles_svg.append(rect_svg)

    svg_content = f"""
    <div style="background-color: #0F172A; padding: 16px; border-radius: 10px; border: 1px solid #334155; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <div style="display: flex; justify-content: space-between; align-items: center; color: #F8FAFC; margin-bottom: 12px;">
            <strong style="font-size: 15px;">Live Warehouse Floor Twin</strong>
            <div style="font-size: 11px; display: flex; gap: 10px;">
                <span style="color: #10B981;">● Normal</span>
                <span style="color: #F59E0B;">● High (&gt;70%)</span>
                <span style="color: #EF4444;">● Overfilled (&gt;85%)</span>
                <span style="color: #FACC15;">⚠️ Discrepancy</span>
                <span style="color: #DC2626;">■ Hazard</span>
            </div>
        </div>
        <svg width="100%" height="{SVG_HEIGHT}" viewBox="0 0 {SVG_WIDTH} {SVG_HEIGHT}">
            <text x="20" y="24" fill="#64748B" font-size="11" font-weight="bold">▲ NORTH: INBOUND DOCKS (DOCK-01..03)</text>
            <text x="20" y="{SVG_HEIGHT - 12}" fill="#64748B" font-size="11" font-weight="bold">▼ SOUTH: OUTBOUND DISPATCH (DOCK-04..06)</text>
            {''.join(rectangles_svg)}
        </svg>
    </div>
    """
    components.html(svg_content, height=SVG_HEIGHT + 50, scrolling=False)
```

---

## 4. Spatial Fixture Data Initializer (`seed_data.py`)

```python
import sqlite3

def seed_database(db_path: str = "warehouse.db"):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS zones")
    cur.execute("DROP TABLE IF EXISTS bins")
    cur.execute("DROP TABLE IF EXISTS tasks")

    cur.execute("""
    CREATE TABLE zones (
        zone_id TEXT PRIMARY KEY,
        zone_name TEXT NOT NULL,
        zone_type TEXT NOT NULL,
        temp_type TEXT DEFAULT 'AMBIENT',
        is_blocked INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE bins (
        bin_id TEXT PRIMARY KEY,
        zone_id TEXT NOT NULL,
        x INTEGER NOT NULL,
        y INTEGER NOT NULL,
        width INTEGER DEFAULT 1,
        height INTEGER DEFAULT 1,
        max_capacity_units INTEGER NOT NULL DEFAULT 100,
        current_units INTEGER NOT NULL DEFAULT 0,
        has_discrepancy INTEGER DEFAULT 0,
        has_quarantine INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE tasks (
        task_id TEXT PRIMARY KEY,
        task_type TEXT NOT NULL,
        reference_id TEXT NOT NULL,
        assignee_id TEXT,
        source_bin TEXT,
        destination_bin TEXT,
        quantity INTEGER,
        status TEXT NOT NULL,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    zones = [
        ('INBOUND', 'Inbound Docks', 'INBOUND_DOCK', 'AMBIENT', 0),
        ('ZONE_COLD', 'Cold Chain Vault', 'RESERVE', 'COLD_CHAIN', 0),
        ('ZONE_AMBIENT', 'Ambient Reserve', 'RESERVE', 'AMBIENT', 0),
        ('ZONE_PICK', 'High Velocity Pick', 'PICK', 'AMBIENT', 0),
        ('QUARANTINE', 'Quarantine Cage', 'QUARANTINE', 'AMBIENT', 0),
        ('ZONE_HAZARD', 'Aisle 3 Hazard', 'RESERVE', 'AMBIENT', 1),
        ('OUTBOUND', 'Outbound Dispatch', 'OUTBOUND_DOCK', 'AMBIENT', 0),
    ]
    cur.executemany("INSERT INTO zones VALUES (?,?,?,?,?)", zones)

    # Coordinated grid fixtures [bin_id, zone_id, x, y, width, height, max_cap, curr_units, has_disc, has_quar]
    bins = [
        ('DOCK-01', 'INBOUND', 1, 0, 2, 1, 100, 30, 0, 0),
        ('DOCK-02', 'INBOUND', 4, 0, 2, 1, 100, 94, 0, 0), # Critical inbound backup
        ('DOCK-03', 'INBOUND', 7, 0, 2, 1, 100, 10, 0, 0),

        ('COLD-01', 'ZONE_COLD', 1, 2, 2, 1, 80, 60, 0, 0),
        ('COLD-02', 'ZONE_COLD', 4, 2, 2, 1, 80, 20, 1, 0), # Discrepancy logged

        ('RES-01', 'ZONE_AMBIENT', 1, 3, 2, 1, 150, 145, 0, 0), # Congested >85%
        ('RES-02', 'ZONE_HAZARD',  4, 3, 2, 1, 150, 0, 0, 0),   # Hazard aisle
        ('QA-01',  'QUARANTINE',   7, 3, 2, 1, 50, 32, 0, 1),   # Quarantine stock

        ('PICK-01', 'ZONE_PICK', 0, 5, 1, 1, 50, 3, 0, 0),  # Stockout warning
        ('PICK-02', 'ZONE_PICK', 2, 5, 1, 1, 50, 42, 0, 0),
        ('PICK-03', 'ZONE_PICK', 4, 5, 1, 1, 50, 28, 0, 0),
        ('PICK-04', 'ZONE_PICK', 6, 5, 1, 1, 50, 0, 0, 0),  # Empty pick face
        ('PICK-05', 'ZONE_PICK', 8, 5, 1, 1, 50, 31, 0, 0),

        ('DOCK-04', 'OUTBOUND', 2, 7, 2, 1, 100, 89, 0, 0),
        ('DOCK-05', 'OUTBOUND', 6, 7, 2, 1, 100, 15, 0, 0),
    ]
    cur.executemany("INSERT INTO bins VALUES (?,?,?,?,?,?,?,?,?,?)", bins)

    conn.commit()
    conn.close()
    print("Warehouse seed state successfully committed.")

if __name__ == "__main__":
    seed_database()
```

---

## 5. Main Copilot UI Entrypoint (`app.py`)

```python
import streamlit as st
from warehouse_map import render_warehouse_2d_map

st.set_page_config(page_title="Warehouse Copilot & Digital Twin", layout="wide")

st.markdown("## 🏭 Distribution Center AI Copilot & Visual Twin")

col_map, col_chat = st.columns([1.1, 0.9])

with col_map:
    st.subheader("Floor Conditions")
    render_warehouse_2d_map("warehouse.db")
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Critical Bins (>85%)", "2", delta="Action Required", delta_color="inverse")
    m2.metric("Discrepancies", "1", delta="Cycle Count Due", delta_color="inverse")
    m3.metric("Blocked Hazards", "1 Zone", delta="Maintenance Aisle 3")

with col_chat:
    st.subheader("Manager Copilot Chat")
    
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Good morning. I've analyzed our warehouse floor. **DOCK-02** and **RES-01** are above 85% capacity, and **PICK-04** is completely out of stock. How would you like to proceed?"}
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Enter operational command or inquiry..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Execution Preview Flow Demonstration
        if "replenish" in prompt.lower() or "move" in prompt.lower():
            response = """
            ### ⚠️ Action Preview: Stock Replenishment
            * **Task Type:** Reserve to Pick Transfer (Activity 16)
            * **Target SKU:** SKU-104 (Beverages)
            * **Source Bin:** `RES-01` (Current: 145/150)
            * **Destination Bin:** `PICK-04` (Current: 0/50)
            * **Transfer Quantity:** 35 units
            * **Assigned Operator:** Ravi Kumar (Shift A - Active)

            *Please confirm execution. Data remains unchanged until approved.*
            """
            st.session_state.messages.append({"role": "assistant", "content": response})
            with st.chat_message("assistant"):
                st.markdown(response)
                col_btn1, col_btn2 = st.columns(2)
                if col_btn1.button("✅ Approve Task"):
                    st.success("Task TASK-8821 committed. Floor updated.")
                if col_btn2.button("❌ Deny"):
                    st.warning("Action cancelled. Database unchanged.")
```