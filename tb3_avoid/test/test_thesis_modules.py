#!/usr/bin/env python3
"""
Bộ kiểm thử đơn vị tự động đánh giá các mô-đun đề tài tốt nghiệp:
"Hệ thống mô phỏng và điều khiển robot thông minh trên nền tảng ROS 2 Humble, Gazebo và Edge AI Python"
Bao gồm:
1. Bộ điều phối vận hành & E-Stop (RobotControlArbiter)
2. Giao diện 6 trạng thái biểu cảm (RobotExpressionEngine)
3. Thuật toán né vật cản Sector-Min 3 vùng (ObstacleAvoider)
4. Nhận dạng giọng nói Edge AI & SQLite3 (EdgeSpeechProcessor)
5. Tổng hợp giọng nói Piper Neural TTS (PiperEmbeddedSpeaker)
"""
import math
import os
import sys
import pytest
import sqlite3
import time

test_dir = os.path.dirname(os.path.abspath(__file__))
pkg_dir = os.path.dirname(test_dir)
root_dir = os.path.dirname(pkg_dir)
for p in [root_dir, pkg_dir, os.path.join(pkg_dir, "tb3_avoid")]:
    if p not in sys.path:
        sys.path.insert(0, p)

from tb3_avoid.robot_control_dashboard import RobotControlArbiter, GLOBAL_ROBOT_ARBITER
from tb3_avoid.robot_expression_ui import RobotExpressionEngine, EXPRESSION_PROFILES
from tb3_avoid.obstacle_avoider import ObstacleAvoider, LaserScan
from tb3_avoid.ai_audio_stt_nlp import EdgeSpeechProcessor
from tb3_avoid.tts_speaker_embedded import PiperEmbeddedSpeaker



def test_arbiter_initial_state():
    arbiter = RobotControlArbiter()
    status = arbiter.get_status()
    assert status["mode"] == "MANUAL_TELEOP"
    assert status["estop_triggered"] is False
    assert status["safe_distance"] == 0.60
    assert status["stop_distance"] == 0.35
    assert status["linear_speed"] == 0.15
    assert status["angular_speed"] == 0.50


def test_arbiter_emergency_stop():
    arbiter = RobotControlArbiter()
    res = arbiter.trigger_emergency_stop()
    assert res["estop_triggered"] is True
    assert arbiter.estop_triggered is True

    # Khi kích hoạt E-Stop, lệnh điều khiển phải bị chặn và trả về (0.0, 0.0)
    cmd = arbiter.arbitrate_cmd(0.20, 0.0, source="manual")
    assert cmd == (0.0, 0.0)

    # Mở khóa E-stop
    res_unlock = arbiter.release_emergency_stop()
    assert res_unlock["estop_triggered"] is False
    assert arbiter.estop_triggered is False


def test_arbiter_mode_switch():
    arbiter = RobotControlArbiter()
    res = arbiter.set_mode(True)
    assert res["autonomous_enabled"] is True
    assert res["mode"] == "AUTONOMOUS_SECTOR_MIN"

    # Ở chế độ Auto, lệnh auto được chấp nhận
    cmd_auto = arbiter.arbitrate_cmd(0.15, 0.0, source="auto")
    assert cmd_auto == (0.15, 0.0)

    # Ở chế độ Auto, lệnh manual teleop bị từ chối
    cmd_manual = arbiter.arbitrate_cmd(0.15, 0.0, source="manual")
    assert cmd_manual is None


def test_arbiter_parameter_update():
    arbiter = RobotControlArbiter()
    arbiter.update_params({
        "safe_distance": 0.75,
        "stop_distance": 0.40,
        "linear_speed": 0.18,
        "angular_speed": 0.60
    })
    status = arbiter.get_status()
    assert status["safe_distance"] == 0.75
    assert status["stop_distance"] == 0.40
    assert status["linear_speed"] == 0.18
    assert status["angular_speed"] == 0.60


