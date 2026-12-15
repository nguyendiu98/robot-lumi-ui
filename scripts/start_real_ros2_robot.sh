#!/usr/bin/env bash
# ==============================================================================
# scripts/start_real_ros2_robot.sh
# Khoi dong stack ROS 2 vat ly tren Raspberry Pi 4/5, Jetson, hoac Ubuntu Robot
#
# Yeu cau cai dat 1 lan tren may tinh nhung cua robot (Ubuntu 22.04 + ROS 2 Humble):
#   sudo apt update
#   sudo apt install -y ros-humble-rosbridge-suite ros-humble-rosapi
#
# Cach chay tren robot that:
#   bash scripts/start_real_ros2_robot.sh
#   # Hoac tuy chinh cong & ROS_DOMAIN_ID:
#   ROS_DOMAIN_ID=0 ROSBRIDGE_PORT=9090 bash scripts/start_real_ros2_robot.sh
#
# Sau khi khoi dong, xem dia chi IP cua robot bang lenh `hostname -I` va nhap
# vao tab "Khu vuc Robot -> Phan cung ROS 2 that" tren LUMI Web UI.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ROS_DISTRO="${ROS_DISTRO:-humble}"
ROSBRIDGE_PORT="${ROSBRIDGE_PORT:-9090}"
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-0}"

if [[ -f "/opt/ros/${ROS_DISTRO}/setup.bash" ]]; then
  # shellcheck disable=SC1090
  source "/opt/ros/${ROS_DISTRO}/setup.bash"
else
  echo "[LUMI-ROS2] Khong tim thay /opt/ros/${ROS_DISTRO}/setup.bash"
  echo "[LUMI-ROS2] Hay cai ROS 2 Humble/Jazzy hoac dat bien ROS_DISTRO phu hop."
  exit 1
fi

# Build workspace neu chua build
if [[ ! -f "${REPO_ROOT}/robot/install/setup.bash" ]]; then
  echo "[LUMI-ROS2] Dang build goi lumi_core lan dau bang colcon..."
  (cd "${REPO_ROOT}/robot" && colcon build --symlink-install --packages-select lumi_core)
fi

# shellcheck disable=SC1091
source "${REPO_ROOT}/robot/install/setup.bash"

ROBOT_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "=================================================================="
echo " LUMI REAL ROS 2 HARDWARE BRIDGE"
echo " - ROS_DISTRO    : ${ROS_DISTRO}"
echo " - ROS_DOMAIN_ID : ${ROS_DOMAIN_ID}"
echo " - WebSocket URL : ws://${ROBOT_IP:-<ROBOT_IP>}:${ROSBRIDGE_PORT}"
echo " - Topics        : /cmd_vel, /goal_pose, /odom, /scan, /battery_state"
echo "=================================================================="

exec ros2 launch lumi_core real_hardware_bringup.launch.py \
  rosbridge_port:="${ROSBRIDGE_PORT}" \
  enable_voice_pipeline:="${ENABLE_VOICE_PIPELINE:-false}" \
  enable_obstacle_avoider:="${ENABLE_OBSTACLE_AVOIDER:-false}"
