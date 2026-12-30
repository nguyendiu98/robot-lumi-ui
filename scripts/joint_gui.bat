@echo off
setlocal
cd /d "%~dp0.."
title Joint State Publisher GUI - Dieu khien khop Robot
echo ================================================================================
echo   BANG DIEU KHIEN THANH TRUOT CAC KHOP ROBOT (JOINT STATE PUBLISHER GUI)
echo ================================================================================
echo [*] Nap mo hinh: simulation/urdf/turtlebot3_waffle.urdf
echo.

for /f "usebackq tokens=*" %%i in (`wsl wslpath -a -u "%CD%"`) do set "WSL_PROJECT_DIR=%%i"

if "%WSL_PROJECT_DIR%"=="" (
    set "WSL_PROJECT_DIR=/mnt/c/Users/NGUYEN DIU/Downloads/robot-lumi-ui"
)

wsl -d Ubuntu-22.04 bash -c "source /opt/ros/humble/setup.bash && export DISPLAY=:0 && ros2 run joint_state_publisher_gui joint_state_publisher_gui '%WSL_PROJECT_DIR%/simulation/urdf/turtlebot3_waffle.urdf'"

echo.
echo [*] Da dong bang dieu khien khop.
pause

