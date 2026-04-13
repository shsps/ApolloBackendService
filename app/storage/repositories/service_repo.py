from __future__ import annotations
from app.storage.db import get_conn

def list_punch_today_candidates(date: str, period: str):
    with get_conn() as conn:
        if period == "morning":
            sql = """
            SELECT
                u.id AS user_id,
                u.username,
                pc.punch_account,
                pc.punch_password_encrypted,
                NULL AS morning_success_at
            FROM users u
            JOIN punch_credentials pc ON pc.user_id = u.id
            WHERE u.is_active=1
              AND NOT EXISTS (
                    SELECT 1 FROM exclusions e
                    WHERE e.user_id=u.id AND e.date=? AND e.type IN ('leave','skip')
              )
              AND NOT EXISTS (
                    SELECT 1 FROM punch_runs pr
                    WHERE pr.user_id=u.id AND pr.date=? AND pr.period='morning' AND pr.status='success'
              )
            ORDER BY u.id ASC
            """
            return conn.execute(sql, (date, date)).fetchall()

        # evening：必須 morning success 且需要 morning_success_at
        sql = """
        SELECT
            u.id AS user_id,
            u.username,
            pc.punch_account,
            pc.punch_password_encrypted,
            pr_m.created_at AS morning_success_at
        FROM users u
        JOIN punch_credentials pc ON pc.user_id = u.id

        JOIN punch_runs pr_m
          ON pr_m.user_id = u.id
         AND pr_m.date = ?
         AND pr_m.period = 'morning'
         AND pr_m.status = 'success'

        WHERE u.is_active=1
          AND NOT EXISTS (
                SELECT 1 FROM exclusions e
                WHERE e.user_id=u.id AND e.date=? AND e.type IN ('leave','skip')
          )
          AND NOT EXISTS (
                SELECT 1 FROM punch_runs pr
                WHERE pr.user_id=u.id AND pr.date=? AND pr.period='evening' AND pr.status='success'
          )
        ORDER BY u.id ASC
        """
        return conn.execute(sql, (date, date, date)).fetchall()

def get_punch_credential(user_id: int):
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT
                u.id AS user_id,
                u.username,
                pc.punch_account,
                pc.punch_password_encrypted,
                NULL AS morning_success_at
            FROM users u
            JOIN punch_credentials pc ON pc.user_id = u.id
            WHERE u.id=?
            """,
            (user_id,),
        ).fetchone()