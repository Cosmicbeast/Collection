"""FastAPI entrypoint for the Warehouse Manager Copilot."""

from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(
    title="Warehouse Manager Copilot API",
    version="0.1.0",
    description="Modular-monolith API implementing project2 blueprint contracts.",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Readiness probe."""
    return {"status": "ok"}
