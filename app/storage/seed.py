from __future__ import annotations

from app.core.security.password import hash_password
from app.storage.db import get_conn


def ensure_default_admin() -> None:
    username = "admin"
    password = "admin"
    password_hash = hash_password(password)

    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if row:
            return

        conn.execute(
            """
            INSERT INTO users (username, password_hash, role, is_active)
            VALUES (?, ?, 'admin', 1)
            """,
            (username, password_hash),
        )
        conn.commit()