from __future__ import annotations
from app.storage.db import get_conn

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