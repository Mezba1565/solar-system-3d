@echo off
rem One-time setup for the desktop app: creates .venv and installs Ursina into it.
rem If a "wheels" folder exists next to this file, it installs from there with no internet.
setlocal
cd /d "%~dp0"

where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% --version >nul 2>nul || (
  echo Python 3 was not found. Install it from python.org ^(tick "Add python.exe to PATH"^) and run this again.
  pause
  exit /b 1
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" || (
  echo Python 3.12 or newer is needed, because Ursina 8.3 does not support older versions.
  echo Install a newer Python from python.org and run this again.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment in .venv ...
  %PY% -m venv .venv || (echo Could not create .venv & pause & exit /b 1)
)

if exist "wheels\" (
  echo Installing from the local wheels folder ^(offline^) ...
  ".venv\Scripts\python.exe" -m pip install --no-index --find-links wheels -r requirements.txt || goto :failed
) else (
  echo Installing from the internet ^(only needed once^) ...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :failed
)

echo.
echo Done. Start the app with run.bat ^(or: .venv\Scripts\python solar_system.py^)
pause
exit /b 0

:failed
echo.
echo Installing the requirements failed. See the message above and the README.
pause
exit /b 1
