from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException, status

from app.api.deps import require_service_token
from app.api.schemas.service import PunchTodayItem, PunchProfileItem, ShouldPunchTodayResponse, PunchResultRequest
from app.core.security.crypto import decrypt_text
from app.storage.repositories.service_repo import list_punch_today_candidates
from app.storage.repositories.audit_repo import write_audit
from app.core.holidays import should_punch_day
from app.storage.repositories.punch_runs_repo import upsert_punch_run
from app.storage.repositories.users_repo import get_user_public_by_id
from typing import Literal

router = APIRouter(prefix="/service", tags=["service"])

def _today_local_yyyy_mm_dd() -> str:
    # 以 OS local time 當今天（你現在是 Windows 伺服器）
    return datetime.now().strftime("%Y-%m-%d")

@router.get("/punch-today", response_model=PunchTodayItem)
def punch_today(
    date: str = Query(default=None, description="日期（YYYY-MM-DD），不帶則使用今天(local)"),
    period: Literal["morning", "evening"] = Query(default="morning", description="要取得早上或下午清單"),
    _: None = Depends(require_service_token),
):
    d = date or _today_local_yyyy_mm_dd()

    rows = list_punch_today_candidates(d, period)

    result = {
        "default_profile": "profile1",
        "profiles": [{
            "id": r["user_id"],
            "alias": r["username"],
            "account": r["punch_account"],
            "password": decrypt_text(r["punch_password_encrypted"]),
        } for r in rows]
    }

    write_audit(None, "service.punch_today", "success", f"date={d} period={period} count={len(result)}")
    return result

def _today_local_date():
    return datetime.now().date()  # 本機 local time

@router.get("/should-punch-today", response_model=ShouldPunchTodayResponse)
def should_punch_today(
    date: str | None = Query(default=None, description="YYYY-MM-DD，不帶則用今天（local）"),
    _: None = Depends(require_service_token),
):
    d = _today_local_date() if not date else datetime.strptime(date, "%Y-%m-%d").date()
    should_punch, reason = should_punch_day(d)

    # audit（machine call）
    write_audit(None, "service.should_punch_today", "success", f"date={d} should={should_punch} reason={reason}")

    return ShouldPunchTodayResponse(
        date=d.strftime("%Y-%m-%d"),
        should_punch=should_punch,
        reason=reason,
    )

@router.post("/punch-result")
def report_punch_result(
    req: PunchResultRequest,
    _: None = Depends(require_service_token),
):
    # date 不帶就用今天（local）
    d = req.date or _today_local_yyyy_mm_dd()

    # 確認 user 存在（避免寫入不存在的 user_id）
    user = get_user_public_by_id(req.user_id)
    if not user:
        write_audit(None, "service.punch_result", "fail", f"user_id={req.user_id} not found")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id not found")

    # 寫入 punch_runs（success/fail/skipped 都記）
    upsert_punch_run(
        user_id=req.user_id,
        date=d,
        period=req.period,
        status=req.status,
        reason=req.reason,
        message=req.message,
    )

    # 寫 audit（machine call，actor_user_id=None）
    write_audit(
        None,
        "service.punch_result",
        "success",
        f"user_id={req.user_id} date={d} status={req.status} reason={req.reason} msg={req.message}",
    )

    return {"ok": True}