@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    py -3.14 -c "import struct; assert struct.calcsize('P') == 8" || goto :python_error
    py -3.14 -m venv .venv || goto :fail
)
".venv\Scripts\python.exe" -c "import sys,struct; assert sys.version_info[:2]==(3,14) and struct.calcsize('P')==8" || goto :python_error
".venv\Scripts\python.exe" -m pip install -r requirements-docente.txt || goto :fail
".venv\Scripts\python.exe" -m pip check || goto :fail
".venv\Scripts\python.exe" tools\windows_setup.py install || goto :fail
echo.
echo Instalacion terminada. Abra INICIAR.bat.
pause
exit /b 0
:python_error
echo Se necesita Python 3.14 x64 con el lanzador py. Revise tambien el entorno .venv.
:fail
echo La instalacion no se completo. Revise el mensaje anterior.
pause
exit /b 1
