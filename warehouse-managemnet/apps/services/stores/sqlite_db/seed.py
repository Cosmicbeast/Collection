"""Deterministic synthetic warehouse dataset seeder (16 days, 20 SKUs, 8 staff, realistic exceptions)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from apps.helpers.config import get_settings
from apps.services.stores.sqlite_db.database import get_db_connection, init_schema

ALL_TABLES = [
    "audit_logs",
    "idempotency_keys",
    "notifications",
    "tickets",
    "tasks",
    "shifts",
    "stock_requests",
    "stock_counts",
    "dock_appointments",
    "shipments",
    "pick_logs",
    "staff",
    "outbound_orders",
    "gr_discrepancies",
    "deliveries",
    "purchase_orders",
    "inventory_batches",
    "skus",
    "docks",
    "bins",
    "warehouses",
    "daily_volume_targets",
]


def seed_database(db_path: Path | None = None, reference_today: date | None = None) -> dict[str, int]:
    """Reset and populate the SQLite database with coherent 16-day warehouse data."""
    today = reference_today or get_settings().effective_today
    init_schema(db_path)

    with get_db_connection(db_path) as conn:
        for table in ALL_TABLES:
            conn.execute(f"DELETE FROM {table};")

        # 1. Warehouses: WH-01 is managed; WH-02 is transfer partner only.
        conn.executemany(
            "INSERT INTO warehouses (warehouse_id, name, is_managed) VALUES (?, ?, ?);",
            [
                ("WH-01", "Central Distribution Hub", 1),
                ("WH-02", "Regional Overflow Hub", 0),
            ],
        )

        # 2. Bins (picking, reserve, receiving, cold, quarantine + WH-02 transfer bin)
        bins_data = [
            ("BIN-RCV-01", "WH-01", "Z-RCV", "RECEIVING", 500, 120),
            ("BIN-PK-01", "WH-01", "Z-PICK", "PICKING", 100, 12),   # Low picking stock for SKU-01
            ("BIN-PK-02", "WH-01", "Z-PICK", "PICKING", 100, 8),    # Low picking stock for SKU-02
            ("BIN-PK-03", "WH-01", "Z-PICK", "PICKING", 100, 65),
            ("BIN-PK-04", "WH-01", "Z-PICK", "PICKING", 100, 50),
            ("BIN-PK-05", "WH-01", "Z-PICK", "PICKING", 120, 0),    # OOS SKU-05
            ("BIN-RES-01", "WH-01", "Z-RES", "RESERVE", 400, 360),  # 90% full zone Z-RES
            ("BIN-RES-02", "WH-01", "Z-RES", "RESERVE", 400, 355),  # 88.75% full zone Z-RES
            ("BIN-CLD-01", "WH-01", "Z-COLD", "COLD", 200, 110),
            ("BIN-QRN-01", "WH-01", "Z-QRN", "QUARANTINE", 150, 10),
            ("BIN-WH2-01", "WH-02", "Z-EXT", "RESERVE", 500, 100),
        ]
        conn.executemany(
            "INSERT INTO bins (bin_id, warehouse_id, zone, bin_type, capacity_units, occupied_units) VALUES (?, ?, ?, ?, ?, ?);",
            bins_data,
        )

        # 3. Docks
        conn.executemany(
            "INSERT INTO docks (dock_id, warehouse_id, dock_type) VALUES (?, ?, ?);",
            [
                ("DOCK-IN-01", "WH-01", "INBOUND"),
                ("DOCK-IN-02", "WH-01", "INBOUND"),
                ("DOCK-OUT-01", "WH-01", "OUTBOUND"),
                ("DOCK-OUT-02", "WH-01", "OUTBOUND"),
            ],
        )

        # 4. 20 SKUs
        sku_rows = []
        sku_names = [
            ("SKU-01", "Barcode Scanner Pro", 40, "units"),
            ("SKU-02", "Thermal Label Roll 4x6", 50, "rolls"),
            ("SKU-03", "Corrugated Box Medium", 100, "boxes"),
            ("SKU-04", "Stretch Film Wrap 18in", 30, "rolls"),
            ("SKU-05", "Heavy Duty Packing Tape", 60, "rolls"),
            ("SKU-06", "Cold-Pack Gel Brick", 40, "units"),
            ("SKU-07", "Insulated Mailer Liner", 35, "units"),
            ("SKU-08", "Pallet Corner Protector", 80, "units"),
            ("SKU-09", "RFID Asset Tag Pack", 25, "packs"),
            ("SKU-10", "Safety Vest Hi-Vis L", 20, "units"),
            ("SKU-11", "Steel Toe Boot Size 9", 15, "pairs"),
            ("SKU-12", "Handheld RF Terminal", 10, "units"),
            ("SKU-13", "Shrink Wrap Gun", 8, "units"),
            ("SKU-14", "Plastic Tote Bin 50L", 30, "units"),
            ("SKU-15", "Bubble Cushion Roll", 25, "rolls"),
            ("SKU-16", "Organic Protein Bar Case", 20, "cases"),
            ("SKU-17", "Electrolyte Drink Crate", 25, "crates"),
            ("SKU-18", "Lithium Battery Pack 18V", 15, "units"),
            ("SKU-19", "Hydraulic Jack Oil 1L", 12, "bottles"),
            ("SKU-20", "Anti-Static ESD Bag Pack", 30, "packs"),
        ]
        for s in sku_names:
            sku_rows.append(s)
        conn.executemany("INSERT INTO skus (sku_id, name, min_stock_level, unit) VALUES (?, ?, ?, ?);", sku_rows)

        # 5. Inventory Batches (includes low picking bins with reserve stock, OOS, near-expiry, ageing)
        batches = [
            # SKU-01: only 12 in picking bin (below min 40 overall? No, let's make SKU-01 total low OR picking low + reserve available!)
            # Make SKU-01 total = 32 (below min 40: 12 in PICK, 20 in RESERVE) -> both OOS/low AND replenishable!
            ("BAT-001", "SKU-01", "BIN-PK-01", 12, 4, (today - timedelta(days=12)).isoformat(), None, "PASSED"),
            ("BAT-002", "SKU-01", "BIN-RES-01", 20, 0, (today - timedelta(days=14)).isoformat(), None, "PASSED"),
            # SKU-02: 8 in picking (reserved 2 -> 6 avail), 120 in reserve -> total 126 >= 50, BUT picking bin is critically low!
            ("BAT-003", "SKU-02", "BIN-PK-02", 8, 2, (today - timedelta(days=10)).isoformat(), None, "PASSED"),
            ("BAT-004", "SKU-02", "BIN-RES-01", 120, 0, (today - timedelta(days=15)).isoformat(), None, "PASSED"),
            # SKU-03, SKU-04 healthy
            ("BAT-005", "SKU-03", "BIN-PK-03", 180, 20, (today - timedelta(days=8)).isoformat(), None, "PASSED"),
            ("BAT-006", "SKU-04", "BIN-PK-04", 50, 5, (today - timedelta(days=9)).isoformat(), None, "PASSED"),
            # SKU-05: completely out of stock (0 on hand)
            ("BAT-007", "SKU-05", "BIN-PK-05", 0, 0, (today - timedelta(days=20)).isoformat(), None, "PASSED"),
            # SKU-06 & SKU-07 cold chain
            ("BAT-008", "SKU-06", "BIN-CLD-01", 70, 10, (today - timedelta(days=7)).isoformat(), (today + timedelta(days=90)).isoformat(), "PASSED"),
            ("BAT-009", "SKU-07", "BIN-CLD-01", 60, 0, (today - timedelta(days=11)).isoformat(), (today + timedelta(days=75)).isoformat(), "PASSED"),
            # SKU-08..SKU-15 healthy in reserve/picking
            ("BAT-010", "SKU-08", "BIN-RES-01", 140, 10, (today - timedelta(days=6)).isoformat(), None, "PASSED"),
            ("BAT-011", "SKU-09", "BIN-PK-03", 45, 5, (today - timedelta(days=5)).isoformat(), None, "PASSED"),
            ("BAT-012", "SKU-10", "BIN-RES-02", 55, 0, (today - timedelta(days=52)).isoformat(), None, "PASSED"),  # Ageing/slow
            ("BAT-013", "SKU-11", "BIN-RES-02", 30, 0, (today - timedelta(days=60)).isoformat(), None, "PASSED"),  # Ageing/slow
            ("BAT-014", "SKU-12", "BIN-PK-04", 18, 2, (today - timedelta(days=4)).isoformat(), None, "PASSED"),
            ("BAT-015", "SKU-13", "BIN-PK-04", 14, 0, (today - timedelta(days=4)).isoformat(), None, "PASSED"),
            ("BAT-016", "SKU-14", "BIN-RES-01", 80, 10, (today - timedelta(days=3)).isoformat(), None, "PASSED"),
            ("BAT-017", "SKU-15", "BIN-RES-02", 40, 0, (today - timedelta(days=6)).isoformat(), None, "PASSED"),
            # SKU-16 & SKU-17 near expiry
            ("BAT-018", "SKU-16", "BIN-CLD-01", 35, 5, (today - timedelta(days=25)).isoformat(), (today + timedelta(days=5)).isoformat(), "PASSED"),
            ("BAT-019", "SKU-17", "BIN-CLD-01", 40, 0, (today - timedelta(days=20)).isoformat(), (today + timedelta(days=10)).isoformat(), "PASSED"),
            # SKU-18 below minimum (min 15, only 9 available)
            ("BAT-020", "SKU-18", "BIN-PK-03", 11, 2, (today - timedelta(days=9)).isoformat(), None, "PASSED"),
            # SKU-19 & SKU-20 healthy + WH-02 reserve
            ("BAT-021", "SKU-19", "BIN-RES-02", 25, 0, (today - timedelta(days=12)).isoformat(), None, "PASSED"),
            ("BAT-022", "SKU-20", "BIN-RES-02", 65, 5, (today - timedelta(days=8)).isoformat(), None, "PASSED"),
            ("BAT-023", "SKU-04", "BIN-WH2-01", 100, 0, (today - timedelta(days=15)).isoformat(), None, "PASSED"),
        ]
        conn.executemany(
            """INSERT INTO inventory_batches
               (batch_id, sku_id, bin_id, on_hand_qty, reserved_qty, received_date, expiry_date, qc_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?);""",
            batches,
        )

        # 6. 8 Staff members with explicit availability status
        staff_rows = [
            ("STF-01", "Ravi Kumar", "OPERATOR", 1, "AVAILABLE"),
            ("STF-02", "Anita Sharma", "OPERATOR", 1, "AVAILABLE"),
            ("STF-03", "Vikram Patel", "OPERATOR", 1, "AVAILABLE"),
            ("STF-04", "Meera Nair", "QC_INSPECTOR", 1, "AVAILABLE"),
            ("STF-05", "Arjun Verma", "OPERATOR", 1, "AVAILABLE"),
            ("STF-06", "Priya Iyer", "SUPERVISOR", 1, "AVAILABLE"),
            ("STF-07", "Karan Singh", "MAINTENANCE", 1, "AVAILABLE"),
            ("STF-08", "Neha Joshi", "OPERATOR", 1, "AVAILABLE"),
        ]
        conn.executemany(
            "INSERT INTO staff (staff_id, name, role, active, availability) VALUES (?, ?, ?, ?, ?);",
            staff_rows,
        )

        # 7. 16 days of daily volume targets, purchase orders, deliveries, outbound orders, pick logs & shipments
        fast_skus = [
            "SKU-01", "SKU-02", "SKU-03", "SKU-04", "SKU-06", "SKU-07",
            "SKU-08", "SKU-09", "SKU-12", "SKU-13", "SKU-14", "SKU-15",
        ]
        for offset in range(15, 0, -1):
            d = today - timedelta(days=offset)
            d_str = d.isoformat()
            planned_rcv = 200
            planned_dsp = 180
            conn.execute(
                "INSERT INTO daily_volume_targets (target_date, planned_receiving_units, planned_dispatch_units) VALUES (?, ?, ?);",
                (d_str, planned_rcv, planned_dsp),
            )

            po_id = f"PO-{100 + offset}"
            deliv_id = f"DEL-{100 + offset}"
            sku_pick = fast_skus[offset % len(fast_skus)]
            rcv_qty = 165 if offset == 1 else 205
            conn.execute(
                "INSERT INTO purchase_orders (po_id, sku_id, ordered_qty, due_date, status) VALUES (?, ?, ?, ?, ?);",
                (po_id, sku_pick, rcv_qty, d_str, "RECEIVED"),
            )
            conn.execute(
                "INSERT INTO deliveries (delivery_id, po_id, carrier, expected_at, actual_at, status) VALUES (?, ?, ?, ?, ?, ?);",
                (deliv_id, po_id, "BlueDart Freight", f"{d_str}T09:00:00", f"{d_str}T09:20:00", "COMPLETED"),
            )

            ord_id = f"ORD-{200 + offset}"
            dsp_qty = 150 if offset == 1 else 185
            picked_qty = dsp_qty - 4 if offset in (1, 2) else dsp_qty
            conn.execute(
                "INSERT INTO outbound_orders (order_id, sku_id, ordered_qty, dispatch_deadline, priority, status) VALUES (?, ?, ?, ?, ?, ?);",
                (ord_id, sku_pick, dsp_qty, f"{d_str}T18:00:00", "NORMAL", "SHIPPED"),
            )
            conn.execute(
                "INSERT INTO pick_logs (pick_id, order_id, staff_id, picked_qty, expected_qty, labour_hours, picked_at) VALUES (?, ?, ?, ?, ?, ?, ?);",
                (f"PCK-{200 + offset}", ord_id, "STF-01" if offset % 2 else "STF-02", picked_qty, dsp_qty, 3.5, f"{d_str}T15:00:00"),
            )
            conn.execute(
                "INSERT INTO shipments (shipment_id, order_id, carrier, handover_ref, dispatched_at, status) VALUES (?, ?, ?, ?, ?, ?);",
                (f"SHP-{200 + offset}", ord_id, "Delhivery Express", f"HND-{200 + offset}", f"{d_str}T17:30:00", "HANDED_OVER"),
            )

        # Today's targets & deliveries (1 OVERDUE, 1 SCHEDULED today)
        today_str = today.isoformat()
        conn.execute(
            "INSERT INTO daily_volume_targets (target_date, planned_receiving_units, planned_dispatch_units) VALUES (?, ?, ?);",
            (today_str, 220, 200),
        )
        conn.executemany(
            "INSERT INTO purchase_orders (po_id, sku_id, ordered_qty, due_date, status) VALUES (?, ?, ?, ?, ?);",
            [
                ("PO-TODAY-1", "SKU-01", 80, today_str, "OPEN"),
                ("PO-TODAY-2", "SKU-05", 100, today_str, "OPEN"),
            ],
        )
        conn.executemany(
            "INSERT INTO deliveries (delivery_id, po_id, carrier, expected_at, actual_at, status) VALUES (?, ?, ?, ?, ?, ?);",
            [
                ("DEL-TODAY-1", "PO-TODAY-1", "FedEx Supply", f"{today_str}T07:30:00", None, "OVERDUE"),
                ("DEL-TODAY-2", "PO-TODAY-2", "DHL Freight", f"{today_str}T16:30:00", None, "SCHEDULED"),
            ],
        )

        # Outbound orders due today (at-risk orders)
        conn.executemany(
            "INSERT INTO outbound_orders (order_id, sku_id, ordered_qty, dispatch_deadline, priority, status) VALUES (?, ?, ?, ?, ?, ?);",
            [
                ("ORD-RISK-1", "SKU-05", 40, f"{today_str}T17:00:00", "HIGH", "PENDING"),   # OOS SKU-05
                ("ORD-RISK-2", "SKU-03", 50, f"{today_str}T16:00:00", "URGENT", "PICKING"), # Approaching deadline
            ],
        )

        # Stock count discrepancies
        conn.executemany(
            "INSERT INTO stock_counts (count_id, sku_id, bin_id, expected_qty, counted_qty, counted_at, verified) VALUES (?, ?, ?, ?, ?, ?, ?);",
            [
                ("CNT-001", "SKU-01", "BIN-PK-01", 15, 12, (today - timedelta(days=1)).isoformat(), 1),
                ("CNT-002", "SKU-18", "BIN-PK-03", 14, 11, today_str, 0),
            ],
        )

        # Shifts for today (1 overloaded afternoon shift, 1 understaffed night shift)
        conn.executemany(
            "INSERT INTO shifts (shift_id, staff_id, shift_date, shift_name, capacity_hours, assigned_hours, status) VALUES (?, ?, ?, ?, ?, ?, ?);",
            [
                ("SHF-M1", "STF-01", today_str, "MORNING", 8.0, 6.5, "SCHEDULED"),
                ("SHF-M2", "STF-02", today_str, "MORNING", 8.0, 7.0, "SCHEDULED"),
                ("SHF-A1", "STF-03", today_str, "AFTERNOON", 8.0, 11.5, "OVERLOADED"),
                ("SHF-N1", "STF-05", today_str, "NIGHT", 8.0, 10.5, "UNDERSTAFFED"),
            ],
        )

        # Sample open task with description & due_date
        now_iso = datetime.combine(today, datetime.min.time()).isoformat()
        conn.execute(
            """INSERT INTO tasks
               (task_id, task_type, ref_id, sku_id, source_bin_id, dest_bin_id, qty, description,
                owner_staff_id, priority, due_date, status, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""",
            (
                "TASK-000",
                "CYCLE_COUNT",
                "CNT-002",
                "SKU-18",
                "BIN-PK-03",
                None,
                None,
                "Verify stock count discrepancy CNT-002 for SKU-18 in BIN-PK-03",
                "STF-04",
                "HIGH",
                today_str,
                "OPEN",
                "Initial seeded discrepancy check",
                now_iso,
                now_iso,
            ),
        )

    return {"skus": len(sku_rows), "staff": len(staff_rows), "bins": len(bins_data), "warehouses": 2}


def ensure_database_current(db_path: Path | None = None) -> None:
    """Initialize schema and seed (or roll forward when unpinned demo dates cross midnight)."""
    settings = get_settings()
    target_db = db_path or settings.resolved_db_path
    today = settings.effective_today
    if not target_db.exists():
        seed_database(db_path=target_db, reference_today=today)
        return

    init_schema(target_db)
    with get_db_connection(target_db) as conn:
        sku_cnt = conn.execute("SELECT COUNT(*) FROM skus;").fetchone()[0]
        max_date = conn.execute("SELECT MAX(target_date) FROM daily_volume_targets;").fetchone()[0]

    # When DEMO_TODAY is not pinned and calendar date advances past the seeded horizon, re-seed for today.
    if sku_cnt == 0 or (not settings.demo_today and max_date != today.isoformat()):
        seed_database(db_path=target_db, reference_today=today)
