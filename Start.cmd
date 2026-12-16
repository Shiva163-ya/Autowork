@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto verify
for %%V in (3.12 3.11 3.13 3.10 3) do (
 py -%%V -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1 && (
  py -%%V -m venv .venv
  if errorlevel 1 goto fail
  goto verify
 )
)
python -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" || goto fail
python -m venv .venv || goto fail
:verify
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" || goto fail
"%PY%" -m pip install -r requirements.txt || goto fail
"%PY%" -m playwright install chromium || goto fail
"%PY%" -c "import app; app.health()" || goto fail
echo Open http://127.0.0.1:8000 after startup. Press Ctrl+C to stop.
start "" http://127.0.0.1:8000
"%PY%" -m uvicorn app:app --host 127.0.0.1 --port 8000
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Check the messages above. Use Python 3.12 and a writable folder.
pause
exit /b 1
