from __future__ import annotations

from datetime import datetime, timedelta, time as dtime
import random
from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import Literal

from app.api.deps import require_service_token
from app.api.schemas.service import PunchTodayItem, ShouldPunchTodayResponse, PunchResultRequest
from app.core.security.crypto import decrypt_text
from app.storage.repositories.service_repo import list_punch_today_candidates, get_punch_credential
from app.storage.repositories.audit_repo import write_audit
from app.core.holidays import should_punch_day
from app.storage.repositories.punch_runs_repo import upsert_punch_run
from app.storage.repositories.users_repo import get_user_public_by_id
from app.storage.repositories.schedule_repo import (
    list_schedules,
    list_occupied_times,
    insert_schedule,
)

router = APIRouter(prefix="/service", tags=["service"])


# ====== 時窗設定（你最新需求）======
MORNING_START = dtime(8, 30)
MORNING_END = dtime(9, 0)    # 注意：縮到 09:25
EVENING_START = dtime(17, 30)
EVENING_END = dtime(18, 25)   # 注意：縮到 18:25

# evening 規則：morning_success + 9h ~ +9h30m
EVENING_BASE_HOURS = 9
EVENING_EXTRA_MAX_MIN = 30

def _today_local_yyyy_mm_dd() -> str:
    return datetime.now().strftime("%Y-%m-%d")

def _today_local_date():
    return datetime.now().date()

def _dt(date_str: str, t: dtime) -> datetime:
    return datetime.strptime(f"{date_str} {t.strftime('%H:%M:%S')}", "%Y-%m-%d %H:%M:%S")

def _minute_slots(start_dt: datetime, end_dt: datetime) -> list[datetime]:
    # inclusive minute slots: start, start+1m, ..., end
    slots = []
    cur = start_dt.replace(second=0, microsecond=0)
    end = end_dt.replace(second=0, microsecond=0)
    while cur <= end:
        slots.append(cur)
        cur += timedelta(minutes=1)
    return slots

def _parse_sqlite_dt(s: str) -> datetime:
    # sqlite datetime('now','localtime') -> "YYYY-MM-DD HH:MM:SS"
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")

def _fmt_sqlite_dt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _ensure_morning_schedules(date_str: str, user_ids: list[int]) -> dict[int, str]:
    """
    回傳 user_id -> scheduled_at(str)
    已存在的不變；缺的就從 08:30~09:25 分鐘槽隨機分配（每分鐘最多 1 人）
    """
    # existing
    existing_rows = list_schedules(date_str, "morning", user_ids)
    exist_map = {int(r["user_id"]): r["scheduled_at"] for r in existing_rows}

    missing = [uid for uid in user_ids if uid not in exist_map]
    if not missing:
        return exist_map

    start_dt = _dt(date_str, MORNING_START)
    end_dt = _dt(date_str, MORNING_END)
    all_slots = _minute_slots(start_dt, end_dt)

    # occupied globally (avoid collisions across partial generation)
    occupied_rows = list_occupied_times(date_str, "morning")
    occupied = set(r["scheduled_at"] for r in occupied_rows)

    available = [_fmt_sqlite_dt(s) for s in all_slots if _fmt_sqlite_dt(s) not in occupied]
    if len(available) < len(missing):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Not enough morning slots: available={len(available)} need={len(missing)} (08:30~09:25 has 56 slots)",
        )

    random.shuffle(available)
    picks = available[: len(missing)]

    for uid, sched in zip(missing, picks):
        ok = insert_schedule(uid, date_str, "morning", sched)
        # 若 race condition 被別的 process 先插入或時間撞到，就略過；稍後會再讀一次補齊
        if ok:
            exist_map[uid] = sched

    # reload to ensure complete
    existing_rows = list_schedules(date_str, "morning", user_ids)
    exist_map = {int(r["user_id"]): r["scheduled_at"] for r in existing_rows}
    return exist_map


