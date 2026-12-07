@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Missing virtualenv: %CD%\.venv
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gui\app.py %*
if errorlevel 1 pause
