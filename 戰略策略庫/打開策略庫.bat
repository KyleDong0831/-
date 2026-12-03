@echo off
chcp 65001 >nul
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"

echo Celue
echo http://127.0.0.1:8765
echo Keep this window open.
echo.

set "PY="
if exist "%LocalAppData%\Python\pythoncore-3.14-64\python.exe" set "PY=%LocalAppData%\Python\pythoncore-3.14-64\python.exe"
if not defined PY if exist "%LocalAppData%\Python\bin\python.exe" set "PY=%LocalAppData%\Python\bin\python.exe"

if defined PY (
  "%PY%" -u "%~dp0serve.py"
) else (
  py -3 -u "%~dp0serve.py"
)
if errorlevel 1 (
  echo.
  echo Failed. Close the old window occupying 8765, then try again.
)
echo.
pause
