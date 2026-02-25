from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_user
from app.core.security.crypto import encrypt_text
from app.storage.repositories.audit_repo import write_audit
from app.storage.repositories.credentials_repo import upsert_punch_credential, get_punch_credential, delete_punch_credential
from app.storage.repositories.exclusions_repo import add_exclusion, list_exclusions, delete_exclusion
from app.api.schemas.me import (
    PunchCredentialUpsertRequest,
    PunchCredentialResponse,
    ExclusionCreateRequest,
    ExclusionItem,
)

router = APIRouter(tags=["me"])


@router.get("/me")
def me(current_user: dict = Depends(require_user)):
    return current_user


@router.get("/me/punch-credential", response_model=PunchCredentialResponse)
def get_credential(current_user: dict = Depends(require_user)):
    row = get_punch_credential(current_user["id"])
    # 不回傳密碼
    if not row:
        return {"configured": False}

    return {
        "configured": True,
        "punch_account": row["punch_account"],
        "updated_at": row["updated_at"],
    }


@router.post("/me/punch-credential")
def set_credential(data: PunchCredentialUpsertRequest, current_user: dict = Depends(require_user)):
    punch_account = data.punch_account.strip()
    punch_password = data.punch_password

    if not punch_account or not punch_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="punch_account/punch_password required")

    encrypted = encrypt_text(punch_password)
    upsert_punch_credential(current_user["id"], punch_account, encrypted)
    write_audit(current_user["id"], "me.set_punch_credential", "success", f"account={punch_account}")

    return {"ok": True}


@router.delete("/me/punch-credential")
def delete_credential(current_user: dict = Depends(require_user)):
    delete_punch_credential(current_user["id"])
    write_audit(current_user["id"], "me.delete_punch_credential", "success")
    return {"ok": True}

@router.post("/me/exclusions")
def create_exclusion(data: ExclusionCreateRequest, current_user: dict = Depends(require_user)):
    date = data.date.strip()          # 'YYYY-MM-DD'
    type_ = data.type.strip()         # 'leave' | 'skip'
    note = data.note

    if not date or type_ not in ("leave", "skip"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="date and type(leave|skip) required")

    try:
        new_id = add_exclusion(current_user["id"], date, type_, note)
        write_audit(current_user["id"], "me.add_exclusion", "success", f"{date} {type_}")
        return {"id": new_id, "ok": True}
    except Exception as e:
        # UNIQUE constraint 等也會進來
        write_audit(current_user["id"], "me.add_exclusion", "fail", str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to add exclusion")


@router.get("/me/exclusions", response_model=list[ExclusionItem])
def get_exclusions(date_from: str | None = None, date_to: str | None = None, current_user: dict = Depends(require_user)):
    rows = list_exclusions(current_user["id"], date_from, date_to)
    return [
        {"id": r["id"], "date": r["date"], "type": r["type"], "note": r["note"], "created_at": r["created_at"]}
        for r in rows
    ]


@router.delete("/me/exclusions/{exclusion_id}")
def remove_exclusion(exclusion_id: int, current_user: dict = Depends(require_user)):
    n = delete_exclusion(current_user["id"], exclusion_id)
    if n == 0:
        write_audit(current_user["id"], "me.delete_exclusion", "fail", f"id={exclusion_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    write_audit(current_user["id"], "me.delete_exclusion", "success", f"id={exclusion_id}")
    return {"ok": True}