from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., description="使用者帳號", example="admin")
    password: str = Field(..., description="使用者密碼", example="admin")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = Field(default="bearer", description="Token 類型")
    expires_in: int = Field(default=7200, description="token 有效秒數（預設 2 小時）")


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., description="舊密碼", example="admin")
    new_password: str = Field(..., description="新密碼", example="admin2")