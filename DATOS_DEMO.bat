@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta PREPARAR.bat primero.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" manage.py datos_demo
pause
