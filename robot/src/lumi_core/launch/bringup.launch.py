"""Khởi động các node của Robot Lumi: ros2 launch lumi_core bringup.launch.py (v9.0)."""
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    try:
        cfg = os.path.join(get_package_share_directory('lumi_core'), 'config', 'lumi.yaml')
    except Exception:
        cfg = os.path.join(os.path.dirname(__file__), '..', 'config', 'lumi.yaml')

    # Tránh tranh chấp ALSA/PortAudio (AUD-02): mặc định tắt 4 node âm thanh khi LUMI_AUDIO_OWNER=WEB_BROWSER
    audio_owner = os.getenv('LUMI_AUDIO_OWNER', 'ROS2_BOARD').strip().upper()
    default_voice = 'false' if audio_owner == 'WEB_BROWSER' else 'true'

    voice_arg = DeclareLaunchArgument(
        'enable_voice_pipeline',
        default_value=default_voice,
        description='Bật 4 node âm thanh (audio_capture, stt, tts, player); đặt false khi trình duyệt giữ Micro/Loa.'
    )
    enable_voice = LaunchConfiguration('enable_voice_pipeline')

    core_nodes = [
        'heartbeat_node',
        'state_manager_node',
        'dialogue_node',
        'mqtt_bridge_node',
    ]
    voice_nodes = [
        'audio_capture_node',
        'stt_node',
        'tts_node',
        'player_node',
    ]

    params = [cfg] if os.path.isfile(cfg) else []
    actions = [voice_arg]
    for n in core_nodes:
        actions.append(
            Node(
                package='lumi_core',
                executable=n,
                name=n,
                output='screen',
                parameters=params,
                respawn=True,
                respawn_delay=3.0,
            )
        )
    for n in voice_nodes:
        actions.append(
            Node(
                package='lumi_core',
                executable=n,
                name=n,
                output='screen',
                parameters=params,
                respawn=True,
                respawn_delay=3.0,
                condition=IfCondition(enable_voice),
            )
        )
    return LaunchDescription(actions)
