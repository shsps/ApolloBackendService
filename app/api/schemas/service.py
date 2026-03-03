from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, Literal

class PunchTodayItem(BaseModel):
    default_profile: str = Field(..., description="預設使用者帳號")
    profiles: list[PunchProfileItem] = Field(..., description="使用者帳號列表")

class PunchProfileItem(BaseModel):
    alias: str = Field(..., description="使用者帳號")
    account: str = Field(..., description="打卡 App 帳號")
    password: str = Field(..., description="打卡 App 密碼（後端解密後回傳給打卡系統）")
    id: int = Field(..., description="使用者 ID")
    scheduled_at: Optional[str] = Field(
        default=None,
        description="後端生成的指定打卡時間（YYYY-MM-DD HH:MM:SS）"
    )

class ShouldPunchTodayResponse(BaseModel):
    date: str = Field(..., description="日期（YYYY-MM-DD）")
    should_punch: bool = Field(..., description="今天是否需要打卡（全域規則：週末/國定假日不打卡）")
    reason: str = Field(..., description="原因：workday/weekend/taiwan_holiday")



PunchStatus = Literal["success", "fail", "skipped"]
PunchPeriod = Literal["morning", "evening"]

class PunchResultRequest(BaseModel):
    user_id: int
    date: Optional[str] = None
    period: PunchPeriod = Field(..., description="morning/evening", example="morning")
    status: PunchStatus
    reason: Optional[str] = None
    message: Optional[str] = None
