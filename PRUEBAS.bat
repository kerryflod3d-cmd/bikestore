@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta PREPARAR.bat primero.
  pause
  exit /b 1
)
echo Se usara la base de pruebas separada. No uses una base con datos importantes.
".venv\Scripts\python.exe" manage.py test --verbosity 2
if errorlevel 1 (
  echo Pruebas fallidas. Revisa las evidencias.
  pause
  exit /b 1
)
pause
