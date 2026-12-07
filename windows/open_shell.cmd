@echo off
cd /d "%~dp0.."
call ".venv\Scripts\activate.bat"
echo Virtualenv active. Examples:
echo   python -m tello_rl.evaluate_marl --help
echo   python tools\check_ippo_alignment.py
echo   python gui\web_server.py --port 18080
cmd /k
