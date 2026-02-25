from __future__ import annotations
from app.storage.db import get_conn

# app/storage/repositories/punch_runs_repo.py
def upsert_punch_run(user_id: int, date: str, period: str, status: str, reason: str | None=None, message: str | None=None) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO punch_runs (user_id, date, period, status, reason, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now','localtime'))
            ON CONFLICT(user_id, date, period) DO UPDATE SET
                status=excluded.status,
                reason=excluded.reason,
                message=excluded.message
            """,
            (user_id, date, period, status, reason, message),
        )
        conn.commit()