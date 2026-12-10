PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    is_managed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS zones (
    zone_id TEXT PRIMARY KEY,
    warehouse_id TEXT NOT NULL REFERENCES warehouses(warehouse_id),
    zone_name TEXT NOT NULL,
    zone_type TEXT NOT NULL CHECK (zone_type IN ('INBOUND_DOCK', 'STAGING', 'RESERVE', 'PICK', 'COLD', 'QUARANTINE', 'HAZARD', 'OUTBOUND_DOCK')),
    temp_type TEXT NOT NULL DEFAULT 'AMBIENT' CHECK (temp_type IN ('AMBIENT', 'COLD_CHAIN')),
    x INTEGER NOT NULL DEFAULT 0,
    y INTEGER NOT NULL DEFAULT 0,
    width INTEGER NOT NULL DEFAULT 1,
    height INTEGER NOT NULL DEFAULT 1,
    is_blocked INTEGER NOT NULL DEFAULT 0 CHECK (is_blocked IN (0, 1))
);

CREATE TABLE IF NOT EXISTS bins (
    bin_id TEXT PRIMARY KEY,
    warehouse_id TEXT NOT NULL REFERENCES warehouses(warehouse_id),
    zone TEXT NOT NULL,
    bin_type TEXT NOT NULL CHECK (bin_type IN ('RECEIVING', 'PICKING', 'RESERVE', 'COLD', 'QUARANTINE')),
    capacity_units INTEGER NOT NULL CHECK (capacity_units > 0),
    occupied_units INTEGER NOT NULL DEFAULT 0 CHECK (occupied_units >= 0 AND occupied_units <= capacity_units),
    x INTEGER NOT NULL DEFAULT 0,
    y INTEGER NOT NULL DEFAULT 0,
    width INTEGER NOT NULL DEFAULT 1,
    height INTEGER NOT NULL DEFAULT 1,
    has_discrepancy INTEGER NOT NULL DEFAULT 0 CHECK (has_discrepancy IN (0, 1)),
    has_quarantine INTEGER NOT NULL DEFAULT 0 CHECK (has_quarantine IN (0, 1))
);

CREATE TABLE IF NOT EXISTS docks (
    dock_id TEXT PRIMARY KEY,
    warehouse_id TEXT NOT NULL REFERENCES warehouses(warehouse_id),
    dock_type TEXT NOT NULL CHECK (dock_type IN ('INBOUND', 'OUTBOUND')),
    x INTEGER NOT NULL DEFAULT 0,
    y INTEGER NOT NULL DEFAULT 0,
    width INTEGER NOT NULL DEFAULT 2,
    height INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS skus (
    sku_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    min_stock_level INTEGER NOT NULL CHECK (min_stock_level >= 0),
    unit TEXT NOT NULL DEFAULT 'units',
    home_pick_bin_id TEXT REFERENCES bins(bin_id)
);

CREATE TABLE IF NOT EXISTS inventory_batches (
    batch_id TEXT PRIMARY KEY,
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    bin_id TEXT NOT NULL REFERENCES bins(bin_id),
    on_hand_qty INTEGER NOT NULL CHECK (on_hand_qty >= 0),
    reserved_qty INTEGER NOT NULL DEFAULT 0 CHECK (reserved_qty >= 0),
    received_date TEXT NOT NULL,
    expiry_date TEXT,
    qc_status TEXT NOT NULL DEFAULT 'PASSED' CHECK (qc_status IN ('PASSED', 'PENDING_QC', 'QUARANTINED', 'DISPOSED'))
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id TEXT PRIMARY KEY,
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
    due_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'PARTIAL', 'RECEIVED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id TEXT PRIMARY KEY,
    po_id TEXT NOT NULL REFERENCES purchase_orders(po_id),
    carrier TEXT NOT NULL,
    expected_at TEXT NOT NULL,
    actual_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('SCHEDULED', 'ARRIVED', 'UNLOADING', 'COMPLETED', 'OVERDUE'))
);

CREATE TABLE IF NOT EXISTS gr_discrepancies (
    discrepancy_id TEXT PRIMARY KEY,
    delivery_id TEXT NOT NULL REFERENCES deliveries(delivery_id),
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    discrepancy_type TEXT NOT NULL CHECK (discrepancy_type IN ('MISSING', 'EXCESS', 'DAMAGED')),
    qty INTEGER NOT NULL CHECK (qty > 0),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS outbound_orders (
    order_id TEXT PRIMARY KEY,
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
    dispatch_deadline TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'NORMAL' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'URGENT')),
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'PICKING', 'PICKED', 'PACKED', 'LOADED', 'SHIPPED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS staff (
    staff_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    skills TEXT NOT NULL DEFAULT '',
    shift_name TEXT NOT NULL DEFAULT 'MORNING' CHECK (shift_name IN ('MORNING', 'EVENING')),
    active INTEGER NOT NULL DEFAULT 1,
    availability TEXT NOT NULL DEFAULT 'AVAILABLE' CHECK (availability IN ('AVAILABLE', 'BUSY', 'ON_LEAVE'))
);

