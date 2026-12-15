#!/usr/bin/env bash
# ==============================================================================
# KHỞI ĐỘNG MÔ PHỎNG 3D VẬT LÝ THẬT GAZEBO FORTRESS (TĂNG TỐC GPU RỜI NVIDIA)
# + FOXGLOVE BRIDGE (:8765) + ROSBRIDGE (:9090) LIÊN THÔNG WEB VOICE OS (:8085)
# Sinh viên: Nguyễn Văn Dịu (Lớp 2624CNT01) - GVHD: ThS. Hoàng Ngọc Hưng
# ==============================================================================
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$DIR"

HEADLESS=0
WORLD_KEY="${LUMI_GAZEBO_WORLD:-}"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --headless) HEADLESS=1 ;;
        --world)
            shift
            [ "$#" -gt 0 ] && WORLD_KEY="$1"
            ;;
        --world=*) WORLD_KEY="${1#--world=}" ;;
        --hpc) WORLD_KEY="hpc" ;;
        --vietnam) WORLD_KEY="vietnam" ;;
    esac
    shift
done

# Tự động khớp 1-1 với phong cảnh đang chọn trong config/lumi_scene.json nếu không truyền --world
if [ -z "$WORLD_KEY" ] && [ -f "$DIR/config/lumi_scene.json" ]; then
    WORLD_KEY="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); print(str(d.get("scene_id","")).strip().lower())' "$DIR/config/lumi_scene.json" 2>/dev/null || true)"
fi
WORLD_KEY="${WORLD_KEY:-vietnam}"
export LUMI_GAZEBO_WORLD="$WORLD_KEY"

echo "================================================================================"
echo "  GAZEBO FORTRESS 3D (GPU HARDWARE) | BỐI CẢNH: ${WORLD_KEY^^}"
echo "  + FOXGLOVE (:8765) + ROSBRIDGE (:9090)"
echo "================================================================================"

set +u
source /opt/ros/humble/setup.bash
if [ -f "$DIR/install/setup.bash" ]; then
    source "$DIR/install/setup.bash"
fi
set -u

[ -z "${DISPLAY:-}" ] && export DISPLAY=:0
[ -z "${WAYLAND_DISPLAY:-}" ] && export WAYLAND_DISPLAY=wayland-0
[ -z "${XDG_RUNTIME_DIR:-}" ] && [ -d "/mnt/wslg/runtime-dir" ] && export XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir
export PYTHONUNBUFFERED=1
export IGN_GAZEBO_RESOURCE_PATH="$DIR/simulation/models:${IGN_GAZEBO_RESOURCE_PATH:-}"
export GZ_SIM_RESOURCE_PATH="$DIR/simulation/models:${GZ_SIM_RESOURCE_PATH:-}"

if [ "$WORLD_KEY" = "hpc" ]; then
    WORLD_SDF="$DIR/simulation/worlds/hpc_campus_lumi_world.sdf"
elif [ "$WORLD_KEY" = "vietnam" ]; then
    WORLD_SDF="$DIR/simulation/worlds/vietnam_heritage_lumi_world.sdf"
elif [ -f "$DIR/simulation/worlds/scene_${WORLD_KEY}.sdf" ]; then
    WORLD_SDF="$DIR/simulation/worlds/scene_${WORLD_KEY}.sdf"
else
    WORLD_KEY="vietnam"
    export LUMI_GAZEBO_WORLD="$WORLD_KEY"
    WORLD_SDF="$DIR/simulation/worlds/vietnam_heritage_lumi_world.sdf"
fi
BRIDGE_YAML="$DIR/simulation/config/lumi_gazebo_bridge.yaml"
GUI_CFG="$DIR/simulation/config/lumi_gazebo_gui.config"
CTRL_NODE="$DIR/simulation/scripts/gazebo_lumi_controller.py"

for req in "$WORLD_SDF" "$BRIDGE_YAML" "$CTRL_NODE"; do
    if [ ! -f "$req" ]; then
        echo "[LỖI] Không tìm thấy tệp bắt buộc: $req" >&2
        exit 1
    fi
done

ROS_PORT="${ROS2_BRIDGE_PORT:-9090}"
FG_PORT="${FOXGLOVE_BRIDGE_PORT:-8765}"

# Dọn sạch tiến trình Gazebo/Bridge cũ bị treo trên cổng mặc định để tránh xung đột SIGSEGV & ăn RAM
if [ -z "${IGN_PARTITION:-}" ] && [ "$ROS_PORT" = "9090" ]; then
    pkill -TERM -f "hpc_campus_lumi_world.sdf" 2>/dev/null || true
    pkill -TERM -f "vietnam_heritage_lumi_world.sdf" 2>/dev/null || true
    pkill -TERM -f "simulation/worlds/scene_" 2>/dev/null || true
    pkill -TERM -f "lumi_gazebo_gui.config" 2>/dev/null || true
    pkill -TERM -f "gazebo_lumi_controller.py" 2>/dev/null || true
    pkill -TERM -f "lumi_gazebo_bridge.yaml" 2>/dev/null || true
    sleep 0.4
    pkill -KILL -f "hpc_campus_lumi_world.sdf" 2>/dev/null || true
    pkill -KILL -f "vietnam_heritage_lumi_world.sdf" 2>/dev/null || true
    pkill -KILL -f "simulation/worlds/scene_" 2>/dev/null || true
    pkill -KILL -f "lumi_gazebo_gui.config" 2>/dev/null || true
