@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.13 -m venv .venv
  if errorlevel 1 py -3.14 -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo Se requiere Python 3.13 o 3.14 x64 instalado.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --no-index --find-links=wheels -r requirements.txt
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" configurar.py
if errorlevel 1 goto fallo
if not exist .env goto fallo
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" manage.py diagnostico --preflight
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" manage.py diagnostico
if errorlevel 1 goto fallo
echo Preparacion completa. Ejecuta DATOS_DEMO.bat si deseas ejemplos e INICIAR.bat.
pause
exit /b 0
:fallo
echo Preparacion incompleta. Revisa el mensaje anterior; no se cambio de motor.
pause
exit /b 1
