@echo off
setlocal
cd /d "%~dp0"

docker info >nul 2>&1
if errorlevel 1 (
    echo Inicie o Docker Desktop e tente novamente.
    pause
    exit /b 1
)

docker compose up --build --detach --wait --wait-timeout 180
if errorlevel 1 (
    echo Nao foi possivel iniciar a GesRec. Verifique o Docker Desktop.
    pause
    exit /b 1
)

start "" "http://127.0.0.1:5000"
endlocal
