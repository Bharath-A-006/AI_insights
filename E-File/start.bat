@echo off
setlocal
cd /d "%~dp0"

title CYRA Dashboard Launcher

echo ============================================
echo   CYRA - Autonomous AI Persona Agent
echo   One click: starts the server automatically
echo   and opens the dashboard for you.
echo ============================================
echo.

REM Location of the virtualenv interpreter (fall back to system python)
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

REM ---------------------------------------------------------------
REM Step 1 - If the server is ALREADY running, just open the page.
REM ---------------------------------------------------------------
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/agent/status' -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if not errorlevel 1 (
    echo Server is already running. Opening the dashboard...
    start http://127.0.0.1:8000
    exit /b 0
)

REM ---------------------------------------------------------------
REM Step 2 - Make sure dependencies are installed (no-op if done).
REM ---------------------------------------------------------------
echo [1/2] Checking dependencies...
"%PY%" -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies. See messages above.
    pause
    exit /b 1
)

REM ---------------------------------------------------------------
REM Step 3 - Start the server in its own window (auto-publishing).
REM The agent auto-starts on boot - no manual API call, no manual steps.
REM Close the "CYRA Server" window to stop the agent later.
REM ---------------------------------------------------------------
echo [2/2] Starting the server automatically...
start "CYRA Server" /min "%PY%" -m uvicorn main:app --host 0.0.0.0 --port 8000

REM ---------------------------------------------------------------
REM Step 4 - Wait until the server is ready, then open the dashboard.
REM ---------------------------------------------------------------
echo Waiting for the server to be ready...
powershell -NoProfile -Command "$up = $false; for ($i = 0; $i -lt 60; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/agent/status' -TimeoutSec 1; if ($r.StatusCode -eq 200) { $up = $true; break } } catch { }; Start-Sleep -Milliseconds 500 }; if ($up) { Start-Process 'http://127.0.0.1:8000'; Write-Host 'Dashboard opened.' } else { Write-Host 'Server did not start in time - check the CYRA Server window.' }"

echo.
echo Done. The dashboard is open and the agent is publishing on its own.
echo The server runs in the "CYRA Server" window - close it to stop.
echo.
endlocal