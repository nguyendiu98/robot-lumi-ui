import os

# Mở rộng __path__ vào gói con tb3_avoid/tb3_avoid để `import tb3_avoid.<module>`
# hoạt động đồng nhất từ thư mục gốc dự án mà không bị shadowing.
_pkg_dir = os.path.dirname(os.path.abspath(__file__))
_inner_dir = os.path.join(_pkg_dir, "tb3_avoid")
if os.path.isdir(_inner_dir) and _inner_dir not in __path__:
    __path__.insert(0, _inner_dir)

try:
    from tb3_avoid.obstacle_avoider import ObstacleAvoider
    from tb3_avoid.robot_control_dashboard import RobotControlArbiter, GLOBAL_ROBOT_ARBITER
    from tb3_avoid.robot_expression_ui import RobotExpressionEngine, GLOBAL_EXPRESSION_ENGINE, EXPRESSION_PROFILES
    from tb3_avoid.ai_audio_stt_nlp import EdgeSpeechProcessor
    from tb3_avoid.tts_speaker_embedded import PiperEmbeddedSpeaker
except ImportError:
    pass
