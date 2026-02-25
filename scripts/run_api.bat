@echo off
setlocal
cd /d "%~dp0.."
chcp 65001 >nul

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] .venv not found. Please create venv first:
  echo         python -m venv .venv
  pause
  exit /b 1
)

"%cd%\.venv\Scripts\python.exe" -m uvicorn app.api.main:app --host 127.0.0.1 --port 8787 --reload

endlocal
``