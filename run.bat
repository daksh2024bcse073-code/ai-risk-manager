@echo off
REM One-command startup for the whole project on Windows: Postgres +
REM backend API + frontend, then the full ML pipeline (synthetic
REM dataset -> features -> rule engine -> trained models).
REM
REM Usage (from cmd.exe or PowerShell, in this folder):
REM   run.bat
REM
REM Requires Docker Desktop to be running. That's it - no local
REM Python/Node/Postgres setup needed.

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==========================================================
echo  AI Risk Manager - starting the full stack
echo ==========================================================

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker doesn't seem to be running. Start Docker Desktop, then re-run run.bat.
    exit /b 1
)

echo Building and starting Postgres, the backend API, and the frontend...
docker compose up -d --build
if errorlevel 1 (
    echo docker compose up failed. See the error above.
    exit /b 1
)

echo.
echo Waiting for the backend to become healthy...
set attempts=0

:waitloop
curl -sf http://localhost:8000/health >nul 2>&1
if not errorlevel 1 goto ready

set /a attempts+=1
if !attempts! GEQ 90 (
    echo.
    echo The backend didn't come up in time. Check the logs with:
    echo   docker compose logs backend
    exit /b 1
)
timeout /t 2 /nobreak >nul
goto waitloop

:ready
echo Backend is up.

echo.
echo Running the full ML pipeline (dataset -^> features -^> rule engine -^> model training)...
docker compose run --rm backend python scripts/run_all_ml.py

echo.
echo ==========================================================
echo  Everything is running.
echo.
echo    Frontend:          http://localhost:5173
echo    Backend API docs:  http://localhost:8000/docs
echo.
echo  ML pipeline outputs are on your machine in .\data and .\ml\models
echo  (generated inside the container, mounted out to the host).
echo.
echo  Useful commands:
echo    docker compose logs -f          (follow logs)
echo    stop.bat                        (stop everything)
echo    stop.bat --wipe                 (stop and also wipe the database)
echo    run.bat                         (re-run any time; safe to repeat)
echo ==========================================================

endlocal
