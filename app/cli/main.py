from __future__ import annotations

from app.cli.ui import clear_screen, print_header, prompt, prompt_password, pause
from app.cli.api_client import ApiClient, Session, ApiError
from datetime import datetime


BASE_URL_DEFAULT = "http://127.0.0.1:8787"


def login_flow(client: ApiClient) -> None:
    while True:
        clear_screen()
        print_header("自動打卡會員管理系統 - 登入頁面")
        username = prompt("使用者名稱")
        password = prompt_password("密碼(畫面上不會顯示)")

        try:
            client.login(username, password)
            return
        except ApiError as e:
            print(f"\n登入失敗: {e.detail}")
            pause()


def menu_common(client: ApiClient) -> None:
    while True:
        clear_screen()
        print_header(f"主選單 (使用者={client.session.username}, 角色={client.session.role})")
        print("1) 修改密碼")
        print("2) 設定打卡APP帳號密碼")
        print("3) 刪除打卡APP帳號密碼")
        print("4) 管理請假/不打卡 (leave/skip)")
        print("5) 我的狀態")
        if client.session.role == "admin":
            print("6) 管理員: 使用者管理")
            print("0) 登出")
        else:
            print("0) 登出")

        choice = prompt("Select")
        if choice == "1":
            change_password_flow(client)
        elif choice == "2":
            punch_credential_flow(client)
        elif choice == "3":
            delete_punch_credential_flow(client)
        elif choice == "4":
            exclusions_flow(client)
        elif choice == "5":
            my_status_flow(client)
        elif choice == "6" and client.session.role == "admin":
            admin_user_mgmt_flow(client)
        elif choice == "0":
            # logout = clear token in memory
            client.session.token = None
            client.session.role = None
            client.session.username = None
            client.session.user_id = None
            return
        else:
            print("選擇無效。")
            pause()


def change_password_flow(client: ApiClient) -> None:
    clear_screen()
    print_header("修改密碼")
    old_pw = prompt_password("舊密碼")
    new_pw = prompt_password("新密碼")

    try:
        client.change_password(old_pw, new_pw)
        print("\n密碼修改成功。")
    except ApiError as e:
        print(f"\n失敗: {e.detail}")
    pause()


def punch_credential_flow(client: ApiClient) -> None:
    clear_screen()
    print_header("打卡APP帳號密碼")

    try:
        current = client.get_punch_credential()
        if current.get("configured"):
            print(f"目前打卡APP帳號: {current.get('punch_account')}")
            print(f"更新時間: {current.get('updated_at')}")
        else:
            print("尚未設定。")
    except ApiError as e:
        print(f"警告: 無法讀取目前帳號密碼: {e.detail}")

    print("\n設定/更新:")
    account = prompt("打卡APP帳號")
    pw = prompt_password("打卡密碼")

    try:
        client.set_punch_credential(account, pw)
        print("\n保存成功。")
    except ApiError as e:
        print(f"\n失敗: {e.detail}")
    pause()


def delete_punch_credential_flow(client: ApiClient) -> None:
    clear_screen()
    print_header("刪除打卡APP帳號密碼")
    try:
        client.delete_punch_credential()
        print("\n刪除成功。")
    except ApiError as e:
        print(f"\n失敗: {e.detail}")
    pause()

