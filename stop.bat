@echo off
REM Stops the full stack started by run.bat.
REM
REM Usage:
REM   stop.bat          (stop containers, keep the database volume)
REM   stop.bat --wipe   (stop containers AND delete the database volume)

cd /d "%~dp0"

if "%1"=="--wipe" (
    echo Stopping and removing containers + database volume...
    docker compose down -v
) else (
    echo Stopping containers ^(database data is kept^)...
    docker compose down
)
