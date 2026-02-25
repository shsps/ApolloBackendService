from __future__ import annotations

from fastapi import APIRouter, HTTPException, status, Depends

from app.api.deps import require_user
from app.core.security.jwt import create_access_token
from app.core.security.password import verify_password, hash_password
from app.storage.repositories.users_repo import get_user_by_username, update_last_login, update_password_hash, get_user_by_id
from app.storage.repositories.audit_repo import write_audit
from app.api.schemas.auth import LoginRequest, TokenResponse, ChangePasswordRequest

router = APIRouter(prefix="/auth", tags=["auth"])



@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest):
    username = data.username.strip()
    password = data.password

    if not username or not password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="username/password required")

    user = get_user_by_username(username)

    if not user or user["is_active"] != 1:
        write_audit(None, "auth.login", "fail", f"username={username} not found/disabled")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(password, user["password_hash"]):
        write_audit(user["id"], "auth.login", "fail", "wrong password")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(user_id=user["id"], role=user["role"])
    update_last_login(user["id"])
    write_audit(user["id"], "auth.login", "success", None)

    return {"access_token": token, "token_type": "bearer", "expires_in": 7200}



@router.post("/change-password")
def change_password(data: ChangePasswordRequest, current_user: dict = Depends(require_user)):
    old_password = data.old_password
    new_password = data.new_password

    if not old_password or not new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="old_password/new_password required")

    user = get_user_by_id(current_user["id"])
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    if not verify_password(old_password, user["password_hash"]):
        write_audit(current_user["id"], "auth.change_password", "fail", "old password mismatch")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Old password incorrect")

    update_password_hash(current_user["id"], hash_password(new_password))
    write_audit(current_user["id"], "auth.change_password", "success", None)

    return {"ok": True}