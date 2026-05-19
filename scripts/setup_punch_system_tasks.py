import os
import subprocess
from pathlib import Path

# ======== 已依你的環境預設好，可再自行調整 ========
BLUESTACKS_EXE = r"C:\Program Files\BlueStacks_nxt\HD-Player.exe"
HD_ADB_EXE = r"C:\Program Files\BlueStacks_nxt\adb.exe"
BACKEND_DIR = r"C:\Program Files\ApolloBackendService"
FRONTEND_DIR = r"C:\Program Files\ApolloAutoLoginService"
BACKEND_VENV_ACTIVATE = r".venv\Scripts\activate"
FRONTEND_VENV_ACTIVATE = r".venv\Scripts\activate"
BACKEND_API_START_CMD = r"uvicorn app.api.main:app --host 127.0.0.1 --port 8787"
BACKEND_CLI_START_CMD = r"python -m app.cli.main"
FRONTEND_START_CMD = r"python main.py"
ADB_SERIAL = r"127.0.0.1:5555"
REBOOT_TASK_NAME = r"Weekly Reboot for Punch System"
STARTUP_TASK_NAME = r"Start Punch System At Startup"
REBOOT_SCHEDULE = "WEEKLY"
REBOOT_DAY = "SUN"
REBOOT_TIME = "00:00"
BAT_NAME = "start_punch_system.bat"
# ==================================



def require_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def quote_bat(s: str) -> str:
    return f'"{s}"'


def build_bat_content() -> str:
    # 與 scripts/test.bat 相同格式：cmd /k 內的 cd 路徑不加內層跳脫引號（與 schtasks 產生的舊版不同）
    lines = [
        "@echo on",
        "setlocal",
        "",
        "echo ======================================",
        "echo Starting BlueStacks...",
        "echo ======================================",
        f'start "" "{BLUESTACKS_EXE}"',
        "",
        "echo Waiting for BlueStacks process...",
        "timeout /t 30 /nobreak >nul",
        "",
        "echo Starting Backend API window...",
        f'start "Backend API" cmd /k "cd /d {BACKEND_DIR} && .venv\\Scripts\\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8787"',
        "timeout /t 10 /nobreak >nul",
        "",
        "echo Starting Backend CLI window...",
        f'start "Backend CLI" cmd /k "cd /d {BACKEND_DIR} && .venv\\Scripts\\python.exe -m app.cli.main"',
        "",
        "echo Starting Punch Client window...",
        f'start "Punch Client" cmd /k "cd /d {FRONTEND_DIR} && .venv\\Scripts\\python.exe main.py"',
        "",
        "echo All services started.",
        "echo ErrorLevel: %ERRORLEVEL%",
        "endlocal",
        "pause",
    ]
    return "\r\n".join(lines) + "\r\n"



def run(cmd: list[str]) -> None:
    print('>>', ' '.join(cmd))
    subprocess.run(cmd, check=True, shell=False)


def create_or_update_task(task_name: str, trigger: str, task_run: str, extra_args: list[str]) -> None:
    subprocess.run(["schtasks", "/Delete", "/TN", task_name, "/F"], shell=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cmd = ["schtasks", "/Create", "/TN", task_name, "/TR", task_run, "/SC", trigger, *extra_args, "/RL", "HIGHEST", "/F"]
    run(cmd)

def create_or_update_startup_bat_task(task_name: str, bat_path: str) -> None:
    """
    建立一個登入時執行的 task：
    - 使用 cmd.exe /c "xxx.bat"
    - 只在使用者登入時執行（適合 GUI / BlueStacks / CMD 視窗）
    - 以最高權限執行
    """
    subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        shell=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cmd = [
        "schtasks",
        "/Create",
        "/TN", task_name,
        "/SC", "ONLOGON",   # 這裡改成登入時
        "/TR", f'cmd.exe /c "{bat_path}"',
        "/RL", "HIGHEST",
        "/F",
    ]

    run(cmd)

def main() -> int:
    if os.name != 'nt':
        print('這個安裝器目前只支援 Windows。')
        return 1

    if not require_admin():
        print('請用【系統管理員身分】執行這個安裝器，因為要建立排程工作。')
        return 1

    bat_path = Path(__file__).resolve().parent / BAT_NAME
    bat_path.write_text(build_bat_content(), encoding='utf-8', newline='')
    print(f'已產生啟動批次檔: {bat_path}')

    create_or_update_startup_bat_task(
        STARTUP_TASK_NAME,
        str(bat_path),
    )

    shutdown_cmd = r'shutdown.exe /r /t 0 /f'
    create_or_update_task(
        REBOOT_TASK_NAME,
        REBOOT_SCHEDULE,
        shutdown_cmd,
        ["/D", REBOOT_DAY, "/ST", REBOOT_TIME]
    )

    print("\n完成：")
    print(f"1. 已建立開機自動啟動工作：{STARTUP_TASK_NAME}")
    print(f"2. 已建立每週自動重開機工作：{REBOOT_TASK_NAME} ({REBOOT_DAY} {REBOOT_TIME})")
    print(f"3. 已建立批次檔：{bat_path}")
    print("4. 開機後會自動啟動 BlueStacks、Backend API、Backend CLI、Punch Client")
    print("\n你可以到「工作排程器」檢查這兩個工作是否建立成功。")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
