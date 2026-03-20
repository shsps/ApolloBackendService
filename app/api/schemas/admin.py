from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, Literal

from app.api.schemas.common import UserRole, ExclusionType


class AdminCreateUserRequest(BaseModel):
    username: str = Field(..., description="新使用者帳號（唯一）", example="cliff")
    password: str = Field(..., description="新使用者初始密碼", example="P@ssw0rd")
    role: UserRole = Field(default="user", description="角色：admin/user", example="user")
    is_active: bool = Field(default=True, description="是否啟用", example=True)


class AdminUpdateUserRequest(BaseModel):
    # 全部可選（PATCH）
    password: Optional[str] = Field(default=None, description="重設密碼（可選）", example="NewP@ssw0rd")
    role: Optional[UserRole] = Field(default=None, description="更新角色（可選）", example="user")
    is_active: Optional[bool] = Field(default=None, description="更新啟用狀態（可選）", example=True)


class AdminUserItem(BaseModel):
    id: int
    username: str
    role: UserRole
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_login: Optional[str] = None

class AdminPunchRunItem(BaseModel):
    id: int
    username: str
    date: str
    period: Literal["morning", "evening"]
    status: Literal["success", "fail", "skipped"]
    reason: Optional[str] = None
    message: Optional[str] = None
    created_at: str

class AdminExclusionItem(BaseModel):
    id: int
    user_id: int
    username: str
    date: str
    type: ExclusionType
    note: Optional[str] = None
    created_at: str

class AdminExclusionCreateRequest(BaseModel):
    user_id: int = Field(..., description="使用者ID", example=1)
    date: str = Field(..., description="日期（YYYY-MM-DD）", example="2026-02-14")
    type: ExclusionType = Field(default="leave", description="leave=請假 / skip=不打卡", example="leave")
    note: Optional[str] = Field(default=None, description="備註（可選）", example="Annual leave")