def exclusions_flow(client: ApiClient) -> None:
    while True:
        clear_screen()
        print_header("請假/不打卡 (leave/skip)")
        print("1) 列出請假/不打卡")
        print("2) 新增請假/不打卡")
        print("3) 刪除請假/不打卡")
        print("0) 返回")
        choice = prompt("選擇")

        if choice == "1":
            try:
                rows = client.list_exclusions()
                if not rows:
                    print("\n(無請假/不打卡)")
                else:
                    print("\n請假/不打卡清單:")
                    for r in rows:
                        print(f"- id={r['id']} 日期={r['date']} 類型={r['type']} 備註={r.get('note')}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "2":
            date = prompt("日期 (YYYY-MM-DD)")
            type_ = prompt("類型 (leave/skip)", "leave")
            note = prompt("備註 (可選)", "")
            note = note if note else None
            try:
                new_id = client.add_exclusion(date, type_, note)
                print(f"\n新增成功. id={new_id}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "3":
            ex_id = prompt("請假/不打卡 id 刪除")
            try:
                client.delete_exclusion(int(ex_id))
                print("\n刪除成功.")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "0":
            return
        else:
            print("選擇無效.")
            pause()


def my_status_flow(client: ApiClient) -> None:
    clear_screen()
    print_header("我的狀態")
    try:
        me = client.get_me()
        cred = client.get_punch_credential()
        exc = client.list_exclusions()
        print(f"使用者: {me['username']} (角色={me['role']}, id={me['id']})")
        print(f"打卡APP帳號密碼設定: {cred.get('configured')}")
        if cred.get("configured"):
            print(f"打卡APP帳號: {cred.get('punch_account')}")
        print(f"請假/不打卡數量: {len(exc)}")
    except ApiError as e:
        print(f"失敗: {e.detail}")
    pause()


def admin_user_mgmt_flow(client: ApiClient) -> None:
    while True:
        clear_screen()
        print_header("管理員 - 使用者管理")
        print("1) 列出使用者")
        print("2) 新增使用者")
        print("3) 更新使用者 (角色/是否啟用/重置密碼)")
        print("4) 停用使用者 (刪除)")
        print("5) 列出打卡結果")
        print("6) 刪除打卡結果")
        print("7) 列出請假/不打卡")
        print("8) 新增請假/不打卡")
        print("9) 刪除請假/不打卡")
        print("0) 返回")
        choice = prompt("選擇")

        if choice == "1":
            try:
                users = client.admin_list_users()
                print("\n使用者清單:")
                for u in users:
                    print(f"- id={u['id']} 使用者名稱={u['username']} 角色={u['role']} 是否啟用={u['is_active']} 最後登入={u.get('last_login')}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "2":
            username = prompt("新使用者名稱")
            password = prompt_password("初始密碼")
            role = prompt("角色 (admin/user)", "user")
            is_active = prompt("是否啟用? (y/n)", "y").lower() == "y"
            try:
                new_id = client.admin_create_user(username, password, role, is_active)
                print(f"\n新增使用者成功. id={new_id}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "3":
            user_id = int(prompt("使用者 id"))
            role = prompt("新角色 (leave blank to skip)", "")
            active_str = prompt("設定是否啟用? (y/n/blank to skip)", "")
            is_active = None
            if active_str.lower() in ("y", "n"):
                is_active = active_str.lower() == "y"
            new_pw = prompt_password("重置密碼 (leave blank to skip)")  # getpass doesn't allow blank easily
            # If you want blank support, user can just press Enter; getpass returns "" in that case.
            if new_pw == "":
                new_pw = None

            try:
                client.admin_update_user(user_id, password=new_pw, role=(role or None), is_active=is_active)
                print("\n更新成功.")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "4":
            user_id = int(prompt("使用者 id 停用"))
            try:
                client.admin_disable_user(user_id)
                print("\n停用成功.")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "5":
            date = prompt("日期 (YYYY-MM-DD) 空白則使用今天", default=datetime.now().strftime("%Y-%m-%d"))
            if date == "":
                date = datetime.now().strftime("%Y-%m-%d")
            period = prompt("時段 (morning/evening)", "morning")
            try:
                runs = client.admin_list_punch_runs(date, period)
                print("\n打卡結果:")
                for r in runs:
                    print(f"- id={r['id']} 使用者名稱={r['username']} 日期={r['date']} 時段={r['period']} 狀態={r['status']} 原因={r.get('reason')}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "6":
            run_id = int(prompt("打卡結果 id 刪除"))
            try:
                client.admin_delete_punch_run(run_id)
                print("\n刪除成功.")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "7":
            date_from = prompt("起始日期 (YYYY-MM-DD) 不能空白")
            date_to = prompt("結束日期 (YYYY-MM-DD) 不能空白")
            if not date_from or not date_to:
                print("起始日期和結束日期不能空白")
                pause()
                continue
            try:
                exclusions = client.admin_list_exclusions(date_from, date_to)
                print("\n請假/不打卡清單:")
                for e in exclusions:
                    print(f"- id={e['id']} 使用者 id={e['user_id']} 使用者名稱={e['username']} 日期={e['date']} 類型={e['type']} 備註={e.get('note')}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "8":
            user_id = int(prompt("使用者 id 不能空白"))
            if not user_id:
                print("使用者 id 不能空白")
                pause()
                continue

            date = prompt("日期 (YYYY-MM-DD) 不能空白")
            if not date:
                print("日期不能空白")
                pause()
                continue

            type_ = prompt("類型 (leave/skip)", "leave")
            note = prompt("備註 (可選)", "")
            try:
                new_id = client.admin_create_exclusion(user_id, date, type_, note)
                print(f"\n新增成功. id={new_id}")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "9":
            ex_id = prompt("請假/不打卡 id 刪除 不能空白")
            if not ex_id:
                print("請假/不打卡 id 不能空白")
                pause()
                continue

            user_id = int(prompt("使用者 id 不能空白"))
            if not user_id:
                print("使用者 id 不能空白")
                pause()
                continue

            try:
                client.admin_delete_exclusion(user_id, int(ex_id))
                print("\n刪除成功.")
            except ApiError as e:
                print(f"\n失敗: {e.detail}")
            pause()

        elif choice == "0":
            return

        else:
            print("選擇無效.")
            pause()


def main() -> None:
    session = Session(base_url=BASE_URL_DEFAULT)
    client = ApiClient(session)

    try:
        while True:
            login_flow(client)
            menu_common(client)
            # logout returns to login
    finally:
        client.close()


if __name__ == "__main__":
    main()