"""SQLite connection and schema initialization helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from apps.helpers.config import get_settings

SCHEMA_PATH = Path(__file__).resolve().with_name("schema.sql")


@contextmanager
def get_db_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a transactional SQLite connection with foreign keys enabled."""
    target = db_path or get_settings().resolved_db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _apply_column_migrations(conn: sqlite3.Connection) -> None:
    """Safely add newer schema columns to existing SQLite files without data loss."""
    migrations = {
        "bins": [
            ("x", "INTEGER NOT NULL DEFAULT 0"),
            ("y", "INTEGER NOT NULL DEFAULT 0"),
            ("width", "INTEGER NOT NULL DEFAULT 1"),
            ("height", "INTEGER NOT NULL DEFAULT 1"),
            ("has_discrepancy", "INTEGER NOT NULL DEFAULT 0"),
            ("has_quarantine", "INTEGER NOT NULL DEFAULT 0"),
        ],
        "docks": [
            ("x", "INTEGER NOT NULL DEFAULT 0"),
            ("y", "INTEGER NOT NULL DEFAULT 0"),
            ("width", "INTEGER NOT NULL DEFAULT 2"),
            ("height", "INTEGER NOT NULL DEFAULT 1"),
        ],
        "skus": [
            ("home_pick_bin_id", "TEXT"),
        ],
        "staff": [
            ("skills", "TEXT NOT NULL DEFAULT ''"),
            ("shift_name", "TEXT NOT NULL DEFAULT 'MORNING'"),
            ("availability", "TEXT NOT NULL DEFAULT 'AVAILABLE'"),
        ],
        "tasks": [
            ("description", "TEXT NOT NULL DEFAULT ''"),
            ("payload_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("due_date", "TEXT"),
        ],
        "tickets": [
            ("due_date", "TEXT"),
            ("notes", "TEXT NOT NULL DEFAULT ''"),
            ("updated_at", "TEXT NOT NULL DEFAULT ''"),
        ],
    }
    for table, cols in migrations.items():
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table});").fetchall()}
        for col_name, col_def in cols:
            if col_name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def};")


def init_schema(db_path: Path | None = None) -> None:
    """Create all warehouse tables and apply additive column migrations if needed."""
    ddl = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_db_connection(db_path) as conn:
        conn.executescript(ddl)
        _apply_column_migrations(conn)
