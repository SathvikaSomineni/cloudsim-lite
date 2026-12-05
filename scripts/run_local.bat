@echo off
REM Run the API locally on Windows with the in-memory repository.
cd /d "%~dp0\.."

if not exist .venv (
  python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt

if "%REPOSITORY%"=="" set REPOSITORY=memory
echo Starting CloudSim Lite on http://localhost:5000 (REPOSITORY=%REPOSITORY%)
python wsgi.py
