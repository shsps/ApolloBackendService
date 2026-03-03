from __future__ import annotations
from typing import Iterable
from app.storage.db import get_conn

def list_schedules(date: str, period: str, user_ids: list[int] | None = None):
    sql = """
    SELECT user_id, scheduled_at
    FROM punch_schedules
    WHERE date=? AND period=?
    """
    params: list = [date, period]
    if user_ids:
        placeholders = ",".join("?" for _ in user_ids)
        sql += f" AND user_id IN ({placeholders})"
        params.extend(user_ids)
    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()

def list_occupied_times(date: str, period: str):
    sql = """
    SELECT scheduled_at
    FROM punch_schedules
    WHERE date=? AND period=?
    """
    with get_conn() as conn:
        return conn.execute(sql, (date, period)).fetchall()

def insert_schedule(user_id: int, date: str, period: str, scheduled_at: str) -> bool:
    """
    回傳 True=插入成功, False=被 UNIQUE 擋下(已存在或時間衝突)
    """
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO punch_schedules (user_id, date, period, scheduled_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, date, period, scheduled_at),
        )
        conn.commit()
        return cur.rowcount == 1