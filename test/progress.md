# Implementation Progress (`test/` — `project2` Blueprint)

- [ ] **Slice 0 — Setup & High-Risk Checks**: `uv sync`, `.env` Gemini + Groq smoke checks, clock/timezone & schema setup.
- [ ] **Slice 1 — Walking Skeleton**: `POST /conversations`, `POST /conversations/{id}/messages` -> Coordinator -> 1 read tool -> React UI.
- [ ] **Slice 2 — Approval Vertical Slice**: Preview state machine (`PENDING`, `REJECTED`, `SUPERSEDED`, `REFUSED`, `APPROVED`), hash binding, server chat lock, re-validation.
- [ ] **Slice 3 — Domain Mock Foundation**: 14+ days history, 15–30 SKUs, 5–10 staff, `WH-01`/`WH-02`, ledger & foreign-key invariants.
- [ ] **Slice 4 — Read-Only Coverage (`INS-01`–`INS-10`)**: Deterministic calculations, missing/empty handling, nonbinding suggestions.
- [ ] **Slice 5 — Actions & Completion (`ACT-11`–`ACT-30`, `EXT-01`)**: Preparation + atomic completion + outbox.
- [ ] **Slice 6 — End-to-End & Hardening**: Gemini -> Groq fallback, >10-turn context, prompt-injection & concurrency tests.
- [ ] **Slice 7 — Submission**: README, architecture/contracts, test results, AI-usage log, demo script.