fi

CHILD_PIDS=()
CLEANED_UP=0
cleanup() {
    [ "$CLEANED_UP" -eq 1 ] && return
    CLEANED_UP=1
    echo -e "\n[*] Đang dừng an toàn Gazebo Fortress 3D, Foxglove Bridge và ROS Bridge..."
    for pid in "${CHILD_PIDS[@]:-}"; do
        if [ -n "$pid" ]; then
            pkill -TERM -P "$pid" 2>/dev/null || true
            kill -TERM "$pid" 2>/dev/null || true
        fi
    done
    sleep 0.5
    for pid in "${CHILD_PIDS[@]:-}"; do
        if [ -n "$pid" ]; then
            pkill -KILL -P "$pid" 2>/dev/null || true
            kill -KILL "$pid" 2>/dev/null || true
        fi
    done
}
trap cleanup SIGINT SIGTERM EXIT

# 1. Cầu nối ROS 2 <-> Gazebo Fortress (/cmd_vel, /odom, /scan, /camera/image_raw, /imu, /tf)
echo "[1/6] Kích hoạt Cầu nối ros_gz_bridge..."
ros2 run ros_gz_bridge parameter_bridge \
    --ros-args -p "config_file:=$BRIDGE_YAML" &
CHILD_PIDS+=($!)

# 2. Bộ điều khiển Robot Lumi 3D (Tiến/Lùi/Xoay/Dẫn đường 5 khu vực HPC + Né vật cản LiDAR)
echo "[2/6] Kích hoạt Bộ điều khiển Robot Lumi 3D (gazebo_lumi_controller)..."
python3 "$CTRL_NODE" &
CHILD_PIDS+=($!)

# 3. Cầu nối WebSocket rosbridge_server nối thẳng Web Voice OS (:8085) — bind 0.0.0.0 cho Windows & WSL2
BRIDGE_HOST="$(hostname -I 2>/dev/null | awk '{print $1}')"
BRIDGE_HOST="${BRIDGE_HOST:-127.0.0.1}"

if ros2 pkg executables rosbridge_server >/dev/null 2>&1; then
    echo "[3/6] Kích hoạt ROS Bridge WebSocket (ws://${BRIDGE_HOST}:${ROS_PORT})..."
    ros2 run rosbridge_server rosbridge_websocket \
        --ros-args -p "port:=${ROS_PORT}" -p address:=0.0.0.0 &
    CHILD_PIDS+=($!)
fi

# 4. Cầu nối Foxglove Studio cho bảng điều khiển 3D + Camera + Đồ thị trên Windows
if ros2 pkg executables foxglove_bridge >/dev/null 2>&1; then
    echo "[4/6] Kích hoạt Foxglove Bridge (ws://${BRIDGE_HOST}:${FG_PORT} — mở Foxglove Studio để kết nối)..."
    ros2 run foxglove_bridge foxglove_bridge \
        --ros-args -p "port:=${FG_PORT}" -p address:=0.0.0.0 &
    CHILD_PIDS+=($!)
fi

# 5. Khởi chạy Gazebo Fortress Physics + Sensors Server tách riêng
#    (Chạy llvmpipe riêng cho cảm biến nhỏ LiDAR 180-tia / Camera 240x135 giúp tránh lỗi mipmap D3D12 mà không tốn CPU vẽ màn hình!)
echo "[5/6] Khởi chạy Gazebo Fortress Physics & Sensor Server (250 Hz)..."
if [ "${LUMI_GAZEBO_HW_GL:-0}" != "1" ] && grep -qi microsoft /proc/version 2>/dev/null; then
    LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe ign gazebo -s -r "$WORLD_SDF" &
else
    ign gazebo -s -r "$WORLD_SDF" &
fi
SRV_PID=$!
CHILD_PIDS+=($SRV_PID)

if [ "$HEADLESS" -eq 1 ]; then
    echo "[6/6] Chế độ không cửa sổ (--headless) đang chạy ổn định."
    wait "$SRV_PID"
else
    # Chờ server nạp xong thế giới 3D (/scene/info) với timeout từng lần kiểm tra để không treo lâu
    for _ in $(seq 1 12); do
        if timeout 1.5 ign service -l 2>/dev/null | grep -q "scene/info"; then
            break
        fi
        sleep 0.35
    done
    sleep 0.3
    # 6. Khởi chạy Cửa sổ 3D Gazebo GUI trực tiếp trên GPU rời NVIDIA RTX (Ogre Hardware + Qt XCB — Mượt, nhẹ, không crash!)
    echo "[6/6] Mở cửa sổ Gazebo Fortress 3D tăng tốc GPU (NVIDIA RTX + XCB, góc nhìn trực diện Robot Lumi)..."
    unset LIBGL_ALWAYS_SOFTWARE GALLIUM_DRIVER || true
    export MESA_D3D12_DEFAULT_ADAPTER_NAME="${MESA_D3D12_DEFAULT_ADAPTER_NAME:-NVIDIA}"
    export QT_QPA_PLATFORM="xcb"
    if [ -f "$GUI_CFG" ]; then
        ign gazebo -g --gui-config "$GUI_CFG" || true
    else
        ign gazebo -g || true
    fi
fi