def _ensure_evening_schedules(date_str: str, rows) -> dict[int, str]:
    """
    rows: service_repo evening candidates rows, must include morning_success_at
    回傳 user_id -> scheduled_at(str)
    - scheduled_at ∈ 17:30~18:25
    - scheduled_at ∈ [max(17:30, morning+9h), min(18:25, morning+9h30m)]
    - 每分鐘最多 1 人（由 schedules unique constraint 保證）
    """
    user_ids = [int(r["user_id"]) for r in rows]
    existing_rows = list_schedules(date_str, "evening", user_ids)
    exist_map = {int(r["user_id"]): r["scheduled_at"] for r in existing_rows}

    missing_rows = [r for r in rows if int(r["user_id"]) not in exist_map]
    if not missing_rows:
        return exist_map

    win_start = _dt(date_str, EVENING_START)
    win_end = _dt(date_str, EVENING_END)
    window_slots = _minute_slots(win_start, win_end)

    # occupied globally
    occupied_rows = list_occupied_times(date_str, "evening")
    occupied = set(r["scheduled_at"] for r in occupied_rows)
    available_global = set(_fmt_sqlite_dt(s) for s in window_slots) - occupied

    # build allowed slots per user (minute granularity)
    candidates = []
    for r in missing_rows:
        uid = int(r["user_id"])
        ms = r["morning_success_at"]
        if not ms:
            # theoretically should not happen due to JOIN
            continue
        morning_dt = _parse_sqlite_dt(ms)

        earliest = morning_dt + timedelta(hours=EVENING_BASE_HOURS)
        latest = morning_dt + timedelta(hours=EVENING_BASE_HOURS, minutes=EVENING_EXTRA_MAX_MIN)

        # clamp into 17:30~18:25
        if earliest < win_start:
            earliest = win_start
        if latest > win_end:
            latest = win_end

        if earliest > latest:
            # no feasible slot in window
            continue

        # allowed minute slots
        allowed = []
        cur = earliest.replace(second=0, microsecond=0)
        end = latest.replace(second=0, microsecond=0)
        while cur <= end:
            allowed.append(_fmt_sqlite_dt(cur))
            cur += timedelta(minutes=1)

        # intersect with global available
        allowed = [t for t in allowed if t in available_global]
        candidates.append((uid, allowed))

    # sort by fewest choices first (reduces conflicts)
    candidates.sort(key=lambda x: len(x[1]))

    for uid, allowed in candidates:
        if not allowed:
            continue
        # random pick among allowed
        pick = random.choice(allowed)
        ok = insert_schedule(uid, date_str, "evening", pick)
        if ok:
            exist_map[uid] = pick
            # remove from global availability to prevent same-minute duplicates
            if pick in available_global:
                available_global.remove(pick)

    # reload to ensure final
    existing_rows = list_schedules(date_str, "evening", user_ids)
    exist_map = {int(r["user_id"]): r["scheduled_at"] for r in existing_rows}
    return exist_map


@router.get("/punch-today", response_model=PunchTodayItem)
def punch_today(
    date: str = Query(default=None, description="日期（YYYY-MM-DD），不帶則使用今天(local)"),
    period: Literal["morning", "evening"] = Query(default="morning", description="要取得早上或下午清單"),
    _: None = Depends(require_service_token),
):
    d = date or _today_local_yyyy_mm_dd()
    rows = list_punch_today_candidates(d, period)

    # ensure schedules
    if period == "morning":
        user_ids = [int(r["user_id"]) for r in rows]
        sched_map = _ensure_morning_schedules(d, user_ids)
    else:
        sched_map = _ensure_evening_schedules(d, rows)

    profiles = []
    for r in rows:
        uid = int(r["user_id"])
        sched = sched_map.get(uid)
        if not sched:
            # 排不出來就不回給前端（避免前端卡住）
            continue
        profiles.append({
            "id": uid,
            "alias": r["username"],
            "account": r["punch_account"],
            "password": decrypt_text(r["punch_password_encrypted"]),
            "scheduled_at": sched,
        })

    # 依 scheduled_at 排序：順序自然隨機，且方便前端按時間依序跑
    profiles.sort(key=lambda x: x["scheduled_at"])

    result = {
        "default_profile": "profile1",
        "profiles": profiles,
    }

    write_audit(None, "service.punch_today", "success", f"date={d} period={period} count={len(profiles)}")
    return result


@router.get("/should-punch-today", response_model=ShouldPunchTodayResponse)
def should_punch_today(
    date: str | None = Query(default=None, description="YYYY-MM-DD，不帶則用今天（local）"),
    _: None = Depends(require_service_token),
):
    d = _today_local_date() if not date else datetime.strptime(date, "%Y-%m-%d").date()
    should_punch, reason = should_punch_day(d)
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
    d = req.date or _today_local_yyyy_mm_dd()

    user = get_user_public_by_id(req.user_id)
    if not user:
        write_audit(None, "service.punch_result", "fail", f"user_id={req.user_id} not found")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id not found")

    upsert_punch_run(
        user_id=req.user_id,
        date=d,
        period=req.period,
        status=req.status,
        reason=req.reason,
        message=req.message,
    )

    write_audit(
        None,
        "service.punch_result",
        "success",
        f"user_id={req.user_id} date={d} status={req.status} reason={req.reason} msg={req.message}",
    )
    return {"ok": True}

@router.get("/test-punch")
def test_punch(
    user_id: int = Query(..., description="使用者 ID"),
    _: None = Depends(require_service_token),
):
    if not user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id is required")

    user = get_user_public_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id not found")

    row = get_punch_credential(user_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id not found")

    result = {
        "default_profile": "profile1",
        "profiles": [
            {
                "id": row["user_id"],
                "alias": row["username"],
                "account": row["punch_account"],
                "password": decrypt_text(row["punch_password_encrypted"]),
                "scheduled_at": None,
            }
        ],
    }
    return result