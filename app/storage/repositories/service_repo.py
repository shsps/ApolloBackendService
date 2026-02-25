from __future__ import annotations

from app.storage.db import get_conn

# app/storage/repositories/service_repo.py
def list_punch_today_candidates(date: str, period: str):
    with get_conn() as conn:
        if period == "morning":
            sql = """
            SELECT u.id AS user_id, u.username, pc.punch_account, pc.punch_password_encrypted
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

        # evening
        sql = """
        SELECT u.id AS user_id, u.username, pc.punch_account, pc.punch_password_encrypted
        FROM users u
        JOIN punch_credentials pc ON pc.user_id = u.id
        WHERE u.is_active=1
          AND NOT EXISTS (
            SELECT 1 FROM exclusions e
             WHERE e.user_id=u.id AND e.date=? AND e.type IN ('leave','skip')
          )
          -- ✅ 你要求：必須 morning success 才能 evening
          AND EXISTS (
            SELECT 1 FROM punch_runs pr
             WHERE pr.user_id=u.id AND pr.date=? AND pr.period='morning' AND pr.status='success'
          )
          -- 避免 evening 重跑
          AND NOT EXISTS (
            SELECT 1 FROM punch_runs pr
             WHERE pr.user_id=u.id AND pr.date=? AND pr.period='evening' AND pr.status='success'
          )
        ORDER BY u.id ASC
        """
        return conn.execute(sql, (date, date, date)).fetchall()