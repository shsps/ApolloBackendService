from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.settings import DB_PATH, PROJECT_ROOT

MIGRATION_001 = PROJECT_ROOT / "app" / "storage" / "migrations" / "001_init.sql"
MIGRATION_002 = PROJECT_ROOT / "app" / "storage" / "migrations" / "002_punch_run_add_period.sql"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def init_db() -> None:
    if not MIGRATION_001.exists():
        raise FileNotFoundError(f"Migration file not found: {MIGRATION_001}")

    with get_conn() as conn:
        sql = MIGRATION_001.read_text(encoding="utf-8")
        conn.executescript(sql)
        conn.commit()