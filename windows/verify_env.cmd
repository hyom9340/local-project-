@echo off
setlocal
cd /d "%~dp0.."
set "PY=.venv\Scripts\python.exe"
echo == python ==
"%PY%" -V
echo == pip check ==
"%PY%" -m pip check
if errorlevel 1 goto fail
echo == compileall ==
"%PY%" -m compileall -q src gui vendor tools
if errorlevel 1 goto fail
echo == ippo/mappo alignment ==
"%PY%" tools\check_ippo_alignment.py
if errorlevel 1 goto fail
echo == import check (no PYTHONPATH) ==
"%PY%" -c "import tello_rl, algorithms.ippo, algorithms.mappo, runner; print(\"imports OK\")"
if errorlevel 1 goto fail
echo.
echo ALL CHECKS PASSED
pause
exit /b 0
:fail
echo.
echo CHECK FAILED - see output above
pause
exit /b 1