def test_expression_engine_6_states():
    engine = RobotExpressionEngine()
    assert engine.current_state == "IdleSafe"
    assert len(EXPRESSION_PROFILES) == 6

    # 1. IdleSafe (khoảng cách thông thoáng >= 0.60m)
    r1 = engine.update_expression(front_dist=1.5, voice_state="IDLE")
    assert r1["state"] == "IdleSafe"
    assert r1["led_hex"] == "#38BDF8"

    # 2. Listening (VAD kích hoạt)
    r2 = engine.update_expression(front_dist=1.5, voice_state="Listening")
    assert r2["state"] == "Listening"
    assert r2["led_hex"] == "#4ADE80"

    # 3. Thinking (vùng cảnh báo 0.35m <= front < 0.60m)
    r3 = engine.update_expression(front_dist=0.45, voice_state="IDLE")
    assert r3["state"] == "Thinking"
    assert r3["led_hex"] == "#FACC15"

    # 4. Speaking (TTS phát âm)
    r4 = engine.update_expression(front_dist=1.5, voice_state="Speaking")
    assert r4["state"] == "Speaking"
    assert r4["led_hex"] == "#F472B6"

    # 5. Encouraging (hoàn thành điều hướng an toàn)
    r5 = engine.update_expression(front_dist=1.5, voice_state="IDLE", nav_completed=True)
    assert r5["state"] == "Encouraging"
    assert r5["led_hex"] == "#22C55E"

    # 6. StopWarning (nguy hiểm < 0.35m)
    r6 = engine.update_expression(front_dist=0.20, voice_state="IDLE")
    assert r6["state"] == "StopWarning"
    assert r6["led_hex"] == "#EF4444"


def test_obstacle_avoider_decision_logic():
    avoider = ObstacleAvoider()

    # Kịch bản 1: Phía trước thông thoáng (front >= 0.60m)
    vx1, wz1, a1 = avoider.compute_decision(front=1.20, left=1.50, right=1.40)
    assert a1 == "FORWARD_SAFE"
    assert vx1 == 0.15
    assert wz1 == 0.0

    # Kịch bản 2: Vật cản vào vùng cảnh báo (0.35m <= front < 0.60m), bên trái thoáng hơn
    vx2, wz2, a2 = avoider.compute_decision(front=0.50, left=1.20, right=0.40)
    assert a2 == "DECEL_AND_AVOID"
    assert vx2 == 0.075
    assert wz2 > 0.0  # Quay trái

    # Kịch bản 3: Vật cản vào ngưỡng dừng (< 0.35m), bên phải thoáng hơn
    vx3, wz3, a3 = avoider.compute_decision(front=0.25, left=0.40, right=1.20)
    assert a3 == "STOP_AND_SPIN"
    assert vx3 == 0.0
    assert wz3 < 0.0  # Quay phải


def test_obstacle_avoider_sector_min():
    avoider = ObstacleAvoider()
    scan = LaserScan()
    # Giả lập 360 tia (1 độ/tia)
    scan.angle_min = -math.pi
    scan.angle_increment = (2 * math.pi) / 360
    scan.range_min = 0.12
    scan.range_max = 3.50
    scan.ranges = [2.0] * 360

    # Đặt một vật cản ở góc 0 rad (chính giữa phía trước) cự ly 0.55m
    idx_center = int(math.pi / scan.angle_increment)
    scan.ranges[idx_center] = 0.55

    min_front = avoider.sector_min(scan, -math.radians(30), math.radians(30))
    assert pytest.approx(min_front, 0.01) == 0.55


def test_database_experiment_logs(tmp_path):
    db_file = str(tmp_path / "robot_local_store.db")
    processor = EdgeSpeechProcessor(db_path=db_file)

    transcript, latency = processor.transcribe_and_log(front_lidar_m=1.25)
    assert len(transcript) > 0
    assert latency >= 50

    metrics = processor.get_latest_metrics(limit=5)
    assert len(metrics) == 1
    assert metrics[0]["front_dist_m"] == 1.25
    assert metrics[0]["transcript"] == transcript

    # Kiểm tra cấu trúc 6 bảng nội bộ
    with sqlite3.connect(db_file) as conn:
        tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        assert "NhatKyDoTreThucNghiem" in tables
        assert "ThongSoVanHanh" in tables
        assert "NhatKyLidarSector" in tables
        assert "TrangThaiBieuCam" in tables
        assert "LichSuLenhCmdVel" in tables
        assert "NhatKySuCoAnToan" in tables


def test_tts_player_pipeline():
    speaker = PiperEmbeddedSpeaker()
    lat = speaker.speak_synchronized("Robot TurtleBot3 Waffle đã sẵn sàng.")
    assert lat >= 100
