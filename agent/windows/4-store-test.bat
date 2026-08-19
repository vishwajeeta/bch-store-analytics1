@echo off
REM ===================================================================
REM  BCH Store Analytics - STORE TEST (Windows)
REM
REM  Answers one question: is there a bottleneck that stops us building
REM  this ourselves? Run it BEFORE buying cameras.
REM
REM  Double-click. Takes about 10 minutes. Reads only - it changes
REM  nothing on any camera or recorder.
REM
REM  When it finishes, send the whole storetest-out folder.
REM ===================================================================
setlocal
cd /d "%~dp0.."

echo.
echo   BCH store test
echo   ----------------------------------------------------------------
echo   Reads the cameras, the recorder and the cloud. Changes nothing.
echo.

if not exist ".venv\Scripts\python.exe" (
  echo   [X] Not set up yet. Run 1-setup.bat first.
  echo.
  pause
  exit /b 1
)
if not exist ".env" (
  echo   [X] No .env file. Run 1-setup.bat first.
  echo.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" storetest.py %*
set RC=%errorlevel%

echo.
echo   ----------------------------------------------------------------
if %RC% neq 0 (
  echo   VERDICT: BLOCKED. The blockers are listed above and in
  echo   storetest-out\report.md
) else (
  echo   VERDICT: BUILDABLE.
)
echo.
echo   Send this folder:
echo     %cd%\storetest-out
echo.
echo   It contains report.md, report.json, one JPG per camera and the
echo   recorded clips. The clips are what let the rest of the software
echo   be built without another store visit.
echo.
echo   No password is written into any of those files.
echo.
pause
