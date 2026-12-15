@echo off
setlocal
chcp 65001 >nul
title Robot LUMI - Ha tang May chu Quan tri (Laravel / Mock Server)
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"

echo ====================================================================
echo   KHOI DONG HA TANG MAY CHU ROBOT LUMI (MQTT + LARAVEL + MYSQL)
echo ====================================================================

rem Kiem tra nhanh named pipe Docker Engine (< 5ms) de tranh docker info treo 30-60s khi Docker dang tat
set "DOCKER_READY=0"
if exist "\\.\pipe\docker_engine" (
    powershell -NoProfile -Command "$p = Start-Process docker -ArgumentList 'info' -NoNewWindow -PassThru -RedirectStandardOutput NUL -RedirectStandardError NUL; if ($p.WaitForExit(3500) -and $p.ExitCode -eq 0) { exit 0 } else { try { $p.Kill() } catch {}; exit 1 }" >nul 2>&1
    if %ERRORLEVEL% equ 0 set "DOCKER_READY=1"
)

if "%DOCKER_READY%"=="1" (
    echo [*] Docker Engine dang hoat dong: Khoi dong he thong qua Docker Compose...
    cd /d "%~dp0"
    docker compose up -d
    echo.
    echo [+] Da kich hoat cac dich vu:
    echo     - Mosquitto MQTT:  mqtt://localhost:1883 ^& ws://localhost:9001
    echo     - MySQL 8.0:       localhost:3306 (user: lumi, db: lumi)
    echo     - Laravel Admin:   http://localhost:8000
    echo     - Man hinh Kiosk:  http://localhost:8000/kiosk/kiosk.html
    echo.
    pause
    exit /b 0
)

echo [!] Docker Desktop chua bat — chuyen ngay sang che do May chu Quan tri Python (khong cho treo).
echo     (Neu muon chay Laravel + MySQL + MQTT day du, hay bat Docker Desktop truoc roi chay lai file nay.)
echo.
cd /d "%~dp0.."
where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python -u server/mock_server.py
) else (
    py -3 -u server/mock_server.py
)
if errorlevel 1 pause
