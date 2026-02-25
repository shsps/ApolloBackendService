from __future__ import annotations

from app.storage.db import get_conn

def upsert_punch_credential(user_id: int, punch_account: str, punch_password_encrypted: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO punch_credentials (user_id, punch_account, punch_password_encrypted, updated_at)
            VALUES (?, ?, ?, datetime('now','localtime'))
            ON CONFLICT(user_id) DO UPDATE SET
                punch_account=excluded.punch_account,
                punch_password_encrypted=excluded.punch_password_encrypted,
                updated_at=datetime('now','localtime')
            """,
            (user_id, punch_account, punch_password_encrypted),
        )
        conn.commit()

def get_punch_credential(user_id: int):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT user_id, punch_account, punch_password_encrypted, updated_at
            FROM punch_credentials
            WHERE user_id=?
            """,
            (user_id,),
        ).fetchone()

def delete_punch_credential(user_id: int) -> None:
    sql = "DELETE FROM punch_credentials WHERE user_id=?"
    params = [user_id]
    with get_conn() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.rowcount