CREATE TABLE IF NOT EXISTS pick_logs (
    pick_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES outbound_orders(order_id),
    staff_id TEXT NOT NULL REFERENCES staff(staff_id),
    picked_qty INTEGER NOT NULL CHECK (picked_qty >= 0),
    expected_qty INTEGER NOT NULL CHECK (expected_qty > 0),
    labour_hours REAL NOT NULL CHECK (labour_hours > 0),
    picked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shipments (
    shipment_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES outbound_orders(order_id),
    carrier TEXT NOT NULL,
    handover_ref TEXT,
    dispatched_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('PLANNED', 'LOADING', 'HANDED_OVER'))
);

CREATE TABLE IF NOT EXISTS dock_appointments (
    appointment_id TEXT PRIMARY KEY,
    dock_id TEXT NOT NULL REFERENCES docks(dock_id),
    ref_type TEXT NOT NULL CHECK (ref_type IN ('INBOUND_DELIVERY', 'OUTBOUND_SHIPMENT')),
    ref_id TEXT NOT NULL,
    slot_start TEXT NOT NULL,
    slot_end TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS stock_counts (
    count_id TEXT PRIMARY KEY,
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    bin_id TEXT NOT NULL REFERENCES bins(bin_id),
    expected_qty INTEGER NOT NULL CHECK (expected_qty >= 0),
    counted_qty INTEGER NOT NULL CHECK (counted_qty >= 0),
    counted_at TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS stock_requests (
    request_id TEXT PRIMARY KEY,
    request_type TEXT NOT NULL CHECK (request_type IN ('ADJUSTMENT', 'QUARANTINE', 'DISPOSAL', 'TRANSFER')),
    sku_id TEXT NOT NULL REFERENCES skus(sku_id),
    batch_id TEXT REFERENCES inventory_batches(batch_id),
    source_bin_id TEXT REFERENCES bins(bin_id),
    dest_warehouse_id TEXT REFERENCES warehouses(warehouse_id),
    dest_bin_id TEXT REFERENCES bins(bin_id),
    qty INTEGER NOT NULL CHECK (qty > 0),
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'SUBMITTED',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_volume_targets (
    target_date TEXT PRIMARY KEY,
    planned_receiving_units INTEGER NOT NULL CHECK (planned_receiving_units >= 0),
    planned_dispatch_units INTEGER NOT NULL CHECK (planned_dispatch_units >= 0)
);

CREATE TABLE IF NOT EXISTS shifts (
    shift_id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL REFERENCES staff(staff_id),
    shift_date TEXT NOT NULL,
    shift_name TEXT NOT NULL CHECK (shift_name IN ('MORNING', 'EVENING', 'AFTERNOON', 'NIGHT')),
    capacity_hours REAL NOT NULL CHECK (capacity_hours > 0),
    assigned_hours REAL NOT NULL DEFAULT 0 CHECK (assigned_hours >= 0),
    status TEXT NOT NULL DEFAULT 'SCHEDULED'
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    ref_id TEXT,
    sku_id TEXT REFERENCES skus(sku_id),
    source_bin_id TEXT REFERENCES bins(bin_id),
    dest_bin_id TEXT REFERENCES bins(bin_id),
    qty INTEGER CHECK (qty IS NULL OR qty > 0),
    description TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL DEFAULT '{}',
    owner_staff_id TEXT REFERENCES staff(staff_id),
    priority TEXT NOT NULL DEFAULT 'NORMAL' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'URGENT')),
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'IN_PROGRESS', 'ESCALATED', 'CLOSED')),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    category TEXT NOT NULL CHECK (category IN ('MAINTENANCE', 'SAFETY')),
    zone_or_equipment TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'HIGH' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'URGENT')),
    description TEXT NOT NULL,
    owner_staff_id TEXT REFERENCES staff(staff_id),
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'IN_PROGRESS', 'ESCALATED', 'CLOSED')),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id TEXT PRIMARY KEY,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    sent_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key TEXT PRIMARY KEY,
    reference_id TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_approvals (
    approval_id TEXT PRIMARY KEY,
    thread_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    preview_json TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'STALE')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id TEXT PRIMARY KEY,
    trace_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    input_json TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('AUTO_READ', 'APPROVED', 'REJECTED', 'FAILED')),
    status TEXT NOT NULL CHECK (status IN ('SUCCESS', 'ERROR', 'REJECTED')),
    reference_id TEXT,
    created_at TEXT NOT NULL
);
