@echo off
cd /d "%~dp0"
py -3.11 --version || (echo Install Python 3.11 first. & pause & exit /b 1)
py -3.11 -m venv .venv || (pause & exit /b 1)
.venv\Scripts\python.exe -m pip install -r requirements.txt || (pause & exit /b 1)
echo Installation complete.
pause
