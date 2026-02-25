from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional

from app.api.schemas.common import ExclusionType


class PunchCredentialUpsertRequest(BaseModel):
    punch_account: str = Field(..., description="打卡 App 帳號", example="your_punch_account")
    punch_password: str = Field(..., description="打卡 App 密碼（會加密保存）", example="your_punch_password!@#")


class PunchCredentialResponse(BaseModel):
    configured: bool = Field(default=False, description="是否已設定打卡帳密")
    punch_account: Optional[str] = Field(default=None, description="打卡 App 帳號（不回傳密碼）")
    updated_at: Optional[str] = Field(default=None, description="最後更新時間（sqlite datetime 字串）")


class ExclusionCreateRequest(BaseModel):
    date: str = Field(..., description="日期（YYYY-MM-DD）", example="2026-02-14")
    type: ExclusionType = Field(default="leave", description="leave=請假 / skip=不打卡", example="leave")
    note: Optional[str] = Field(default=None, description="備註（可選）", example="Annual leave")


class ExclusionItem(BaseModel):
    id: int
    date: str
    type: ExclusionType
    note: Optional[str] = None
    created_at: str