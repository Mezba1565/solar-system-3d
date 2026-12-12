@echo off
rem Starts the desktop app. Extra arguments are passed on, e.g.:  run.bat saturn --speed 6
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The app is not installed yet. Run setup.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" solar_system.py %*
if errorlevel 1 pause
