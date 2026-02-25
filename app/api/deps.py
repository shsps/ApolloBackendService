from __future__ import annotations

from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security.jwt import decode_access_token
from app.storage.db import get_conn
from app.core.settings import SERVICE_TOKEN

bearer_scheme = HTTPBearer(auto_error=False)

def require_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> dict:
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    token = creds.credentials
    try:
        payload = decode_access_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user_id = int(payload["sub"])

    with get_conn() as conn:
        user = conn.execute(
            "SELECT id, username, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user["is_active"] != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User disabled")

    # 你可以回傳 row dict，或轉成 dict
    return {"id": user["id"], "username": user["username"], "role": user["role"]}


def require_admin(current_user: dict = Depends(require_user)) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return current_user

def require_service_token(x_service_token: str | None = Header(default=None)) -> None:
    if not x_service_token or x_service_token != SERVICE_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service token"
        )