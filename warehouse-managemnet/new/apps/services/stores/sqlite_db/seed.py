"""Deterministic synthetic warehouse dataset seeder (16 days, 20 SKUs, 8 staff, D12 1-SKU-per-bin)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from apps.helpers.config import get_settings
from apps.services.stores.sqlite_db.database import get_db_connection, init_schema

ALL_TABLES = [
    "pending_approvals",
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
    "zones",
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

        # 1. Warehouses: WH-01 is managed; WH-02 is transfer partner only (per-SKU tracking).
        conn.executemany(
            "INSERT INTO warehouses (warehouse_id, name, is_managed) VALUES (?, ?, ?);",
            [
                ("WH-01", "Central Distribution Hub", 1),
                ("WH-02", "Regional Overflow Hub", 0),
            ],
        )

        # 2. Zones (spatial regions + safety/maintenance block state)
        zones_data = [
            ("Z-IN-DOCK", "WH-01", "Inbound Docks", "INBOUND_DOCK", "AMBIENT", 1, 0, 9, 1, 0),
            ("Z-RCV", "WH-01", "Inbound Staging & Receiving", "STAGING", "AMBIENT", 1, 1, 10, 1, 0),
            ("Z-COLD", "WH-01", "Cold Chain Vault", "COLD", "COLD_CHAIN", 0, 2, 8, 1, 0),
            ("Z-QRN", "WH-01", "Quarantine Cage", "QUARANTINE", "AMBIENT", 8, 2, 2, 1, 0),
            ("Z-HAZ", "WH-01", "Aisle 3 Maintenance Hazard", "HAZARD", "AMBIENT", 10, 2, 2, 1, 1),
            ("Z-RES", "WH-01", "Bulk Reserve Racks", "RESERVE", "AMBIENT", 0, 3, 12, 2, 0),
            ("Z-PICK", "WH-01", "Fast-Pick Faces", "PICK", "AMBIENT", 0, 6, 12, 2, 0),
            ("Z-OUT-DOCK", "WH-01", "Outbound Dispatch Docks", "OUTBOUND_DOCK", "AMBIENT", 1, 8, 9, 1, 0),
            ("Z-EXT", "WH-02", "Regional Overflow Reserve", "RESERVE", "AMBIENT", 0, 0, 2, 1, 0),
        ]
        conn.executemany(
            """INSERT INTO zones (
                   zone_id, warehouse_id, zone_name, zone_type, temp_type, x, y, width, height, is_blocked
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""",
            zones_data,
        )

        # 3. Bins (D12: 1 SKU per bin, separate PICK & RESERVE bins, non-overlapping 12x9 grid)
        bins_data = [
            ("BIN-RCV-01", "WH-01", "Z-RCV", "RECEIVING", 500, 120, 1, 1, 10, 1, 0, 0),
            # Cold bins (1 SKU per bin)
            ("BIN-CLD-01", "WH-01", "Z-COLD", "COLD", 120, 70, 0, 2, 2, 1, 0, 0),    # SKU-06
            ("BIN-CLD-02", "WH-01", "Z-COLD", "COLD", 120, 60, 2, 2, 2, 1, 0, 0),    # SKU-07
            ("BIN-CLD-03", "WH-01", "Z-COLD", "COLD", 100, 40, 4, 2, 2, 1, 0, 0),    # SKU-16 (35 near-expiry + 5 expired)
            ("BIN-CLD-04", "WH-01", "Z-COLD", "COLD", 100, 40, 6, 2, 2, 1, 0, 0),    # SKU-17
            ("BIN-QRN-01", "WH-01", "Z-QRN", "QUARANTINE", 150, 10, 8, 2, 2, 1, 0, 1),
            # Reserve bins (Z-RES >= 85% full: 589/641 = 91.9%)
            ("BIN-RES-01", "WH-01", "Z-RES", "RESERVE", 125, 120, 0, 3, 2, 1, 0, 0),  # SKU-02
            ("BIN-RES-02", "WH-01", "Z-RES", "RESERVE", 22, 20, 2, 3, 2, 1, 0, 0),    # SKU-01
            ("BIN-RES-03", "WH-01", "Z-RES", "RESERVE", 145, 140, 4, 3, 2, 1, 0, 0),  # SKU-08
            ("BIN-RES-04", "WH-01", "Z-RES", "RESERVE", 58, 55, 6, 3, 2, 1, 0, 0),    # SKU-10 (ageing >60d)
            ("BIN-RES-05", "WH-01", "Z-RES", "RESERVE", 32, 30, 8, 3, 2, 1, 0, 0),    # SKU-11 (ageing >60d)
            ("BIN-RES-06", "WH-01", "Z-RES", "RESERVE", 16, 14, 10, 3, 2, 1, 0, 0),   # SKU-13
            ("BIN-RES-07", "WH-01", "Z-RES", "RESERVE", 85, 80, 0, 4, 2, 1, 0, 0),    # SKU-14
            ("BIN-RES-08", "WH-01", "Z-RES", "RESERVE", 42, 40, 2, 4, 2, 1, 0, 0),    # SKU-15
            ("BIN-RES-09", "WH-01", "Z-RES", "RESERVE", 28, 25, 4, 4, 2, 1, 0, 0),    # SKU-19
            ("BIN-RES-10", "WH-01", "Z-RES", "RESERVE", 68, 65, 6, 4, 2, 1, 0, 0),    # SKU-20
            ("BIN-RES-11", "WH-01", "Z-RES", "RESERVE", 20, 0, 8, 4, 2, 1, 0, 0),     # Empty dynamic reserve slot (D19)
            # Pick bins (1 SKU per bin, home pick faces)
            ("BIN-PK-01", "WH-01", "Z-PICK", "PICKING", 100, 12, 0, 6, 2, 1, 1, 0),   # SKU-01 (CNT-001)
            ("BIN-PK-02", "WH-01", "Z-PICK", "PICKING", 100, 8, 2, 6, 2, 1, 0, 0),    # SKU-02 (low picking)
            ("BIN-PK-03", "WH-01", "Z-PICK", "PICKING", 220, 180, 4, 6, 2, 1, 0, 0),  # SKU-03
            ("BIN-PK-04", "WH-01", "Z-PICK", "PICKING", 100, 50, 6, 6, 2, 1, 0, 0),   # SKU-04
            ("BIN-PK-05", "WH-01", "Z-PICK", "PICKING", 120, 0, 8, 6, 2, 1, 0, 0),    # SKU-05 (OOS)
            ("BIN-PK-06", "WH-01", "Z-PICK", "PICKING", 80, 45, 10, 6, 2, 1, 0, 0),   # SKU-09
            ("BIN-PK-07", "WH-01", "Z-PICK", "PICKING", 60, 18, 0, 7, 2, 1, 0, 0),    # SKU-12
            ("BIN-PK-08", "WH-01", "Z-PICK", "PICKING", 60, 11, 2, 7, 2, 1, 1, 0),    # SKU-18 (CNT-002)
            # WH-02 overflow partner bin
            ("BIN-WH2-01", "WH-02", "Z-EXT", "RESERVE", 500, 100, 0, 0, 2, 1, 0, 0),
        ]
        conn.executemany(
            """INSERT INTO bins (
                   bin_id, warehouse_id, zone, bin_type, capacity_units, occupied_units,
                   x, y, width, height, has_discrepancy, has_quarantine
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""",
            bins_data,
        )

        # 4. Docks (North Inbound y=0, South Outbound y=8)
        conn.executemany(
            "INSERT INTO docks (dock_id, warehouse_id, dock_type, x, y, width, height) VALUES (?, ?, ?, ?, ?, ?, ?);",
            [
                ("DOCK-IN-01", "WH-01", "INBOUND", 1, 0, 4, 1),
                ("DOCK-IN-02", "WH-01", "INBOUND", 6, 0, 4, 1),
                ("DOCK-OUT-01", "WH-01", "OUTBOUND", 1, 8, 4, 1),
                ("DOCK-OUT-02", "WH-01", "OUTBOUND", 6, 8, 4, 1),
            ],
        )

        # 5. 20 SKUs with home_pick_bin_id (D19 hybrid slotting)
        sku_rows = [
            ("SKU-01", "Barcode Scanner Pro", 40, "units", "BIN-PK-01"),
            ("SKU-02", "Thermal Label Roll 4x6", 50, "rolls", "BIN-PK-02"),
            ("SKU-03", "Corrugated Box Medium", 100, "boxes", "BIN-PK-03"),
            ("SKU-04", "Stretch Film Wrap 18in", 30, "rolls", "BIN-PK-04"),
            ("SKU-05", "Heavy Duty Packing Tape", 60, "rolls", "BIN-PK-05"),
            ("SKU-06", "Cold-Pack Gel Brick", 40, "units", "BIN-CLD-01"),
            ("SKU-07", "Insulated Mailer Liner", 35, "units", "BIN-CLD-02"),
            ("SKU-08", "Pallet Corner Protector", 80, "units", None),
            ("SKU-09", "RFID Asset Tag Pack", 25, "packs", "BIN-PK-06"),
            ("SKU-10", "Safety Vest Hi-Vis L", 20, "units", None),
            ("SKU-11", "Steel Toe Boot Size 9", 15, "pairs", None),
            ("SKU-12", "Handheld RF Terminal", 10, "units", "BIN-PK-07"),
            ("SKU-13", "Shrink Wrap Gun", 8, "units", None),
            ("SKU-14", "Plastic Tote Bin 50L", 30, "units", None),
            ("SKU-15", "Bubble Cushion Roll", 25, "rolls", None),
            ("SKU-16", "Organic Protein Bar Case", 20, "cases", "BIN-CLD-03"),
            ("SKU-17", "Electrolyte Drink Crate", 25, "crates", "BIN-CLD-04"),
            ("SKU-18", "Lithium Battery Pack 18V", 15, "units", "BIN-PK-08"),
            ("SKU-19", "Hydraulic Jack Oil 1L", 12, "bottles", None),
            ("SKU-20", "Anti-Static ESD Bag Pack", 30, "packs", None),
        ]
        conn.executemany(
            "INSERT INTO skus (sku_id, name, min_stock_level, unit, home_pick_bin_id) VALUES (?, ?, ?, ?, ?);",
            sku_rows,
        )

        # 6. Inventory Batches (1 SKU per bin, multiple batches allowed, includes expired + near-expiry + >60d ageing)
        batches = [
            ("BAT-001", "SKU-01", "BIN-PK-01", 12, 4, (today - timedelta(days=12)).isoformat(), None, "PASSED"),
            ("BAT-002", "SKU-01", "BIN-RES-02", 20, 0, (today - timedelta(days=14)).isoformat(), None, "PASSED"),
            ("BAT-003", "SKU-02", "BIN-PK-02", 8, 2, (today - timedelta(days=10)).isoformat(), None, "PASSED"),
            ("BAT-004", "SKU-02", "BIN-RES-01", 120, 0, (today - timedelta(days=15)).isoformat(), None, "PASSED"),
            ("BAT-005", "SKU-03", "BIN-PK-03", 180, 20, (today - timedelta(days=8)).isoformat(), None, "PASSED"),
            ("BAT-006", "SKU-04", "BIN-PK-04", 50, 5, (today - timedelta(days=9)).isoformat(), None, "PASSED"),
            ("BAT-007", "SKU-05", "BIN-PK-05", 0, 0, (today - timedelta(days=20)).isoformat(), None, "PASSED"),
            ("BAT-008", "SKU-06", "BIN-CLD-01", 70, 10, (today - timedelta(days=7)).isoformat(), (today + timedelta(days=90)).isoformat(), "PASSED"),
            ("BAT-009", "SKU-07", "BIN-CLD-02", 60, 0, (today - timedelta(days=11)).isoformat(), (today + timedelta(days=75)).isoformat(), "PASSED"),
            ("BAT-010", "SKU-08", "BIN-RES-03", 140, 10, (today - timedelta(days=6)).isoformat(), None, "PASSED"),
            ("BAT-011", "SKU-09", "BIN-PK-06", 45, 5, (today - timedelta(days=5)).isoformat(), None, "PASSED"),
            ("BAT-012", "SKU-10", "BIN-RES-04", 55, 0, (today - timedelta(days=65)).isoformat(), None, "PASSED"),  # Ageing > 60d
            ("BAT-013", "SKU-11", "BIN-RES-05", 30, 0, (today - timedelta(days=72)).isoformat(), None, "PASSED"),  # Ageing > 60d
            ("BAT-014", "SKU-12", "BIN-PK-07", 18, 2, (today - timedelta(days=4)).isoformat(), None, "PASSED"),
            ("BAT-015", "SKU-13", "BIN-RES-06", 14, 0, (today - timedelta(days=4)).isoformat(), None, "PASSED"),
            ("BAT-016", "SKU-14", "BIN-RES-07", 80, 10, (today - timedelta(days=3)).isoformat(), None, "PASSED"),
            ("BAT-017", "SKU-15", "BIN-RES-08", 40, 0, (today - timedelta(days=6)).isoformat(), None, "PASSED"),
            ("BAT-018", "SKU-16", "BIN-CLD-03", 35, 5, (today - timedelta(days=25)).isoformat(), (today + timedelta(days=5)).isoformat(), "PASSED"),
            ("BAT-024", "SKU-16", "BIN-CLD-03", 5, 0, (today - timedelta(days=40)).isoformat(), (today - timedelta(days=2)).isoformat(), "PASSED"),  # Expired
            ("BAT-019", "SKU-17", "BIN-CLD-04", 40, 0, (today - timedelta(days=20)).isoformat(), (today + timedelta(days=10)).isoformat(), "PASSED"),
            ("BAT-020", "SKU-18", "BIN-PK-08", 11, 2, (today - timedelta(days=9)).isoformat(), None, "PASSED"),
            ("BAT-021", "SKU-19", "BIN-RES-09", 25, 0, (today - timedelta(days=12)).isoformat(), None, "PASSED"),
            ("BAT-022", "SKU-20", "BIN-RES-10", 65, 5, (today - timedelta(days=8)).isoformat(), None, "PASSED"),
            ("BAT-023", "SKU-04", "BIN-WH2-01", 100, 0, (today - timedelta(days=15)).isoformat(), None, "PASSED"),
        ]
        conn.executemany(
            """INSERT INTO inventory_batches
               (batch_id, sku_id, bin_id, on_hand_qty, reserved_qty, received_date, expiry_date, qc_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?);""",
            batches,
        )

        # 7. 8 Staff members (D9/D10: explicit skills + MORNING/EVENING shifts)
        staff_rows = [
            ("STF-01", "Ravi Kumar", "OPERATOR", "UNLOADING,PUTAWAY,REPLENISHMENT,PICKING,PACKING,CYCLE_COUNT,DISPATCH", "MORNING", 1, "AVAILABLE"),
            ("STF-02", "Anita Sharma", "OPERATOR", "UNLOADING,PUTAWAY,REPLENISHMENT,PICKING,PACKING", "MORNING", 1, "AVAILABLE"),
            ("STF-03", "Vikram Patel", "OPERATOR", "PICKING,PACKING,DISPATCH,REPLENISHMENT", "EVENING", 1, "AVAILABLE"),
            ("STF-04", "Meera Nair", "QC_INSPECTOR", "QC,CYCLE_COUNT,INSPECTION", "MORNING", 1, "AVAILABLE"),
            ("STF-05", "Arjun Verma", "OPERATOR", "UNLOADING,PUTAWAY,PICKING,DISPATCH", "EVENING", 1, "AVAILABLE"),
            ("STF-06", "Priya Iyer", "SUPERVISOR", "SUPERVISOR,ESCALATION,CYCLE_COUNT,QC,PICKING,PACKING,PUTAWAY,REPLENISHMENT,UNLOADING,DISPATCH,MAINTENANCE,SAFETY", "MORNING", 1, "AVAILABLE"),
            ("STF-07", "Karan Singh", "MAINTENANCE", "MAINTENANCE,SAFETY,INSPECTION", "MORNING", 1, "AVAILABLE"),
            ("STF-08", "Neha Joshi", "OPERATOR", "PICKING,PACKING,PUTAWAY,REPLENISHMENT,SHIFT_COVERAGE", "EVENING", 1, "AVAILABLE"),
        ]
        conn.executemany(
            "INSERT INTO staff (staff_id, name, role, skills, shift_name, active, availability) VALUES (?, ?, ?, ?, ?, ?, ?);",
            staff_rows,
        )

        # 8. 16 days of daily volume targets, POs, deliveries, outbound orders, pick logs & shipments
        fast_skus = [
            "SKU-01", "SKU-02", "SKU-03", "SKU-04", "SKU-06", "SKU-07",
            "SKU-08", "SKU-09", "SKU-12", "SKU-13", "SKU-14", "SKU-15",
        ]
        for offset in range(15, 0, -1):
            d = today - timedelta(days=offset)
            d_str = d.isoformat()
            conn.execute(
                "INSERT INTO daily_volume_targets (target_date, planned_receiving_units, planned_dispatch_units) VALUES (?, ?, ?);",
                (d_str, 200, 180),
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
        conn.executemany(
            "INSERT INTO outbound_orders (order_id, sku_id, ordered_qty, dispatch_deadline, priority, status) VALUES (?, ?, ?, ?, ?, ?);",
            [
                ("ORD-RISK-1", "SKU-05", 40, f"{today_str}T17:00:00", "HIGH", "PENDING"),
                ("ORD-RISK-2", "SKU-03", 50, f"{today_str}T15:00:00", "URGENT", "PICKING"),
            ],
        )
        conn.executemany(
            "INSERT INTO stock_counts (count_id, sku_id, bin_id, expected_qty, counted_qty, counted_at, verified) VALUES (?, ?, ?, ?, ?, ?, ?);",
            [
                ("CNT-001", "SKU-01", "BIN-PK-01", 15, 12, (today - timedelta(days=1)).isoformat(), 1),
                ("CNT-002", "SKU-18", "BIN-PK-08", 14, 11, today_str, 0),
            ],
        )

        # D10: Morning 06:00-14:00 & Evening 14:00-22:00 (7.0 productive hours per shift)
        conn.executemany(
            "INSERT INTO shifts (shift_id, staff_id, shift_date, shift_name, capacity_hours, assigned_hours, status) VALUES (?, ?, ?, ?, ?, ?, ?);",
            [
                ("SHF-M1", "STF-01", today_str, "MORNING", 7.0, 5.5, "SCHEDULED"),
                ("SHF-M2", "STF-02", today_str, "MORNING", 7.0, 6.0, "SCHEDULED"),
                ("SHF-E1", "STF-03", today_str, "EVENING", 7.0, 9.5, "OVERLOADED"),
                ("SHF-E2", "STF-05", today_str, "EVENING", 7.0, 8.5, "UNDERSTAFFED"),
            ],
        )

        now_iso = datetime.combine(today, datetime.min.time()).isoformat()
        conn.execute(
            """INSERT INTO tasks
               (task_id, task_type, ref_id, sku_id, source_bin_id, dest_bin_id, qty, description,
                payload_json, owner_staff_id, priority, due_date, status, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);""",
            (
                "TASK-000",
                "CYCLE_COUNT",
                "CNT-002",
                "SKU-18",
                "BIN-PK-08",
                None,
                None,
                "Verify stock count discrepancy CNT-002 for SKU-18 in BIN-PK-08",
                "{}",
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
        zone_cnt = conn.execute("SELECT COUNT(*) FROM zones;").fetchone()[0]
        max_date = conn.execute("SELECT MAX(target_date) FROM daily_volume_targets;").fetchone()[0]

    if sku_cnt == 0 or zone_cnt == 0 or (not settings.demo_today and max_date != today.isoformat()):
        seed_database(db_path=target_db, reference_today=today)
