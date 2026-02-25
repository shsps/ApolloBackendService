from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_admin
from app.api.schemas.admin import AdminCreateUserRequest, AdminUpdateUserRequest, AdminUserItem
from app.core.security.password import hash_password
from app.storage.repositories.audit_repo import write_audit
from app.storage.repositories.users_repo import (
    create_user,
    list_users,
    get_user_public_by_id,
    update_user_fields,
    update_user_password_hash,
    disable_user,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/users")
def admin_create_user(req: AdminCreateUserRequest, admin: dict = Depends(require_admin)):
    username = req.username.strip()
    if not username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="username required")

    try:
        new_id = create_user(
            username=username,
            password_hash=hash_password(req.password),
            role=req.role,
            is_active=req.is_active,
        )
        write_audit(admin["id"], "admin.create_user", "success", f"user_id={new_id} username={username}")
        return {"ok": True, "id": new_id}
    except Exception as e:
        # 常見：username UNIQUE constraint
        write_audit(admin["id"], "admin.create_user", "fail", str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Create user failed")


@router.get("/users", response_model=list[AdminUserItem])
def admin_list_users(admin: dict = Depends(require_admin)):
    rows = list_users()
    return [
        AdminUserItem(
            id=r["id"],
            username=r["username"],
            role=r["role"],
            is_active=bool(r["is_active"]),
            created_at=r["created_at"],
            updated_at=r["updated_at"],
            last_login=r["last_login"],
        )
        for r in rows
    ]


@router.get("/users/{user_id}", response_model=AdminUserItem)
def admin_get_user(user_id: int, admin: dict = Depends(require_admin)):
    row = get_user_public_by_id(user_id)
    if not row:
        write_audit(admin["id"], "admin.get_user", "fail", f"user_id={user_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return AdminUserItem(
        id=row["id"],
        username=row["username"],
        role=row["role"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        last_login=row["last_login"],
    )


@router.patch("/users/{user_id}")
def admin_update_user(user_id: int, req: AdminUpdateUserRequest, admin: dict = Depends(require_admin)):
    if user_id == admin["id"] and req.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot disable yourself")

    changed = 0

    # 更新 role / is_active
    if req.role is not None or req.is_active is not None:
        changed += update_user_fields(user_id, role=req.role, is_active=req.is_active)

    # 重設密碼
    if req.password:
        changed += update_user_password_hash(user_id, hash_password(req.password))

    if changed == 0:
        write_audit(admin["id"], "admin.update_user", "fail", f"user_id={user_id} no changes or not found")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No changes applied")

    write_audit(admin["id"], "admin.update_user", "success", f"user_id={user_id}")
    return {"ok": True}


@router.delete("/users/{user_id}")
def admin_delete_user(user_id: int, admin: dict = Depends(require_admin)):
    # 我們用「停用」取代硬刪
    if user_id == admin["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete/disable yourself")

    n = disable_user(user_id)
    if n == 0:
        write_audit(admin["id"], "admin.disable_user", "fail", f"user_id={user_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    write_audit(admin["id"], "admin.disable_user", "success", f"user_id={user_id}")
    return {"ok": True}