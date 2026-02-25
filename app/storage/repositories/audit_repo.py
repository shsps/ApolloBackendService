from __future__ import annotations

from typing import Optional
from app.storage.db import get_conn

def write_audit(
    actor_user_id: Optional[int],
    action: str,
    result: str,
    message: str | None = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (actor_user_id, action, result, message)
            VALUES (?, ?, ?, ?)
            """,
            (actor_user_id, action, result, message),
        )
        conn.commit()