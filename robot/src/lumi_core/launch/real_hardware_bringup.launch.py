"""real_hardware_bringup.launch.py: Khoi dong tron bo ROS 2 cho robot vat ly that.

Chay tren Raspberry Pi 4/5, Jetson Orin/Nano, hoac PC Ubuntu ket noi base TurtleBot3 / custom base:
    ros2 launch lumi_core real_hardware_bringup.launch.py rosbridge_port:=9090

Bao gom:
1. rosbridge_websocket (cong mac dinh 9090) — giao tiep RFC-6455 hai chieu voi LUMI Web Server
2. rosapi_node — cung cap dich vu /rosapi/topics de LUMI tu dong phat hien topic that tren robot
3. lumi_core/hardware_hal_node — doc hardware_pins.yaml, bao ve E-STOP + Watchdog 600ms cho /cmd_vel,
   dieu khien Servo Pan/Tilt + LED + INA219 va chuyen doi /robot/nav_goal -> Nav2 /goal_pose
4. lumi_core/bringup.launch.py — cac node giao tiep/trang thai loi cua LUMI
5. (Tuy chon) tb3_avoid/obstacle_avoider — tranh vat can LiDAR phan xa tuc thi
"""
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    try:
        lumi_share = get_package_share_directory("lumi_core")
    except Exception:
        lumi_share = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    bringup_path = os.path.join(lumi_share, "launch", "bringup.launch.py")

    rosbridge_port_arg = DeclareLaunchArgument(
        "rosbridge_port",
        default_value="9090",
        description="Cong WebSocket cua rosbridge_server de LUMI Web Server ket noi.",
    )
    enable_voice_arg = DeclareLaunchArgument(
        "enable_voice_pipeline",
        default_value="false",
        description="Bat pipeline micro/loa tren board ROS 2 (false khi dung micro trinh duyet).",
    )
    enable_avoider_arg = DeclareLaunchArgument(
        "enable_obstacle_avoider",
        default_value="false",
        description="Bat node tranh vat can LiDAR tu dong tb3_avoid/obstacle_avoider.",
    )
    max_linear_arg = DeclareLaunchArgument(
        "max_linear_mps",
        default_value="0.45",
        description="Gioi han van toc tinh tien an toan (m/s) cho phan cung that.",
    )
    watchdog_arg = DeclareLaunchArgument(
        "watchdog_timeout_s",
        default_value="0.60",
        description="Thoi gian Watchdog (giay) tu dong dung /cmd_vel khi mat tin hieu mang.",
    )

    rosbridge_node = Node(
        package="rosbridge_server",
        executable="rosbridge_websocket",
        name="rosbridge_websocket",
        output="screen",
        parameters=[
            {
                "port": LaunchConfiguration("rosbridge_port"),
                "address": "0.0.0.0",
                "retry_startup_delay": 2.0,
            }
        ],
        respawn=True,
        respawn_delay=3.0,
    )

    rosapi_node = Node(
        package="rosapi",
        executable="rosapi_node",
        name="rosapi",
        output="screen",
        respawn=True,
        respawn_delay=3.0,
    )

    hal_node = Node(
        package="lumi_core",
        executable="hardware_hal_node",
        name="hardware_hal_node",
        output="screen",
        parameters=[
            {
                "max_linear_mps": LaunchConfiguration("max_linear_mps"),
                "watchdog_timeout_s": LaunchConfiguration("watchdog_timeout_s"),
            }
        ],
        respawn=True,
        respawn_delay=2.0,
    )

    avoider_node = Node(
        package="tb3_avoid",
        executable="obstacle_avoider",
        name="obstacle_avoider",
        output="screen",
        condition=IfCondition(LaunchConfiguration("enable_obstacle_avoider")),
        respawn=True,
        respawn_delay=3.0,
    )

    lumi_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(bringup_path),
        launch_arguments={
            "enable_voice_pipeline": LaunchConfiguration("enable_voice_pipeline"),
        }.items(),
    )

    return LaunchDescription(
        [
            rosbridge_port_arg,
            enable_voice_arg,
            enable_avoider_arg,
            max_linear_arg,
            watchdog_arg,
            rosbridge_node,
            rosapi_node,
            hal_node,
            avoider_node,
            lumi_bringup,
        ]
    )
