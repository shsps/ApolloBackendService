@echo off
setlocal

REM 切到專案根目錄（bat 所在 scripts/ 的上一層）
cd /d "%~dp0.."

REM 若你希望輸出中文正常顯示（可選）
chcp 65001 >nul

REM 檢查 venv python 是否存在
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] .venv not found. Please create venv first:
  echo         python -m venv .venv
  pause
  exit /b 1
)

REM 執行 CLI
".venv\Scripts\python.exe" -m app.cli.main

REM 保持視窗不要一閃而過
echo.
pause
endlocal