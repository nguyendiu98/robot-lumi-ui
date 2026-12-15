#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_sprint3_robotics_safety_and_fuzz.py
Comprehensive Verification Suite for Sprint 3 (#161-#215):
- ROS 2 Safety Kernel: RobotControlArbiter NaN/Inf/bool fail-safe, ObstacleAvoider NaN/corrupt LaserScan,
  RobotExpressionEngine & ReSpeakerLedRingDriver validation.
- Capability Registry Anti-Hijack Guards (personal narratives & philosophical questions).
- RuntimeSupervisor NaN/bool tuning rejection & JSONL finite/secret sanitization.
- DevAndLifeSkillsEngine (HTTP codes, Big-O, CSPRNG Password, Unix Timestamp, CIDR Subnet, Word Count,
  BMR/TDEE, Water Intake, 90-min Sleep Cycles, Loan EMI, Bill Split, 2D/3D Geometry).
- 120+ Adversarial Fuzzing Inputs across ALL AI & utility engines asserting ZERO unhandled crashes.
"""
import json
import math
import os
import pytest

from lumi_os.ai.cognitive_skills import CognitiveSkillsEngine
from lumi_os.ai.dev_and_life_skills import DevAndLifeSkillsEngine
from lumi_os.ai.engine import ConversationEngine
from lumi_os.ai.polyglot import PolyglotIntelligenceEngine
from lumi_os.ai.temporal import TemporalDateTimeEngine
from lumi_os.ai.utilities import SmartConverterEngine
from lumi_os.ai.workspace_tasks import SmartTaskListManager
from lumi_os.runtime.auto_qa import run_auto_backend_qa
from lumi_os.runtime.supervisor import RuntimeSupervisor
from robot.lumi_core.capability_registry import (
    parse_advanced_motion_command,
    parse_capability_inquiry,
    parse_vision_voice_command,
)
try:
    from tb3_avoid.obstacle_avoider import ObstacleAvoider
    from tb3_avoid.robot_control_dashboard import DashboardROSNode, RobotControlArbiter
    from tb3_avoid.robot_expression_ui import RobotExpressionEngine
except ImportError:
    from simulation.tb3_avoid.obstacle_avoider import ObstacleAvoider
    from simulation.tb3_avoid.robot_control_dashboard import DashboardROSNode, RobotControlArbiter
    from simulation.tb3_avoid.robot_expression_ui import RobotExpressionEngine


def test_ros2_arbiter_and_obstacle_avoider_nan_failsafe():
    arb = RobotControlArbiter()

    # Critical safety bug regression: NaN/Inf/bool must NEVER become full forward speed (0.60 m/s)
    for bad_vx, bad_wz in [
        (float("nan"), 0.0),
        (0.2, float("nan")),
        (float("inf"), 0.0),
        (-float("inf"), 0.0),
        (True, 0.0),
        ("not_a_float", 0.0),
    ]:
        out = arb.arbitrate_cmd(bad_vx, bad_wz, source="manual")
        assert out == (0.0, 0.0), f"Unsafe velocity output for ({bad_vx}, {bad_wz}): {out}"

    # Invalid update_params must preserve valid finite bounds
    arb.update_params({"safe_distance": float("nan"), "stop_distance": float("inf"), "linear_speed": True, "angular_speed": "bad"})
    st = arb.get_status()
    assert math.isfinite(st["safe_distance"]) and 0.30 <= st["safe_distance"] <= 1.50
    assert math.isfinite(st["stop_distance"]) and st["stop_distance"] < st["safe_distance"]
    assert math.isfinite(st["linear_speed"]) and math.isfinite(st["angular_speed"])

    # ObstacleAvoider NaN/Inf/negative clamping
    av = ObstacleAvoider(use_ros=False)
    vx, wz, action = av.compute_decision(float("nan"), float("inf"), float("nan"), safe=float("nan"), stop=float("inf"), v=float("inf"), w=float("nan"))
    assert vx == 0.0 and math.isfinite(wz) and action == "STOP_AND_SPIN"

    vx2, wz2, action2 = av.compute_decision(2.0, 2.0, 2.0, v=999.0, w=999.0)
    assert 0.0 <= vx2 <= 0.60 and wz2 == 0.0 and action2 == "FORWARD_SAFE"

    class CorruptScan:
        ranges = [None, "oops", True, float("nan"), float("-inf"), -5.0, 0.45, float("inf")]
        range_min = 0.12
        range_max = 3.50
        angle_min = -0.2
        angle_increment = 0.05

    sec = av.sector_min(CorruptScan(), -0.5, 0.5)
    assert math.isfinite(sec) and abs(sec - 0.45) < 1e-6

    # DashboardROSNode.on_scan with corrupt LaserScan does not crash
    dash = DashboardROSNode(arb)
    dash.on_scan(CorruptScan())
    assert math.isfinite(arb.front_dist)


def test_ros2_expression_engine_and_antihijack_guards():
    eng = RobotExpressionEngine(enable_hardware_led=False)
    for bad in (None, float("nan"), float("-inf"), -1.0, "bad", True):
        r = eng.update_expression(bad)
        assert r["state"] == "StopWarning"

    # Invalid LED hex rejected without corrupting state
    valid_before = eng.led_driver.current_color
    res = eng.led_driver.set_ring_color("javascript:alert(1)")
    assert res["hex_color"] == valid_before

    # Natural conversation anti-hijack guards
    assert parse_vision_voice_command("Bạn thấy gì về tương lai trí tuệ nhân tạo?") is None
    assert parse_vision_voice_command("Trước mặt robot có gì?") is not None
    assert parse_advanced_motion_command("Hôm nay tôi muốn quay về nhà sớm") is None
    assert parse_advanced_motion_command("Robot quay về nhà đi") == {"action": "return_home"}
    assert parse_capability_inquiry("Tuổi trẻ làm được gì cho xã hội?") is False
    assert parse_capability_inquiry("Lumi làm được những chức năng gì?") is True


def test_runtime_supervisor_nan_tuning_and_jsonl_sanitization(tmp_path):
    sup = RuntimeSupervisor(root_dir=str(tmp_path), db_path=str(tmp_path / "sup.db"))
    for bad_val in (float("nan"), float("inf"), -float("inf"), True, None):
        with pytest.raises(ValueError):
            sup.update_tuning({"nav_max_linear_vel": bad_val})

    sup.append_metric_jsonl({"latency_ms": float("nan"), "token": "sk-proj-1234567890abcdefghijklmnop", "ok": True})
    with open(sup.log_path, "r", encoding="utf-8") as f:
        line = f.readline()
    parsed = json.loads(line)
    assert parsed["latency_ms"] is None
    assert "sk-proj-" not in line


def test_dev_and_life_skills_all_12_domains():
    # 1. HTTP status
    r = DevAndLifeSkillsEngine.execute("HTTP 502 nghĩa là gì?")
    assert r["intent"] == "dev_http_status" and r["action"]["code"] == 502

    # 2. Big-O
    r = DevAndLifeSkillsEngine.execute("Độ phức tạp của MergeSort là gì?")
    assert r["intent"] == "dev_big_o" and "O(n log n)" in r["text"]

    # 3. Password generator
    r = DevAndLifeSkillsEngine.execute("Tạo mật khẩu mạnh 24 ký tự")
    assert r["intent"] == "dev_password_gen" and r["action"]["length"] == 24

    # 4. Unix timestamp
    r = DevAndLifeSkillsEngine.execute("Đổi timestamp 1700000000 sang ngày")
    assert r["intent"] == "dev_timestamp_convert" and "2023" in r["text"]
    r_now = DevAndLifeSkillsEngine.execute("Unix timestamp hiện tại là bao nhiêu?")
    assert r_now["intent"] == "dev_timestamp_now" and r_now["action"]["timestamp"] > 1_700_000_000

    # 5. CIDR Subnet
    r = DevAndLifeSkillsEngine.execute("Tính subnet 10.0.0.0/24")
    assert r["intent"] == "dev_cidr_subnet" and r["action"]["usable_hosts"] == 254

    # 6. Word counter
    r = DevAndLifeSkillsEngine.execute("Đếm số từ trong câu: Xin chào Robot Lumi Việt Nam")
    assert r["intent"] == "dev_text_counter" and r["action"]["words"] == 6

    # 7. BMR / TDEE
    r = DevAndLifeSkillsEngine.execute("Tính calo BMR nữ 21 tuổi cao 160cm nặng 50kg")
    assert r["intent"] == "health_bmr_tdee" and 1150 <= r["action"]["bmr"] <= 1350

    # 8. Water intake
    r = DevAndLifeSkillsEngine.execute("Nặng 70kg nên uống bao nhiêu lít nước mỗi ngày?")
    assert r["intent"] == "health_water_intake" and abs(r["action"]["liters_base"] - 2.45) < 0.05

    # 9. Sleep cycles (both bedtime->wake and wake->bedtime)
    r1 = DevAndLifeSkillsEngine.execute("Ngủ lúc 23:00 nên dậy mấy giờ cho tỉnh táo?")
    assert r1["intent"] == "health_sleep_cycle" and "06:45" in r1["action"]["recommendations"]
    r2 = DevAndLifeSkillsEngine.execute("Muốn dậy lúc 6:30 nên đi ngủ lúc mấy giờ?")
    assert r2["intent"] == "health_sleep_cycle" and "22:45" in r2["action"]["recommendations"]

    # 10. Loan EMI
    r = DevAndLifeSkillsEngine.execute("Vay 12 triệu lãi suất 0% trong 12 tháng mỗi tháng trả bao nhiêu?")
    assert r["intent"] == "finance_loan_emi" and abs(r["action"]["monthly_payment"] - 1_000_000.0) < 1.0

    # 11. Bill split
    r = DevAndLifeSkillsEngine.execute("Chia hóa đơn 1.2 triệu cho 4 người")
    assert r["intent"] == "finance_bill_split" and abs(r["action"]["per_person"] - 300_000.0) < 1.0

    # 12. Geometry
    assert abs(DevAndLifeSkillsEngine.execute("Diện tích hình chữ nhật dài 8 rộng 5")["action"]["area"] - 40.0) < 1e-6
    assert abs(DevAndLifeSkillsEngine.execute("Diện tích tam giác đáy 10 cao 6")["action"]["area"] - 30.0) < 1e-6
    assert DevAndLifeSkillsEngine.execute("Thể tích hình cầu bán kính 3")["intent"] == "geometry_sphere"


def test_adversarial_120_input_fuzz_zero_crashes(tmp_path):
    """Fuzz all deterministic engines + ConversationEngine with 120+ adversarial/malformed inputs."""
    tm = SmartTaskListManager(db_path=str(tmp_path / "fuzz.db"))
    conv = ConversationEngine()
    base_corpus = [
        "", " ", "\t\r\n", "\x00\x01\x02", "\u202eRIGHT-TO-LEFT", "a" * 3500,
        "?????", "!!!!!!", "0/0", "1/0", "9999999999999999999999!",
        "x^2 + x^2 - = 0", "giải phương trình 0x^2 + 0x + 0 = 0",
        "NaN km sang m", "Inf độ C sang độ F", "1e309 + 1e309",
        "'; DROP TABLE SmartTasks; --", "<script>alert(1)</script>", "{{7*7}}",
        "http://169.254.169.254/latest/meta-data", "file:///etc/passwd",
        "Đổi 99999999999999999999999999 sang nhị phân", "192.168.999.999/99",
        "timestamp 999999999999999999999", "vay 0 triệu lãi suất -5% trong 0 tháng",
        "chia hóa đơn 0k cho 0 người", "ngủ lúc 99:99 nên dậy mấy giờ",
        "BMR nam 999 tuổi cao 0cm nặng 0kg", "nặng 0kg uống bao nhiêu nước",
        "thêm việc cần làm:", "xóa việc 9999999999999", "đánh dấu xong việc abc",
        "감사합니다", "ありがとう", "谢谢", "ㅋㅋㅋㅎㅎㅎ", "東京図書館",
        "🚀🔥💯🎉", "còn thì sao?", "+ - * /", "trung bình của a, b, c",
        "ước chung lớn nhất của 0 và 0", "diện tích hình tròn bán kính -5",
        "tạo mật khẩu mạnh 0 ký tự", "tạo mật khẩu mạnh 9999 ký tự",
        "đếm số từ trong câu:", "lỗi HTTP 999 là gì",
    ]
    # Expand to 120+ mixed combinations
    corpus = list(base_corpus)
    for i in range(80):
        corpus.append(f"{base_corpus[i % len(base_corpus)][:40]} {base_corpus[(i * 7 + 3) % len(base_corpus)][:40]}")

    for idx, text in enumerate(corpus):
        for res in (
            CognitiveSkillsEngine.execute(text),
            DevAndLifeSkillsEngine.execute(text),
            TemporalDateTimeEngine.resolve(text),
            SmartConverterEngine.resolve(text),
            PolyglotIntelligenceEngine.resolve_cross_lingual_followup(text, None),
            tm.execute_voice_command(text),
        ):
            if res is not None:
                # Must be strictly valid JSON with zero NaN/Inf
                encoded = json.dumps(res, ensure_ascii=False, allow_nan=False)
                assert isinstance(encoded, str)
        # Also test ConversationEngine on a representative slice
        if idx < 25:
            out = conv.process_turn(f"fuzz_{idx}", f"t_{idx}", text[:500], target_lang="vi", support_lang="vi")
            assert isinstance(out, dict) and isinstance(out.get("text", ""), str)

    # Confirm 16/16 Auto-QA suites pass
    qa = run_auto_backend_qa(include_dataset_100=False)
    assert qa["all_ok"] is True
    assert qa["suites_passed"] == qa["suites_total"] >= 16
