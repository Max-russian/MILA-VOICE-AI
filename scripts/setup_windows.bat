@echo off
setlocal
cd /d "%~dp0.."
py -3.11 -m venv .venv
if errorlevel 1 py -3.10 -m venv .venv
if errorlevel 1 (
  echo Python 3.10 or 3.11 was not found. Install 64-bit Python and try again.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
echo Setup complete. Run scripts\run_windows.bat
pause
