from __future__ import annotations

from app.storage.db import get_conn

def get_user_by_username(username: str):
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, username, password_hash, role, is_active FROM users WHERE username=?",
            (username,),
        ).fetchone()

def get_user_by_id(user_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, username, password_hash, role, is_active FROM users WHERE id=?",
            (user_id,),
        ).fetchone()

def update_password_hash(user_id: int, new_hash: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash=?, updated_at=datetime('now', 'localtime') WHERE id=?",
            (new_hash, user_id),
        )
        conn.commit()

def update_last_login(user_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET last_login=datetime('now', 'localtime') WHERE id=?",
            (user_id,),
        )
        conn.commit()

def create_user(username: str, password_hash: str, role: str, is_active: bool) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO users (username, password_hash, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, datetime('now', 'localtime'), datetime('now', 'localtime'))
            """,
            (username, password_hash, role, 1 if is_active else 0),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_users():
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT id, username, role, is_active, created_at, updated_at, last_login
            FROM users
            ORDER BY id ASC
            """
        ).fetchall()


def get_user_public_by_id(user_id: int):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT id, username, role, is_active, created_at, updated_at, last_login
            FROM users
            WHERE id=?
            """,
            (user_id,),
        ).fetchone()


def update_user_fields(user_id: int, role: str | None = None, is_active: bool | None = None) -> int:
    sets = []
    params = []
    if role is not None:
        sets.append("role=?")
        params.append(role)
    if is_active is not None:
        sets.append("is_active=?")
        params.append(1 if is_active else 0)

    if not sets:
        return 0

    sets.append("updated_at=datetime('now', 'localtime')")
    sql = f"UPDATE users SET {', '.join(sets)} WHERE id=?"
    print(sql)
    print(params)
    params.append(user_id)

    with get_conn() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.rowcount


def update_user_password_hash(user_id: int, password_hash: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash=?, updated_at=datetime('now', 'localtime') WHERE id=?",
            (password_hash, user_id),
        )
        conn.commit()
        return cur.rowcount


def disable_user(user_id: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE users SET is_active=0, updated_at=datetime('now', 'localtime') WHERE id=?",
            (user_id,),
        )
        conn.commit()
        return cur.rowcount