@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install.bat first. & pause & exit /b 1)
.venv\Scripts\python.exe -X faulthandler -u main.py > startup.log 2>&1
set "DF_EXIT=%ERRORLEVEL%"
echo Exit code: %DF_EXIT% >> startup.log
type startup.log
pause
