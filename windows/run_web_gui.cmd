@echo off
setlocal
cd /d "%~dp0.."
set "PY=.venv\Scripts\python.exe"
set "PORT=%~1"
if "%PORT%"=="" set "PORT=18080"
if not exist "%PY%" (
  echo Missing virtualenv: %CD%\.venv
  echo Run the setup steps in WINDOWS-SETUP.md first.
  pause
  exit /b 1
)
echo Starting web GUI on http://127.0.0.1:%PORT%
start "tello web gui :%PORT%" "%PY%" gui\web_server.py --port %PORT%
ping -n 3 127.0.0.1 >nul
start "" http://127.0.0.1:%PORT%
