"""Unit & regression tests for tb3_avoid, Desktop GUIs, configs, and infrastructure."""
import json
import math
import os
from pathlib import Path

import pytest
import yaml

from tb3_avoid.ai_audio_stt_nlp import EdgeSpeechProcessor
from tb3_avoid.obstacle_avoider import LaserScan, ObstacleAvoider
from tb3_avoid.robot_control_dashboard import RobotControlArbiter
from tb3_avoid.robot_expression_ui import RobotExpressionEngine
from tb3_avoid.tts_speaker_embedded import PiperEmbeddedSpeaker


ROOT = Path(__file__).resolve().parent.parent


def test_obstacle_avoider_inf_open_space_vs_nan_failsafe():
    avoider = ObstacleAvoider(use_ros=False)
    scan = LaserScan()
    scan.angle_min = -math.pi
    scan.angle_increment = (2.0 * math.pi) / 360.0
    scan.range_min = 0.12
    scan.range_max = 3.50

    # All +inf (open hallway) must evaluate to range_max, NOT 0.0!
    scan.ranges = [float("inf")] * 360
    front = avoider.sector_min(scan, -math.radians(30), math.radians(30))
    assert front == pytest.approx(3.50, 0.01)

    # All NaN (sensor failure) must fail-safe to 0.0!
    scan.ranges = [float("nan")] * 360
    assert avoider.sector_min(scan, -math.radians(30), math.radians(30)) == 0.0

    # Turn hysteresis avoids chattering when |left - right| < 0.05
    _, wz1, _ = avoider.compute_decision(front=0.45, left=1.50, right=0.50)
    _, wz2, _ = avoider.compute_decision(front=0.45, left=0.99, right=1.01)
    assert wz1 > 0 and wz2 > 0  # kept previous left turn within deadband


def test_arbiter_invariants_and_strict_allowlist():
    arb = RobotControlArbiter()
    # stop_distance >= safe_distance must be clamped below safe_distance
    arb.update_params({"safe_distance": 0.40, "stop_distance": 0.65})
    assert arb.stop_distance < arb.safe_distance

    # Unknown source must be rejected
    assert arb.arbitrate_cmd(0.15, 0.0, source="spoofed_source") is None

    # Mode switch refused while E-Stop active
    arb.trigger_emergency_stop()
    res = arb.set_mode(True)
    assert res["autonomous_enabled"] is False
    assert res["mode"] == "ESTOP_LOCKED"
    rel = arb.release_emergency_stop()
    assert rel["mode"] == "MANUAL_TELEOP"


def test_expression_engine_bridge_and_nan_safety():
    eng = RobotExpressionEngine(enable_hardware_led=False)
    assert hasattr(eng, "set_expression")
    res = eng.set_expression("Speaking", subtitle_en="Testing bridge")
    assert res["state"] == "Speaking"
    assert res["subtitle_en"] == "Testing bridge"

    # PiperEmbeddedSpeaker integrates cleanly with RobotExpressionEngine
    speaker = PiperEmbeddedSpeaker()
    lat = speaker.speak_synchronized("Hello Lumi", ui_bridge=eng)
    assert lat >= 100
    assert eng.current_state == "IdleSafe"

    # NaN distance fail-safes to StopWarning
    r_nan = eng.update_expression(float("nan"))
    assert r_nan["state"] == "StopWarning"

    # Case-insensitive voice_state
    r_voice = eng.update_expression(1.5, voice_state="SPEAKING")
    assert r_voice["state"] == "Speaking"


def test_edge_speech_processor_no_hallucination_on_silence(tmp_path):
    db_file = str(tmp_path / "edge.db")
    proc = EdgeSpeechProcessor(db_path=db_file)

    class _SilentWhisper:
        def transcribe(self, *args, **kwargs):
            return [], None

    proc.stt_model = _SilentWhisper()
    text, _ = proc.transcribe_and_log(audio_data=b"\x00" * 320, front_lidar_m=1.0)
    assert text == ""  # Never fabricates motion commands on real silence!
    assert len(proc.get_latest_metrics(limit=1000)) == 1


def test_manual_teleop_non_ros_and_angular_sector():
    import importlib.util
    spec = importlib.util.spec_from_file_location("manual_teleop_gui", str(ROOT / "simulation/scripts/manual_teleop_gui.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    node = mod.TeleopNode(use_ros=False)
    scan = LaserScan()
    scan.angle_min = 0.0  # Real TurtleBot3 convention: 0 deg = front!
    scan.angle_increment = (2.0 * math.pi) / 360.0
    scan.range_min = 0.12
    scan.range_max = 3.50
    scan.ranges = [2.5] * 360
    scan.ranges[0] = 0.42  # Obstacle directly in front at index 0
    node.scan_cb(scan)
    assert node.front_dist == pytest.approx(0.42, 0.01)


def test_configs_and_infrastructure_standards():
    audio = json.loads((ROOT / "config/audio_params.json").read_text(encoding="utf-8"))
    assert audio["audio_io"]["buffer_size_frames"] == 480

    rules = yaml.safe_load((ROOT / "config/dialogue_rules.yaml").read_text(encoding="utf-8"))
    ln_patterns = rules["language_rules"]["vi"]["phonetic_checks"][0]["patterns"]
    assert "ăn no" not in ln_patterns

    diff = yaml.safe_load((ROOT / "config/diff_drive_controllers.yaml").read_text(encoding="utf-8"))
    assert diff["diff_drive_base_controller"]["ros__parameters"]["enable_odom_tf"] is False

    nav2 = yaml.safe_load((ROOT / "config/nav2_params.yaml").read_text(encoding="utf-8"))
    assert nav2["bt_navigator"]["ros__parameters"]["odom_topic"] == "/odometry/filtered"
    assert "max_allowed_time_to_collision_up_to_carrot" in nav2["controller_server"]["ros__parameters"]["FollowPath"]

    passwd_lines = [ln for ln in (ROOT / "infra/mosquitto/passwd.example").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(passwd_lines) == 3
    for ln in passwd_lines:
        assert not ln.startswith("#")
        assert ":$7$101$" in ln

    assert (ROOT / "infra/laravel-admin/app/Http/Controllers/Controller.php").is_file()
    assert (ROOT / "infra/laravel-admin/config/lumi.php").is_file()
