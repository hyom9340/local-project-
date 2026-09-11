@echo off
rem Start the repository-local Label Studio demo launcher.
rem Keep the window visible on failure so the error can be inspected.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_demo.ps1"
if errorlevel 1 pause
