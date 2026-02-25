from __future__ import annotations

import re
from pathlib import Path
import sqlite3

from app.core.settings import PROJECT_ROOT
from app.storage.db import get_conn

MIGRATIONS_DIR = PROJECT_ROOT / "app" / "storage" / "migrations"

_mig_re = re.compile(r"^(\d{3})_.*\.sql$", re.IGNORECASE)


def _ensure_schema_version_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
          version INTEGER PRIMARY KEY,
          applied_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        )
        """
    )
    conn.commit()


def get_current_version(conn: sqlite3.Connection) -> int:
    _ensure_schema_version_table(conn)
    row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version").fetchone()
    return int(row[0]) if row else 0


def _set_version(conn: sqlite3.Connection, version: int) -> None:
    _ensure_schema_version_table(conn)
    conn.execute("INSERT OR IGNORE INTO schema_version(version) VALUES (?)", (version,))
    conn.commit()


def _has_punch_runs_period_column(conn: sqlite3.Connection) -> bool:
    try:
        cols = conn.execute("PRAGMA table_info(punch_runs)").fetchall()
        # PRAGMA table_info returns rows: (cid, name, type, notnull, dflt_value, pk)
        return any(c[1] == "period" for c in cols)
    except Exception:
        return False


def apply_migrations() -> None:
    """
    Apply migration files in order:
      - Reads current schema_version
      - Applies only migrations with version > current
      - Safety: if 002 already effectively applied (punch_runs has 'period'),
                mark version=2 and skip destructive script.
    """
    if not MIGRATIONS_DIR.exists():
        raise FileNotFoundError(f"migrations folder not found: {MIGRATIONS_DIR}")

    with get_conn() as conn:
        current = get_current_version(conn)

        # collect migrations
        items: list[tuple[int, Path]] = []
        for p in MIGRATIONS_DIR.glob("*.sql"):
            m = _mig_re.match(p.name)
            if not m:
                continue
            v = int(m.group(1))
            items.append((v, p))

        items.sort(key=lambda x: x[0])

        for v, path in items:
            if v <= current:
                continue

            # extra safety for version 2
            if v == 2 and _has_punch_runs_period_column(conn):
                # schema already has desired shape, just record version and move on
                _set_version(conn, 2)
                current = 2
                continue

            sql = path.read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.commit()

            # If migration file already inserted schema_version (like your 002),
            # this is harmless due to OR IGNORE. We still ensure it's recorded.
            _set_version(conn, v)
            current = v