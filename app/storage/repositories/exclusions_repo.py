from __future__ import annotations

from app.storage.db import get_conn

def add_exclusion(user_id: int, date: str, type_: str, note: str | None = None) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO exclusions (user_id, date, type, note)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, date, type_, note),
        )
        conn.commit()
        return int(cur.lastrowid)

def list_exclusions(user_id: int, date_from: str | None = None, date_to: str | None = None):
    sql = "SELECT id, date, type, note, created_at FROM exclusions WHERE user_id=?"
    params = [user_id]

    if date_from:
        sql += " AND date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date <= ?"
        params.append(date_to)

    sql += " ORDER BY date ASC, type ASC"

    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()

def delete_exclusion(user_id: int, exclusion_id: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM exclusions WHERE id=? AND user_id=?",
            (exclusion_id, user_id),
        )
        conn.commit()
        return cur.rowcount

def list_all_exclusions(date_from: str | None = None, date_to: str | None = None):
    sql = "SELECT e.id, e.user_id, u.username, e.date, e.type, e.note, e.created_at FROM exclusions e LEFT JOIN users u ON e.user_id = u.id WHERE e.date >= ? AND e.date <= ?"
    params = []

    if date_from:
        params.append(date_from)
    if date_to:
        params.append(date_to)

    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()