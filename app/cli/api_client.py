from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import httpx


class ApiError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"HTTP {status_code}: {detail}")


@dataclass
class Session:
    base_url: str
    token: Optional[str] = None
    role: Optional[str] = None
    username: Optional[str] = None
    user_id: Optional[int] = None


def _raise_api_error(resp: httpx.Response) -> None:
    try:
        data = resp.json()
        detail = data.get("detail") or str(data)
    except Exception:
        detail = resp.text
    raise ApiError(resp.status_code, detail)


class ApiClient:
    def __init__(self, session: Session):
        self.session = session
        self._client = httpx.Client(base_url=session.base_url, timeout=15.0)

    def close(self) -> None:
        self._client.close()

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.session.token:
            headers["Authorization"] = f"Bearer {self.session.token}"
        return headers

    # ---------- Auth ----------
    def login(self, username: str, password: str) -> None:
        resp = self._client.post(
            "/auth/login",
            json={"username": username, "password": password},
            headers={"Content-Type": "application/json"},
        )
        if resp.status_code != 200:
            _raise_api_error(resp)

        data = resp.json()
        self.session.token = data["access_token"]

        # 取 /me 以得知身分與 role
        me = self.get_me()
        self.session.role = me["role"]
        self.session.username = me["username"]
        self.session.user_id = me["id"]

    def change_password(self, old_password: str, new_password: str) -> None:
        resp = self._client.post(
            "/auth/change-password",
            json={"old_password": old_password, "new_password": new_password},
            headers=self._headers(),
        )
        if resp.status_code != 200:
            _raise_api_error(resp)

    # ---------- Me ----------
    def get_me(self) -> dict[str, Any]:
        resp = self._client.get("/me", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def set_punch_credential(self, punch_account: str, punch_password: str) -> None:
        resp = self._client.post(
            "/me/punch-credential",
            json={"punch_account": punch_account, "punch_password": punch_password},
            headers=self._headers(),
        )
        if resp.status_code != 200:
            _raise_api_error(resp)

    def get_punch_credential(self) -> dict[str, Any]:
        resp = self._client.get("/me/punch-credential", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def delete_punch_credential(self) -> None:
        resp = self._client.delete("/me/punch-credential", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)

    def add_exclusion(self, date: str, type_: str, note: str | None = None) -> int:
        payload = {"date": date, "type": type_}
        if note:
            payload["note"] = note
        resp = self._client.post("/me/exclusions", json=payload, headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return int(resp.json()["id"])

    def list_exclusions(self) -> list[dict[str, Any]]:
        # 你說 date_from/date_to 先不處理，那這裡就不帶 query
        resp = self._client.get("/me/exclusions", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def delete_exclusion(self, exclusion_id: int) -> None:
        resp = self._client.delete(f"/me/exclusions/{exclusion_id}", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)

    # ---------- Admin ----------
    def admin_create_user(self, username: str, password: str, role: str = "user", is_active: bool = True) -> int:
        resp = self._client.post(
            "/admin/users",
            json={"username": username, "password": password, "role": role, "is_active": is_active},
            headers=self._headers(),
        )
        if resp.status_code != 200:
            _raise_api_error(resp)
        return int(resp.json()["id"])

    def admin_list_users(self) -> list[dict[str, Any]]:
        resp = self._client.get("/admin/users", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def admin_get_user(self, user_id: int) -> dict[str, Any]:
        resp = self._client.get(f"/admin/users/{user_id}", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def admin_update_user(self, user_id: int, password: str | None = None, role: str | None = None, is_active: bool | None = None) -> None:
        payload: dict[str, Any] = {}
        if password is not None and password != "":
            payload["password"] = password
        if role is not None and role != "":
            payload["role"] = role
        if is_active is not None:
            payload["is_active"] = is_active

        resp = self._client.patch(f"/admin/users/{user_id}", json=payload, headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)

    def admin_disable_user(self, user_id: int) -> None:
        # 你目前 delete 是 disable
        resp = self._client.delete(f"/admin/users/{user_id}", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)

    def admin_list_punch_runs(self, date: str, period: str) -> list[dict[str, Any]]:
        resp = self._client.get(f"/admin/punch-runs", params={"date": date, "period": period}, headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def admin_delete_punch_run(self, run_id: int) -> None:
        resp = self._client.delete(f"/admin/punch-runs/{run_id}", headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)

    def admin_list_exclusions(self, date_from: str, date_to: str) -> list[dict[str, Any]]:
        resp = self._client.get(f"/admin/exclusions", params={"date_from": date_from, "date_to": date_to}, headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return resp.json()

    def admin_create_exclusion(self, user_id: int, date: str, type_: str, note: str | None = None) -> int:
        payload = {"user_id": user_id, "date": date, "type": type_}
        if note:
            payload["note"] = note
        resp = self._client.post(f"/admin/exclusions", json=payload, headers=self._headers())
        if resp.status_code != 200:
            _raise_api_error(resp)
        return int(resp.json()["id"])

    def admin_delete_exclusion(self, user_id: int, exclusion_id: int) -> None:
        resp = self._client.delete(f"/admin/exclusions/{exclusion_id}", headers=self._headers(), params={"user_id": user_id})
        if resp.status_code != 200:
            _raise_api_error(resp)  