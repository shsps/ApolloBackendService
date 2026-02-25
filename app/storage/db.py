from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.settings import DB_PATH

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
    # ✅ 只負責確保 DB 檔存在 + 跑 migration runner
    from app.storage.migrate import apply_migrations
    apply_migrations()