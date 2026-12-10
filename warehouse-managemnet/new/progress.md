# Warehouse Manager Copilot (`new/`) — Defect Audit & D1–D21 Progress

> **Workspace**: `warehouse-managemnet/new/` (isolated upgrade; original baseline preserved in `warehouse-managemnet/`)  
> **Architecture Docs**: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | **Specs**: [rules.md](rules.md), [copilot2d.md](copilot2d.md), `D1–D21`

---

## 1. Completed Upgrades (`D1–D21` + Non-Tech UX)

| Area | Implemented Upgrade | Status |
| :--- | :--- | :---: |
| **Time & Thresholds (`D1`, `D7`, `D18`)** | `Asia/Kolkata` timezone clock, centralized settings (`85%`, `60d` ageing, `14d` slow, `30d` expiry, `4h` risk, `06:00–22:00` hours, `10%` recount). | `[x]` |
| **Stock Maths & Zones (`D2`, `D8`)** | `usable`/`available` exclude expired & held stock; `05` reports sellable `PICK`/`RESERVE` fill % & `occupied_bins / bin_count`, separating non-sellable & `is_blocked` zones. | `[x]` |
| **1-SKU-per-Bin & Hybrid Slotting (`D12`, `D19`)** | `assert_bin_single_sku`, `skus.home_pick_bin_id`, dynamic empty/same-SKU reserve slotting, and `26`-bin `12×9` seed layout. | `[x]` |
| **D3 Option B Task Movement** | Putaway (`15`) & Replenishment (`16`) store movement payloads on approval and apply physical `bins.occupied_units` / `inventory_batches` updates on `ACT-29` `CLOSED`. | `[x]` |
| **D4 Hash-Bound Re-Validating HITL** | SHA-256 `payload_hash`, SQLite `pending_approvals` persistence across restarts, live rule re-validation on resume, and refusal/refresh on drift. | `[x]` |
| **Bidirectional `WH-02` & Rescheduling (`D6`, `D21`)** | `WH-01 <-> WH-02` transfers (refusing neither end in `WH-01`) and atomic `ACT-11` dock rescheduling. | `[x]` |
| **Staff, Workload, Memory, Alerts (`D9–D11`, `D14`, `D16`, `D17`, `D20`)** | Skill/leave blocking + overload warning, `7h` Morning/Evening shifts, task hour rates, 10-turn + `working_memory`, proactive suggestions, targeted notifications, and `>=10%` recount flags. | `[x]` |
| **2D Floor Twin & Non-Tech UI** | Split-screen Control Center (`warehouse_map.py` with dock/SKU tooltips & move arrows, `task_board.py` with zero-LLM 1-click buttons, `approval_card.py`). | `[x]` |
