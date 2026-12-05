@echo off
REM Start the personal AI agent (Windows). Used by autostart and by hand.
REM Opens the app in your browser a few seconds after the server starts.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment not found. Run setup.ps1 first.
  pause
  exit /b 1
)
start "" /min cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
