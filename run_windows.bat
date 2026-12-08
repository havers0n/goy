@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PYEXE=.venv\Scripts\python.exe"
if exist "%PYEXE%" goto deps

echo Creating virtual environment...
where py >nul 2>&1
if errorlevel 1 goto create_python
py -3.12 -m venv .venv >nul 2>&1
if exist "%PYEXE%" goto install_deps
py -3.11 -m venv .venv >nul 2>&1
if exist "%PYEXE%" goto install_deps
goto create_python

:create_python
python -m venv .venv
if not exist "%PYEXE%" (
  echo Python 3.11 or 3.12 was not found. Install it and run this file again.
  pause
  exit /b 1
)

:install_deps
"%PYEXE%" -m pip install --upgrade pip
"%PYEXE%" -m pip install -r requirements.txt

:deps
"%PYEXE%" -c "import httpx, telethon, telegram, aiosqlite, dotenv" >nul 2>&1
if errorlevel 1 (
  echo Installing/updating dependencies...
  "%PYEXE%" -m pip install -r requirements.txt
)

"%PYEXE%" app.py
pause
