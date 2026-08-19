@echo off
REM ===================================================================
REM  BCH Store Analytics - edge agent setup (Windows)
REM  Double-click this file. It is safe to run more than once.
REM ===================================================================
setlocal
cd /d "%~dp0.."

echo.
echo   BCH edge agent - setup
echo   ----------------------------------------------------------------
echo.

REM --- 1. find Python -------------------------------------------------
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY ( python --version >nul 2>&1 && set PY=python )
if not defined PY (
  echo   [X] Python is not installed.
  echo.
  echo       Install it, then run this file again:
  echo         winget install -e --id Python.Python.3.12
  echo       or download from https://www.python.org/downloads/windows/
  echo       IMPORTANT: tick "Add python.exe to PATH" during install.
  echo.
  pause
  exit /b 1
)
echo   [1/4] Python found:
%PY% --version

REM --- 2. virtual environment ----------------------------------------
if not exist ".venv\Scripts\python.exe" (
  echo   [2/4] Creating virtual environment ^(one time^) ...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo   [X] Could not create the virtual environment.
    pause
    exit /b 1
  )
) else (
  echo   [2/4] Virtual environment already exists.
)

REM --- 3. dependencies ------------------------------------------------
echo   [3/4] Installing dependencies. First run downloads ~2 GB, be patient ...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo   [X] Dependency install failed. Check the internet connection and retry.
  pause
  exit /b 1
)

REM --- 4. config ------------------------------------------------------
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo   [4/4] Created .env from the template.
  echo.
  echo   ================================================================
  echo    EDIT .env NOW before continuing. Notepad will open.
  echo    Fill in: RTSP_URL   (camera user, password and IP)
  echo             API_KEY    (from Ibrahim)
  echo    Save and close Notepad, then this window continues.
  echo   ================================================================
  echo.
  pause
  notepad ".env"
) else (
  echo   [4/4] .env already present - leaving it alone.
)

echo.
echo   Running preflight ...
echo   ----------------------------------------------------------------
".venv\Scripts\python.exe" preflight.py
set PF=%errorlevel%
echo   ----------------------------------------------------------------
if %PF% neq 0 (
  echo.
  echo   Preflight FAILED. Fix the FIRST failure listed above, then run
  echo   this file again. Do not run the counter until preflight is green.
) else (
  echo.
  echo   Preflight passed. Next: run 2-run.bat to start counting.
)
echo.
pause
