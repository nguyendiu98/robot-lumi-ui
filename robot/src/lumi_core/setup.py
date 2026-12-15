from glob import glob
import os
from setuptools import find_packages, setup

package_name = 'lumi_core'
fixed_audio = glob(os.path.join('..', '..', 'audio_fixed', '*.wav'))
data_files = [
    ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ('share/' + package_name + '/config', glob('config/*.yaml')),
]
if fixed_audio:
    data_files.append(('share/' + package_name + '/audio_fixed', fixed_audio))

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=data_files,
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Nhom Robot Lumi',
    maintainer_email='nhom@example.com',
    description='Robot Lumi: goi ROS 2 chuan cho giao tiep ngoai ngu thong minh',
    license='MIT',
    entry_points={
        'console_scripts': [
            'heartbeat_node = lumi_core.nodes.heartbeat_node:main',
            'state_manager_node = lumi_core.nodes.state_manager_node:main',
            'audio_capture_node = lumi_core.nodes.audio_capture_node:main',
            'stt_node = lumi_core.nodes.stt_node:main',
            'dialogue_node = lumi_core.nodes.dialogue_node:main',
            'tts_node = lumi_core.nodes.tts_node:main',
            'player_node = lumi_core.nodes.player_node:main',
            'mqtt_bridge_node = lumi_core.nodes.mqtt_bridge_node:main',
            'hardware_hal_node = lumi_core.nodes.hardware_hal_node:main',
        ],
    },
)
