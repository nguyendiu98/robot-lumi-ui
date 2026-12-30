@echo off
chcp 65001 >nul
title Robot Lumi 3D - Gazebo Fortress (GPU) + Foxglove (:8765)
cd /d "%~dp0.."

for /f "tokens=1" %%W in ('wsl -d Ubuntu-22.04 hostname -I 2^>nul') do set "WSL_IP=%%W"
if not defined WSL_IP set "WSL_IP=127.0.0.1"

echo ================================================================================
echo   KHOI DONG MO PHONG 3D VAT LY THAT GAZEBO FORTRESS (GPU NVIDIA) + FOXGLOVE
echo   - ROS 2 Bridge (Web Voice OS :8085): ws://%WSL_IP%:9090
echo   - Foxglove Studio WebSocket:         ws://%WSL_IP%:8765
echo ================================================================================
echo.

for /f "delims=" %%I in ('wsl -d Ubuntu-22.04 wslpath -a "%CD%"') do set "WSL_DIR=%%I"
wsl -d Ubuntu-22.04 bash -c "cd '%WSL_DIR%' && bash simulation/scripts/run_gazebo_foxglove.sh"
if errorlevel 1 (
    echo.
    echo [CANH BAO] Gazebo 3D da dung lai voi ma loi %errorlevel%.
    pause
)
