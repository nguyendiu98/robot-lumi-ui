@echo off
setlocal
cd /d "%~dp0.."
title Teleop Twist Keyboard - Lai Robot bang Ban phim
echo ================================================================================
echo   DIEU KHIEN ROBOT BANG BAN PHIM (TELEOP TWIST KEYBOARD)
echo ================================================================================
echo   [i] : Tien thang      [k] : Phanh dung lai     [,] : Lui lai
echo   [j] : Quay sang trai  [l] : Quay sang phai
echo   [u] / [o] : Re cheo trai / phai
echo   [q] / [z] : Tang / Giam toc do di chuyen
echo ================================================================================
echo.

wsl -d Ubuntu-22.04 bash -c "source /opt/ros/humble/setup.bash && ros2 run teleop_twist_keyboard teleop_twist_keyboard"

echo.
echo [*] Da dong che do dieu khien ban phim.
pause

