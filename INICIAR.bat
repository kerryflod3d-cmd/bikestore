@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    echo Ejecute INSTALAR.bat primero.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" tools\windows_setup.py start
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
