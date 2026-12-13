@echo off
setlocal
cd /d "%~dp0"
if not exist .venv-build\Scripts\python.exe (
    py -3.11-64 -m venv .venv-build || exit /b 1
)
set "PY=.venv-build\Scripts\python.exe"
"%PY%" -m pip install -r requirements-build.txt || exit /b 1
"%PY%" -m PyInstaller --clean --noconfirm AlphaForge.spec || exit /b 1
"%PY%" tools\package_windows.py || exit /b 1
echo Portable archive created in release.
exit /b 0
