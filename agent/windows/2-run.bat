@echo off
REM ===================================================================
REM  Start the counter. Leave this window OPEN - closing it stops counting.
REM  It prints IN / OUT as people cross the line.
REM ===================================================================
setlocal
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
  echo   [X] Not set up yet. Run 1-setup.bat first.
  pause
  exit /b 1
)

echo.
echo   BCH counter starting. Press Ctrl+C to stop.
echo   The dashboard badge turns green within 60 seconds.
echo   ----------------------------------------------------------------
echo.

:loop
".venv\Scripts\python.exe" counter.py
echo.
echo   [!] Counter stopped at %date% %time%. Restarting in 15 seconds...
echo       (Ctrl+C twice to exit for good.)
timeout /t 15 /nobreak >nul
goto loop
