from __future__ import annotations
from app.storage.db import get_conn
from typing import Any

def upsert_punch_run(
    user_id: int,
    date: str,
    period: str,
    status: str,
    reason: str | None = None,
    message: str | None = None,
) -> None:
    """
    - INSERT：created_at = now
    - UPDATE：
        - status/reason/message 永遠更新
        - created_at 只有在「這次回報 success」時才更新為 now
          （確保 created_at 表示“成功時間”，供 evening 排程用）
    """
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO punch_runs (user_id, date, period, status, reason, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now','localtime'))
            ON CONFLICT(user_id, date, period) DO UPDATE SET
                status = excluded.status,
                reason = excluded.reason,
                message = excluded.message,
                created_at = CASE
                    WHEN excluded.status = 'success' THEN datetime('now','localtime')
                    ELSE punch_runs.created_at
                END
            """,
            (user_id, date, period, status, reason, message),
        )
        conn.commit()

def get_punch_runs(date: str, period: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT pr.id, u.username, pr.date, pr.period, pr.status, pr.reason, pr.message, pr.created_at
            FROM punch_runs pr
            JOIN users u ON u.id = pr.user_id
            WHERE pr.date=? AND pr.period=?
            ORDER BY pr.created_at DESC
            """,
            (date, period),
        ).fetchall()

def delete_failed_punch_run(id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM punch_runs WHERE id=?",
            (id,),
        )
        conn.commit()