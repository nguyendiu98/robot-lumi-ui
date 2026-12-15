import os
from glob import glob
from setuptools import setup, find_packages

package_name = 'tb3_avoid'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.sdf')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*.urdf')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml') + glob('config/*.config') + glob('config/*.json')),
        (os.path.join('share', package_name, 'scripts'), glob('scripts/*.py') + glob('scripts/*.sh')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Nguyễn Văn Dịu',
    maintainer_email='diu.nv.2624@bachkhoa.edu.vn',
    description='Hệ thống mô phỏng và điều khiển robot thông minh tránh vật cản TurtleBot3 Waffle trên nền tảng ROS 2 Humble, Gazebo Fortress và Edge AI Python',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'obstacle_avoider = tb3_avoid.obstacle_avoider:main',
            'robot_control_dashboard = tb3_avoid.robot_control_dashboard:main',
            'robot_expression_ui = tb3_avoid.robot_expression_ui:main',
            'ai_audio_stt_nlp = tb3_avoid.ai_audio_stt_nlp:main',
            'tts_speaker_embedded = tb3_avoid.tts_speaker_embedded:main',
        ],
    },
)
