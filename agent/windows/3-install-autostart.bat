@echo off
REM ===================================================================
REM  Make the counter start automatically when this PC logs in, and keep
REM  it running. Run this ONCE, after preflight is green.
REM
REM  Uses ONLOGON rather than ONSTART because ONSTART needs an admin
REM  token and a service account. For a store PC that is left signed in,
REM  ONLOGON is the reliable choice.
REM ===================================================================
setlocal
set TASK=BCH Store Counter
set RUNNER=%~dp02-run.bat

echo.
echo   Registering scheduled task: "%TASK%"
echo   Target: %RUNNER%
echo.

schtasks /query /tn "%TASK%" >nul 2>&1
if not errorlevel 1 (
  echo   Task already exists - replacing it.
  schtasks /delete /tn "%TASK%" /f >nul
)

schtasks /create /tn "%TASK%" /tr "\"%RUNNER%\"" /sc onlogon /rl highest /f
if errorlevel 1 (
  echo.
  echo   [X] Could not create the task. Right-click this file and choose
  echo       "Run as administrator", then try again.
  pause
  exit /b 1
)

echo.
echo   Done. The counter now starts at every logon.
echo.
echo   Two Windows settings still matter, and this script cannot set them:
echo     1. Power ^& sleep  -^> Screen and Sleep both set to "Never"
echo     2. Sign-in        -^> enable automatic sign-in, so a reboot
echo                          reaches the desktop without someone typing
echo                          a password
echo   Without those, a power cut stops the counting until a human logs in.
echo.
echo   To start it right now without rebooting:
echo     schtasks /run /tn "%TASK%"
echo   To remove it later:
echo     schtasks /delete /tn "%TASK%" /f
echo.
pause
