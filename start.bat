@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Robot Lumi Autonomous OS v10.0
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
set "ARGS=%*"
if "%ARGS%"=="" set "ARGS=--autonomous"
echo [*] Dang khoi dong Robot LUMI Autonomous OS v10.0...
where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python -u main.py %ARGS%
) else (
    py -3 -u main.py %ARGS%
)
exit /b %ERRORLEVEL%
