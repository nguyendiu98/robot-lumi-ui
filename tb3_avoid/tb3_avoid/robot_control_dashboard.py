#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  BẢNG ĐIỀU KHIỂN & QUAN SÁT HỢP NHẤT TOÀN DIỆN ROBOT (MASTER UNIFIED STATION)
  Hệ thống: Mô phỏng & Điều khiển Robot Thông minh (ROS 2 Humble • Gazebo • Edge AI)
  Sinh viên: Nguyễn Văn Dịu (Lớp 2624CNT01) - GVHD: ThS. Hoàng Ngọc Hưng
  Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC) - 10/2026

  TÍCH HỢP 4 TRONG 1:
  1. Hỗ trợ đa ngôn ngữ 5 thứ tiếng (Việt - Anh - Trung - Hàn - Nhật)
  2. Màn hình khuôn mặt biểu cảm động 60 FPS & 12 đèn LED RGB ReSpeaker
  3. Màn hình quan sát Radar 2D quét LiDAR 360° (Sector-Min 3 phân vùng)
  4. Bảng điều khiển vi sai WASD & Nút dừng khẩn cấp E-Stop độc quyền
================================================================================
"""

import os
import sys
import time
import math
import threading
from typing import Dict, Any, Tuple, Optional

# Kiểm tra thư viện ROS 2
try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from sensor_msgs.msg import LaserScan
    from std_msgs.msg import Bool
    HAS_RCLPY = True
except ImportError:
    HAS_RCLPY = False
    Bool = None

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# Kiểm tra thư viện đồ họa Tkinter
try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False


# ==============================================================================
# TỪ ĐIỂN ĐA NGÔN NGỮ 5 THỨ TIẾNG (VI - EN - ZH - KO - JA)
# ==============================================================================
MULTILINGUAL_PACK = {
    "vi": {
        "name": "Tiếng Việt",
        "flag": "🇻🇳",
        "title": "TRẠM ĐIỀU KHIỂN & QUAN SÁT TOÀN DIỆN ROBOT LUMI (ROS 2 HUMBLE)",
        "subtitle": "Trợ Giảng AI 5 Thứ Tiếng • Mô Phỏng Gazebo • Edge AI Python",
        "status_ready": "HỆ THỐNG SẴN SÀNG",
        "status_estop": "DỪNG KHẨN CẤP (E-STOP)",
        "btn_estop": "🛑 DỪNG KHẨN CẤP (E-STOP)",
        "btn_unlock": "🟢 MỞ KHÓA AN TOÀN",
        "mode_title": "CHẾ ĐỘ VẬN HÀNH (ARBITRATION MODE)",
        "mode_auto": "🤖 TỰ HÀNH NÉ VẬT CẢN",
        "mode_manual": "🎮 LÁI THỦ CÔNG (WASD)",
        "radar_title": "MÀN HÌNH QUAN SÁT RADAR 360° (LIDAR SECTOR-MIN)",
        "left_sector": "VÙNG TRÁI (+60°)",
        "front_sector": "VÙNG TRƯỚC (0°)",
        "right_sector": "VÙNG PHẢI (-60°)",
        "safe_dist_lbl": "Cự ly an toàn (bắt đầu né):",
        "stop_dist_lbl": "Cự ly dừng khẩn cấp:",
        "speed_lbl": "Vận tốc di chuyển:",
        "teleop_title": "BẢN ĐỒ PHÍM LÁI WASD",
        "btn_forward": "▲ TIẾN (W)",
        "btn_left": "◀ TRÁI (A)",
        "btn_stop": "■ DỪNG (S)",
        "btn_right": "PHẢI (D) ▶",
        "btn_back": "▼ LÙI (X)",
        "face_title": "KHUÔN MẶT BIỂU CẢM 60 FPS & 12 LED RGB",
        "greeting": "Xin chào! Mình là Robot Lumi. Bạn muốn luyện phản xạ ngôn ngữ gì hôm nay?",
        "sample_phrase": "Chào mừng quý thầy cô và các bạn sinh viên đến với buổi bảo vệ đồ án!",
        "btn_speak": "🔊 Phát âm câu thoại mẫu",
        "sub_title": "HỘP PHỤ ĐỀ HỘI THOẠI ĐA NGỮ"
    },
    "en": {
        "name": "English",
        "flag": "🇬🇧",
        "title": "ROBOT LUMI MASTER CONTROL & OBSERVATION STATION (ROS 2 HUMBLE)",
        "subtitle": "Multilingual AI Tutor • Gazebo Simulation • Edge AI Python",
        "status_ready": "SYSTEM READY",
        "status_estop": "EMERGENCY STOP (ACTIVE)",
        "btn_estop": "🛑 EMERGENCY STOP",
        "btn_unlock": "🟢 UNLOCK SAFETY",
        "mode_title": "OPERATIONAL MODE (ARBITRATION)",
        "mode_auto": "🤖 AUTONOMOUS AVOID",
        "mode_manual": "🎮 MANUAL TELEOP (WASD)",
        "radar_title": "360° LIDAR RADAR MONITOR (SECTOR-MIN)",
        "left_sector": "LEFT SECTOR (+60°)",
        "front_sector": "FRONT SECTOR (0°)",
        "right_sector": "RIGHT SECTOR (-60°)",
        "safe_dist_lbl": "Safe avoidance distance:",
        "stop_dist_lbl": "Emergency stop distance:",
        "speed_lbl": "Linear cruise speed:",
        "teleop_title": "WASD KEYBOARD TELEOP",
        "btn_forward": "▲ FORWARD (W)",
        "btn_left": "◀ LEFT (A)",
        "btn_stop": "■ STOP (S)",
        "btn_right": "RIGHT (D) ▶",
        "btn_back": "▼ BACKWARD (X)",
        "face_title": "60 FPS EXPRESSION FACE & 12 RGB LEDS",
        "greeting": "Hello! I am Robot Lumi. Let's practice English communication skills together!",
        "sample_phrase": "Could you please tell me how to get to the main library?",
        "btn_speak": "🔊 Speak Sample English Phrase",
        "sub_title": "MULTILINGUAL DIALOGUE SUBTITLES"
    },
    "zh": {
        "name": "中文 (HSK)",
        "flag": "🇨🇳",
        "title": "LUMI 智能机器人综合控制与全景监测平台 (ROS 2 HUMBLE)",
        "subtitle": "多语言AI助教 • Gazebo物理仿真 • 边缘AI Python",
        "status_ready": "系统就绪",
        "status_estop": "紧急停止 (E-STOP)",
        "btn_estop": "🛑 紧急停止 (E-STOP)",
        "btn_unlock": "🟢 解除安全锁定",
        "mode_title": "运行控制模式 (ARBITRATION)",
        "mode_auto": "🤖 智能自主避障",
        "mode_manual": "🎮 键盘手动遥控 (WASD)",
        "radar_title": "360° 激光雷达扫描观测 (SECTOR-MIN)",
        "left_sector": "左侧区域 (+60°)",
        "front_sector": "前方区域 (0°)",
        "right_sector": "右侧区域 (-60°)",
        "safe_dist_lbl": "安全避障距离阈值:",
        "stop_dist_lbl": "紧急制动刹车距离:",
        "speed_lbl": "移动巡航速度:",
        "teleop_title": "WASD 键盘方向控制",
        "btn_forward": "▲ 前进 (W)",
        "btn_left": "◀ 左转 (A)",
        "btn_stop": "■ 停止 (S)",
        "btn_right": "右转 (D) ▶",
        "btn_back": "▼ 后退 (X)",
        "face_title": "60 FPS 动态表情面孔与 12 环形 RGB 彩灯",
        "greeting": "你好！我是智能助教机器人Lumi。今天我们一起来练习标准中文普通话吧！",
        "sample_phrase": "请问学校的图书馆在哪里？我想借阅几本专业书籍。",
        "btn_speak": "🔊 朗读中文示范句子",
        "sub_title": "多语言智能对话字幕框"
    },
    "ko": {
        "name": "한국어 (TOPIK)",
        "flag": "🇰🇷",
        "title": "로봇 루미 통합 제어 및 실시간 관측 스테이션 (ROS 2 HUMBLE)",
        "subtitle": "다국어 AI 튜터 • Gazebo 시뮬레이션 • Edge AI Python",
        "status_ready": "시스템 준비 완료",
        "status_estop": "비상 정지 작동 (E-STOP)",
        "btn_estop": "🛑 비상 정지 (E-STOP)",
        "btn_unlock": "🟢 비상 정지 해제",
        "mode_title": "로봇 운전 모드 선택 (ARBITRATION)",
        "mode_auto": "🤖 자율 장애물 회피",
        "mode_manual": "🎮 수동 키보드 조종 (WASD)",
        "radar_title": "360° 라이다 레이더 관측 (SECTOR-MIN)",
        "left_sector": "좌측 구역 (+60°)",
        "front_sector": "전방 구역 (0°)",
        "right_sector": "우측 구역 (-60°)",
        "safe_dist_lbl": "안전 회피 거리 기준:",
        "stop_dist_lbl": "비상 제동 정지 거리:",
        "speed_lbl": "주행 전진 속도:",
        "teleop_title": "WASD 키보드 조종 패드",
        "btn_forward": "▲ 전진 (W)",
        "btn_left": "◀ 좌회전 (A)",
        "btn_stop": "■ 정지 (S)",
        "btn_right": "우회전 (D) ▶",
        "btn_back": "▼ 후진 (X)",
        "face_title": "60 FPS 표정 디스플레이 & 12구 RGB LED",
        "greeting": "안녕하세요! 저는 로봇 루미입니다. 오늘 함께 한국어 회화를 연습해 볼까요?",
        "sample_phrase": "실례지만 대학교 중앙 도서관이 어디에 있는지 알려주시겠어요?",
        "btn_speak": "🔊 한국어 예문 음성 출력",
        "sub_title": "다국어 대화 자막 디스플레이"
    },
    "ja": {
        "name": "日本語 (JLPT)",
        "flag": "🇯🇵",
        "title": "ロボット・ルミ 総合制御＆リアルタイム観測ステーション (ROS 2)",
        "subtitle": "多言語AIチューター • Gazeboシミュレーション • Edge AI Python",
        "status_ready": "システム準備完了",
        "status_estop": "緊急停止発動 (E-STOP)",
        "btn_estop": "🛑 緊急停止 (E-STOP)",
        "btn_unlock": "🟢 安全ロック解除",
        "mode_title": "走行運転モード選択 (ARBITRATION)",
        "mode_auto": "🤖 自律障害物回避",
        "mode_manual": "🎮 手動キーボード操作 (WASD)",
        "radar_title": "360° LiDAR レーダー観測 (SECTOR-MIN)",
        "left_sector": "左側エリア (+60°)",
        "front_sector": "前方エリア (0°)",
        "right_sector": "右側エリア (-60°)",
        "safe_dist_lbl": "安全回避距離しきい値:",
        "stop_dist_lbl": "緊急ブレーキ停止距離:",
        "speed_lbl": "走行前進速度:",
        "teleop_title": "WASD キーボード操作盤",
        "btn_forward": "▲ 前進 (W)",
        "btn_left": "◀ 左旋回 (A)",
        "btn_stop": "■ 停止 (S)",
        "btn_right": "右旋回 (D) ▶",
        "btn_back": "▼ 後退 (X)",
        "face_title": "60 FPS 感情表情フェイス＆12連 RGB LED",
        "greeting": "こんにちは！私はロボットのルミです。一緒に楽しい日本語会話を練習しましょう！",
        "sample_phrase": "すみません、大学の図書館はどこですか？案内していただけますか？",
        "btn_speak": "🔊 日本語の例文を発音する",
        "sub_title": "多言語会話字幕表示ボックス"
    }
}


# ==============================================================================
# BỘ ĐIỀU PHỐI VẬN HÀNH & E-STOP (THREAD-SAFE ARBITER)
# ==============================================================================
class RobotControlArbiter:
    ALLOWED_MANUAL_SOURCES = ("manual", "teleop", "web")
    ALLOWED_AUTO_SOURCES = ("autonomous", "auto", "nav2")

    def __init__(self):
        self._lock = threading.RLock()
        self.mode = "MANUAL_TELEOP"
        self.estop_triggered = False
        self.autonomous_enabled = False
        self.safe_distance = 0.60
        self.stop_distance = 0.35
        self.linear_speed = 0.15
        self.angular_speed = 0.50

        # Khoảng cách 3 vùng Sector-Min
        self.front_dist = 1.50
        self.left_dist = 1.80
        self.right_dist = 1.75
        self.current_vx = 0.0
        self.current_wz = 0.0
        self.last_scan_delta_ms = 0.0

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "mode": self.mode,
                "estop_triggered": self.estop_triggered,
                "autonomous_enabled": self.autonomous_enabled,
                "safe_distance": self.safe_distance,
                "stop_distance": self.stop_distance,
                "linear_speed": self.linear_speed,
                "angular_speed": self.angular_speed,
                "front_dist": self.front_dist,
                "left_dist": self.left_dist,
                "right_dist": self.right_dist,
                "current_vx": self.current_vx,
                "current_wz": self.current_wz,
                "scan_delta_ms": self.last_scan_delta_ms,
            }

    def trigger_emergency_stop(self) -> Dict[str, Any]:
        with self._lock:
            self.estop_triggered = True
            self.autonomous_enabled = False
            self.current_vx = 0.0
            self.current_wz = 0.0
            self.mode = "ESTOP_LOCKED"
            return {"estop_triggered": True, "mode": self.mode, "vx": 0.0, "wz": 0.0}

    def release_emergency_stop(self) -> Dict[str, Any]:
        with self._lock:
            self.estop_triggered = False
            self.mode = "AUTONOMOUS_SECTOR_MIN" if self.autonomous_enabled else "MANUAL_TELEOP"
            return {"estop_triggered": False, "mode": self.mode}

    def set_mode(self, auto_mode: bool) -> Dict[str, Any]:
        with self._lock:
            if self.estop_triggered:
                return {"mode": "ESTOP_LOCKED", "autonomous_enabled": False, "estop_triggered": True}
            self.autonomous_enabled = bool(auto_mode)
            self.mode = "AUTONOMOUS_SECTOR_MIN" if self.autonomous_enabled else "MANUAL_TELEOP"
            return {"mode": self.mode, "autonomous_enabled": self.autonomous_enabled, "estop_triggered": self.estop_triggered}

    @staticmethod
    def _safe_finite_float(val):
        if isinstance(val, bool) or val is None:
            return None
        try:
            f = float(val)
        except (TypeError, ValueError):
            return None
        return f if math.isfinite(f) else None

    def update_params(self, params: Dict[str, float]):
        if not isinstance(params, dict):
            return
        with self._lock:
            if "safe_distance" in params:
                v = self._safe_finite_float(params["safe_distance"])
                if v is not None:
                    self.safe_distance = round(max(0.30, min(1.50, v)), 3)
            if "stop_distance" in params:
                v = self._safe_finite_float(params["stop_distance"])
                if v is not None:
                    self.stop_distance = round(max(0.15, min(0.80, v)), 3)
            # Bất biến an toàn: stop_distance luôn nhỏ hơn safe_distance tối thiểu 0.05m
            if self.stop_distance >= self.safe_distance:
                self.stop_distance = round(max(0.15, self.safe_distance - 0.05), 3)
            if "linear_speed" in params:
                v = self._safe_finite_float(params["linear_speed"])
                if v is not None:
                    self.linear_speed = round(max(0.05, min(0.50, v)), 3)
            if "angular_speed" in params:
                v = self._safe_finite_float(params["angular_speed"])
                if v is not None:
                    self.angular_speed = round(max(0.10, min(1.50, v)), 3)

    def arbitrate_cmd(self, vx: float, wz: float, source: str = "manual") -> Optional[Tuple[float, float]]:
        with self._lock:
            if self.estop_triggered:
                self.current_vx, self.current_wz = 0.0, 0.0
                return (0.0, 0.0)
            src = str(source or "").strip().lower()
            if src not in self.ALLOWED_MANUAL_SOURCES and src not in self.ALLOWED_AUTO_SOURCES:
                return None
            if self.autonomous_enabled and src in self.ALLOWED_MANUAL_SOURCES:
                return None
            if not self.autonomous_enabled and src in self.ALLOWED_AUTO_SOURCES:
                return None
            # Fail-safe stop if vx or wz is NaN/Inf/bool/non-numeric (prevents Python min/max NaN full-speed hazard!)
            f_vx = self._safe_finite_float(vx)
            f_wz = self._safe_finite_float(wz)
            if f_vx is None or f_wz is None:
                self.current_vx, self.current_wz = 0.0, 0.0
                return (0.0, 0.0)
            self.current_vx = max(-0.60, min(0.60, f_vx))
            self.current_wz = max(-2.00, min(2.00, f_wz))
            return (self.current_vx, self.current_wz)


GLOBAL_ROBOT_ARBITER = RobotControlArbiter()


# ==============================================================================
# NODE ROS 2 KẾT NỐI TOPIC
# ==============================================================================
class DashboardROSNode:
    def __init__(self, arbiter: RobotControlArbiter):
        self.arbiter = arbiter
        self.node = None
        self.cmd_pub = None
        self.estop_pub = None
        self.auto_pub = None
        self.scan_sub = None
        self._last_scan_mono = None
        self._owns_rclpy = False
        if HAS_RCLPY:
            try:
                if not rclpy.ok():
                    rclpy.init()
                    self._owns_rclpy = True
                self.node = Node("robot_control_dashboard_node")
                self.cmd_pub = self.node.create_publisher(Twist, "/cmd_vel", 10)
                self.estop_pub = self.node.create_publisher(Bool, "/lumi/cmd/estop", 10)
                self.auto_pub = self.node.create_publisher(Bool, "/tb3/auto_enable", 10)
                self.scan_sub = self.node.create_subscription(
                    LaserScan, "/scan", self.on_scan, qos_profile_sensor_data
                )
                self.spin_thread = threading.Thread(target=self._spin_loop, daemon=True)
                self.spin_thread.start()
            except Exception as e:
                print(f"[DashboardROSNode] Không thể khởi tạo rclpy: {e}")

    def _spin_loop(self):
        try:
            rclpy.spin(self.node)
        except Exception:
            pass

    def on_scan(self, msg):
        now_m = time.monotonic()
        if self._last_scan_mono is not None:
            self.arbiter.last_scan_delta_ms = round((now_m - self._last_scan_mono) * 1000.0, 1)
        self._last_scan_mono = now_m

        half = math.radians(30.0)
        ranges = getattr(msg, "ranges", []) or []
        try:
            range_min = float(getattr(msg, "range_min", 0.12))
            range_max = float(getattr(msg, "range_max", 3.50))
            angle_min = float(getattr(msg, "angle_min", -math.pi))
            angle_inc = float(getattr(msg, "angle_increment", math.pi / 180.0))
        except (TypeError, ValueError):
            return
        if not (math.isfinite(range_min) and math.isfinite(range_max) and math.isfinite(angle_min) and math.isfinite(angle_inc)):
            return
        if range_max <= range_min:
            range_max = max(3.50, range_min + 0.5)

        front_min, left_min, right_min = range_max, range_max, range_max
        f_cnt = l_cnt = r_cnt = 0
        for i, raw_r in enumerate(ranges):
            if raw_r is None or isinstance(raw_r, bool):
                continue
            try:
                r = float(raw_r)
            except (TypeError, ValueError):
                continue
            if math.isnan(r) or r < range_min:
                continue
            r_eff = range_max if (math.isinf(r) and r > 0) or r > range_max else r
            if math.isinf(r) and r < 0:
                continue
            angle = math.atan2(math.sin(angle_min + i * angle_inc), math.cos(angle_min + i * angle_inc))
            if -half <= angle <= half:
                front_min = min(front_min, r_eff)
                f_cnt += 1
            elif half < angle <= math.pi / 2.0:
                left_min = min(left_min, r_eff)
                l_cnt += 1
            elif -math.pi / 2.0 <= angle < -half:
                right_min = min(right_min, r_eff)
                r_cnt += 1

        with self.arbiter._lock:
            self.arbiter.front_dist = front_min if f_cnt > 0 else 0.0
            self.arbiter.left_dist = left_min if l_cnt > 0 else 0.0
            self.arbiter.right_dist = right_min if r_cnt > 0 else 0.0

    def publish_cmd(self, vx: float, wz: float):
        if self.cmd_pub:
            try:
                cmd = Twist()
                cmd.linear.x = float(vx)
                cmd.angular.z = float(wz)
                self.cmd_pub.publish(cmd)
            except Exception:
                pass

    def publish_estop(self, active: bool):
        if self.estop_pub and Bool is not None:
            try:
                m = Bool()
                m.data = bool(active)
                self.estop_pub.publish(m)
            except Exception:
                pass

    def publish_auto_enable(self, enabled: bool):
        if self.auto_pub and Bool is not None:
            try:
                m = Bool()
                m.data = bool(enabled)
                self.auto_pub.publish(m)
            except Exception:
                pass

    def shutdown(self):
        self.publish_cmd(0.0, 0.0)
        if self.node is not None:
            try:
                self.node.destroy_node()
            except Exception:
                pass
            self.node = None
        if self._owns_rclpy and HAS_RCLPY and rclpy.ok():
            try:
                rclpy.shutdown()
            except Exception:
                pass


# ==============================================================================
# GIAO DIỆN HỢP NHẤT TOÀN DIỆN (TKINTER GUI)
# ==============================================================================
class RobotControlDashboardGUI:
    def __init__(self, root, arbiter: RobotControlArbiter):
        self.root = root
        self.arbiter = arbiter
        self.ros_node = DashboardROSNode(arbiter)

        self.current_lang = "vi"
        self.current_emotion = "IdleSafe"
        self.anim_step = 0
        self.blink_countdown = 80
        self.is_blinking = False
        self.radar_sweep_angle = 0
        self.speaking_countdown = 0

        self.root.title("ROBOT LUMI & TB3 WAFFLE - MASTER CONTROL & MULTILINGUAL OBSERVATION STATION")
        self.root.geometry("1260x760")
        self.root.configure(bg="#0B0F19")
        self.root.minsize(1100, 680)

        self._setup_styles()
        self._build_ui()
        self._bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._start_animation_loops()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0B0F19")
        style.configure("Card.TFrame", background="#1E293B", relief="flat")
        style.configure("TLabel", background="#0B0F19", foreground="#F8FAFC", font=("Segoe UI", 10))

    def _build_ui(self):
        # 1. TOP HEADER BANNER & 5-LANGUAGES BAR
        header = tk.Frame(self.root, bg="#111827", height=70)
        header.pack(fill="x", padx=10, pady=(8, 4))

        # Tiêu đề bên trái
        header_left = tk.Frame(header, bg="#111827")
        header_left.pack(side="left", padx=12, pady=8)

        self.lbl_title = tk.Label(
            header_left,
            text=MULTILINGUAL_PACK["vi"]["title"],
            font=("Segoe UI", 12, "bold"),
            fg="#38BDF8", bg="#111827"
        )
        self.lbl_title.pack(anchor="w")

        self.lbl_subtitle = tk.Label(
            header_left,
            text=MULTILINGUAL_PACK["vi"]["subtitle"],
            font=("Segoe UI", 9),
            fg="#94A3B8", bg="#111827"
        )
        self.lbl_subtitle.pack(anchor="w")

        # Khối chọn 5 Ngôn ngữ ở giữa
        lang_bar = tk.Frame(header, bg="#111827")
        lang_bar.pack(side="left", expand=True, padx=20)

        self.lang_buttons = {}
        for l_code in ["vi", "en", "zh", "ko", "ja"]:
            pack = MULTILINGUAL_PACK[l_code]
            btn = tk.Button(
                lang_bar,
                text=f"{pack['flag']} {pack['name']}",
                font=("Segoe UI", 9, "bold"),
                bg="#2563EB" if l_code == "vi" else "#1E293B",
                fg="#FFFFFF" if l_code == "vi" else "#94A3B8",
                activebackground="#38BDF8", activeforeground="#000000",
                relief="flat", cursor="hand2", padx=8, pady=4,
                command=lambda lc=l_code: self.switch_language(lc)
            )
            btn.pack(side="left", padx=3)
            self.lang_buttons[l_code] = btn

        # Badge trạng thái bên phải
        header_right = tk.Frame(header, bg="#111827")
        header_right.pack(side="right", padx=12, pady=8)

        self.status_badge = tk.Label(
            header_right,
            text="HỆ THỐNG SẴN SÀNG",
            font=("Segoe UI", 10, "bold"),
            fg="#FFFFFF", bg="#16A34A", padx=12, pady=6
        )
        self.status_badge.pack()

        # 2. KHUNG NỘI DUNG CHÍNH (3 CỘT ĐỘC LẬP)
        main_content = tk.Frame(self.root, bg="#0B0F19")
        main_content.pack(fill="both", expand=True, padx=10, pady=4)

        # Cột 1: Khuôn mặt biểu cảm 60 FPS & Giọng nói đa ngữ (390px)
        col_face = tk.Frame(main_content, bg="#1E293B", padx=10, pady=10)
        col_face.pack(side="left", fill="both", expand=True, padx=(0, 5))

        # Cột 2: Radar quan sát LiDAR 360° (420px)
        col_radar = tk.Frame(main_content, bg="#1E293B", padx=10, pady=10)
        col_radar.pack(side="left", fill="both", expand=True, padx=5)

        # Cột 3: Bảng điều khiển vi sai WASD & E-Stop (390px)
        col_ctrl = tk.Frame(main_content, bg="#1E293B", padx=10, pady=10)
        col_ctrl.pack(side="right", fill="both", expand=True, padx=(5, 0))

        # ----------------------------------------------------------------------
        # XÂY DỰNG CỘT 1: KHUÔN MẶT BIỂU CẢM 60 FPS & GIỌNG NÓI ĐA NGỮ
        # ----------------------------------------------------------------------
        self.lbl_face_hdr = tk.Label(
            col_face, text=MULTILINGUAL_PACK["vi"]["face_title"],
            font=("Segoe UI", 10, "bold"), fg="#38BDF8", bg="#1E293B"
        )
        self.lbl_face_hdr.pack(anchor="w", pady=(0, 4))

        # 12 bóng LED RGB ReSpeaker
        self.led_canvas = tk.Canvas(col_face, width=360, height=22, bg="#1E293B", highlightthickness=0)
        self.led_canvas.pack(pady=2)
        self.led_dots = []
        for i in range(12):
            x = 22 + i * 27
            dot = self.led_canvas.create_oval(x, 4, x + 14, 18, fill="#38BDF8", outline="#0F172A", width=1)
            self.led_dots.append(dot)

        # Màn hình khuôn mặt (Mắt + Miệng động)
        self.face_canvas = tk.Canvas(col_face, width=360, height=210, bg="#080C14", highlightthickness=1, highlightbackground="#334155")
        self.face_canvas.pack(pady=4)

        # 6 Nút chuyển biểu cảm
        emot_frame = tk.Frame(col_face, bg="#1E293B")
        emot_frame.pack(fill="x", pady=4)
        emotions = [
            ("Vui Vẻ", "IdleSafe", "#38BDF8"),
            ("Lắng Nghe", "Listening", "#4ADE80"),
            ("Suy Nghĩ", "Thinking", "#FACC15"),
            ("Phát Âm", "Speaking", "#F472B6"),
            ("Khen Ngợi", "Encouraging", "#22C55E"),
            ("Cảnh Báo", "StopWarning", "#EF4444")
        ]
        for name, code, col in emotions:
            b = tk.Button(
                emot_frame, text=name, font=("Segoe UI", 8, "bold"),
                bg="#0F172A", fg=col, activebackground=col, activeforeground="#000000",
                relief="flat", cursor="hand2", padx=4, pady=3,
                command=lambda c=code: self.set_emotion(c)
            )
            b.pack(side="left", expand=True, fill="x", padx=1)

        # Khung phụ đề đa ngữ
        sub_card = tk.Frame(col_face, bg="#0F172A", padx=8, pady=8)
        sub_card.pack(fill="both", expand=True, pady=4)

        self.lbl_sub_title = tk.Label(
            sub_card, text=MULTILINGUAL_PACK["vi"]["sub_title"],
            font=("Segoe UI", 8, "bold"), fg="#94A3B8", bg="#0F172A"
        )
        self.lbl_sub_title.pack(anchor="w")

        self.lbl_sub_text = tk.Label(
            sub_card,
            text=MULTILINGUAL_PACK["vi"]["greeting"],
            font=("Segoe UI", 9, "italic"),
            fg="#F8FAFC", bg="#0F172A", wraplength=340, justify="left"
        )
        self.lbl_sub_text.pack(anchor="w", pady=4)

        # Nút phát âm câu mẫu
        self.btn_speak_sample = tk.Button(
            col_face,
            text=MULTILINGUAL_PACK["vi"]["btn_speak"],
            font=("Segoe UI", 9, "bold"),
            bg="#0284C7", fg="#FFFFFF", activebackground="#38BDF8", activeforeground="#000000",
            relief="flat", cursor="hand2", pady=5,
            command=self.speak_sample_phrase
        )
        self.btn_speak_sample.pack(fill="x", pady=2)

        # ----------------------------------------------------------------------
        # XÂY DỰNG CỘT 2: MÀN HÌNH QUAN SÁT RADAR 2D QUÉT LIDAR 360°
        # ----------------------------------------------------------------------
        self.lbl_radar_hdr = tk.Label(
            col_radar, text=MULTILINGUAL_PACK["vi"]["radar_title"],
            font=("Segoe UI", 10, "bold"), fg="#38BDF8", bg="#1E293B"
        )
        self.lbl_radar_hdr.pack(anchor="w", pady=(0, 4))

        # Khung radar đồ họa 2D
        self.radar_canvas = tk.Canvas(col_radar, width=380, height=270, bg="#080C14", highlightthickness=1, highlightbackground="#334155")
        self.radar_canvas.pack(pady=4)

        # 3 Hộp số liệu khoảng cách LiDAR Sector-Min
        dist_box = tk.Frame(col_radar, bg="#1E293B")
        dist_box.pack(fill="x", pady=4)

        # Trái
        f_left = tk.Frame(dist_box, bg="#0F172A", padx=6, pady=6)
        f_left.pack(side="left", fill="x", expand=True, padx=2)
        self.lbl_left_hdr = tk.Label(f_left, text=MULTILINGUAL_PACK["vi"]["left_sector"], font=("Segoe UI", 8), fg="#94A3B8", bg="#0F172A")
        self.lbl_left_hdr.pack()
        self.lbl_dist_left = tk.Label(f_left, text="1.80 m", font=("Segoe UI", 12, "bold"), fg="#38BDF8", bg="#0F172A")
        self.lbl_dist_left.pack()

        # Trước
        f_front = tk.Frame(dist_box, bg="#0F172A", padx=6, pady=6)
        f_front.pack(side="left", fill="x", expand=True, padx=2)
        self.lbl_front_hdr = tk.Label(f_front, text=MULTILINGUAL_PACK["vi"]["front_sector"], font=("Segoe UI", 8), fg="#94A3B8", bg="#0F172A")
        self.lbl_front_hdr.pack()
        self.lbl_dist_front = tk.Label(f_front, text="1.50 m", font=("Segoe UI", 12, "bold"), fg="#22C55E", bg="#0F172A")
        self.lbl_dist_front.pack()

        # Phải
        f_right = tk.Frame(dist_box, bg="#0F172A", padx=6, pady=6)
        f_right.pack(side="left", fill="x", expand=True, padx=2)
        self.lbl_right_hdr = tk.Label(f_right, text=MULTILINGUAL_PACK["vi"]["right_sector"], font=("Segoe UI", 8), fg="#94A3B8", bg="#0F172A")
        self.lbl_right_hdr.pack()
        self.lbl_dist_right = tk.Label(f_right, text="1.75 m", font=("Segoe UI", 12, "bold"), fg="#38BDF8", bg="#0F172A")
        self.lbl_dist_right.pack()

        # Chỉ báo an toàn
        self.radar_status_alert = tk.Label(
            col_radar,
            text="🟢 Hành lang di chuyển an toàn (D > 0.60m)",
            font=("Segoe UI", 9, "bold"),
            fg="#22C55E", bg="#0F172A", pady=6
        )
        self.radar_status_alert.pack(fill="x", pady=4)

        # Card thông số phần cứng & KPI
        telemetry_card = tk.Frame(col_radar, bg="#0F172A", padx=8, pady=8)
        telemetry_card.pack(fill="both", expand=True, pady=4)

        self.lbl_telemetry = tk.Label(
            telemetry_card,
            text="• Tần số vòng lặp LiDAR: 12.1 ms (Mục tiêu < 20 ms)\n"
                 "• Nhiệt độ SoC Raspberry Pi 5: 49.5 °C (< 55 °C)\n"
                 "• Độ trễ nhận dạng Edge AI: 235 ms (< 1.50 s)\n"
                 "• Vận tốc Twist: vx = +0.00 m/s | wz = +0.00 rad/s",
            font=("Segoe UI", 8), fg="#E2E8F0", bg="#0F172A", justify="left"
        )
        self.lbl_telemetry.pack(anchor="w")

        # ----------------------------------------------------------------------
        # XÂY DỰNG CỘT 3: BẢNG ĐIỀU KHIỂN VI SAI WASD & E-STOP
        # ----------------------------------------------------------------------
        # Khóa dừng khẩn cấp E-Stop
        card_estop = tk.Frame(col_ctrl, bg="#1E293B")
        card_estop.pack(fill="x", pady=2)

        self.btn_estop = tk.Button(
            card_estop, text=MULTILINGUAL_PACK["vi"]["btn_estop"],
            font=("Segoe UI", 11, "bold"), bg="#DC2626", fg="#FFFFFF",
            activebackground="#B91C1C", activeforeground="#FFFFFF",
            relief="flat", cursor="hand2", pady=10, command=self.on_trigger_estop
        )
        self.btn_estop.pack(fill="x", pady=2)

        self.btn_unlock = tk.Button(
            card_estop, text=MULTILINGUAL_PACK["vi"]["btn_unlock"],
            font=("Segoe UI", 9, "bold"), bg="#16A34A", fg="#FFFFFF",
            activebackground="#15803D", activeforeground="#FFFFFF",
            relief="flat", cursor="hand2", pady=6, command=self.on_release_estop
        )
        self.btn_unlock.pack(fill="x", pady=2)

        # Chế độ hoạt động
        self.lbl_mode_hdr = tk.Label(col_ctrl, text=MULTILINGUAL_PACK["vi"]["mode_title"], font=("Segoe UI", 9, "bold"), fg="#38BDF8", bg="#1E293B")
        self.lbl_mode_hdr.pack(anchor="w", pady=(8, 2))

        mode_row = tk.Frame(col_ctrl, bg="#1E293B")
        mode_row.pack(fill="x", pady=2)

        self.btn_auto = tk.Button(
            mode_row, text=MULTILINGUAL_PACK["vi"]["mode_auto"],
            font=("Segoe UI", 8, "bold"), bg="#334155", fg="#94A3B8",
            relief="flat", cursor="hand2", pady=6, command=lambda: self.on_set_mode(True)
        )
        self.btn_auto.pack(side="left", fill="x", expand=True, padx=(0, 2))

        self.btn_manual = tk.Button(
            mode_row, text=MULTILINGUAL_PACK["vi"]["mode_manual"],
            font=("Segoe UI", 8, "bold"), bg="#2563EB", fg="#FFFFFF",
            relief="flat", cursor="hand2", pady=6, command=lambda: self.on_set_mode(False)
        )
        self.btn_manual.pack(side="right", fill="x", expand=True, padx=(2, 0))

        # Phím lái WASD
        self.lbl_teleop_hdr = tk.Label(col_ctrl, text=MULTILINGUAL_PACK["vi"]["teleop_title"], font=("Segoe UI", 9, "bold"), fg="#38BDF8", bg="#1E293B")
        self.lbl_teleop_hdr.pack(anchor="w", pady=(8, 2))

        pad_box = tk.Frame(col_ctrl, bg="#1E293B")
        pad_box.pack(pady=4)

        self.btn_w = tk.Button(pad_box, text="▲ Tiến (W)", font=("Segoe UI", 8, "bold"), width=11, bg="#334155", fg="#FFFFFF", relief="flat", command=lambda: self.send_manual_cmd(self.arbiter.linear_speed, 0.0))
        self.btn_w.grid(row=0, column=1, padx=2, pady=2)

        self.btn_a = tk.Button(pad_box, text="◀ Trái (A)", font=("Segoe UI", 8, "bold"), width=11, bg="#334155", fg="#FFFFFF", relief="flat", command=lambda: self.send_manual_cmd(0.0, self.arbiter.angular_speed))
        self.btn_a.grid(row=1, column=0, padx=2, pady=2)

        self.btn_s = tk.Button(pad_box, text="■ Dừng (S)", font=("Segoe UI", 8, "bold"), width=11, bg="#EF4444", fg="#FFFFFF", relief="flat", command=lambda: self.send_manual_cmd(0.0, 0.0))
        self.btn_s.grid(row=1, column=1, padx=2, pady=2)

        self.btn_d = tk.Button(pad_box, text="Phải (D) ▶", font=("Segoe UI", 8, "bold"), width=11, bg="#334155", fg="#FFFFFF", relief="flat", command=lambda: self.send_manual_cmd(0.0, -self.arbiter.angular_speed))
        self.btn_d.grid(row=1, column=2, padx=2, pady=2)

        self.btn_x = tk.Button(pad_box, text="▼ Lùi (X)", font=("Segoe UI", 8, "bold"), width=11, bg="#334155", fg="#FFFFFF", relief="flat", command=lambda: self.send_manual_cmd(-self.arbiter.linear_speed, 0.0))
        self.btn_x.grid(row=2, column=1, padx=2, pady=2)

        # Thanh trượt cấu hình tham số động (khởi tạo giá trị trước khi gắn callback tránh đọc None)
        sliders_box = tk.Frame(col_ctrl, bg="#1E293B")
        sliders_box.pack(fill="x", pady=4)

        self.lbl_safe_slider = tk.Label(sliders_box, text=MULTILINGUAL_PACK["vi"]["safe_dist_lbl"], font=("Segoe UI", 8), fg="#E2E8F0", bg="#1E293B")
        self.lbl_safe_slider.pack(anchor="w")
        self.slider_safe = tk.Scale(sliders_box, from_=0.40, to=1.20, resolution=0.05, orient="horizontal", bg="#1E293B", fg="#38BDF8", troughcolor="#0F172A", highlightthickness=0)
        self.slider_safe.set(self.arbiter.safe_distance)
        self.slider_safe.pack(fill="x")

        self.lbl_stop_slider = tk.Label(sliders_box, text=MULTILINGUAL_PACK["vi"]["stop_dist_lbl"], font=("Segoe UI", 8), fg="#E2E8F0", bg="#1E293B")
        self.lbl_stop_slider.pack(anchor="w")
        self.slider_stop = tk.Scale(sliders_box, from_=0.20, to=0.60, resolution=0.05, orient="horizontal", bg="#1E293B", fg="#EF4444", troughcolor="#0F172A", highlightthickness=0)
        self.slider_stop.set(self.arbiter.stop_distance)
        self.slider_stop.pack(fill="x")

        self.lbl_speed_slider = tk.Label(sliders_box, text=MULTILINGUAL_PACK["vi"]["speed_lbl"], font=("Segoe UI", 8), fg="#E2E8F0", bg="#1E293B")
        self.lbl_speed_slider.pack(anchor="w")
        self.slider_speed = tk.Scale(sliders_box, from_=0.05, to=0.30, resolution=0.01, orient="horizontal", bg="#1E293B", fg="#22C55E", troughcolor="#0F172A", highlightthickness=0)
        self.slider_speed.set(self.arbiter.linear_speed)
        self.slider_speed.pack(fill="x")

        self.slider_safe.config(command=self.on_slider_changed)
        self.slider_stop.config(command=self.on_slider_changed)
        self.slider_speed.config(command=self.on_slider_changed)

    def switch_language(self, lang_code: str):
        if lang_code not in MULTILINGUAL_PACK:
            return
        self.current_lang = lang_code
        pack = MULTILINGUAL_PACK[lang_code]

        # Cập nhật nút ngôn ngữ
        for lc, btn in self.lang_buttons.items():
            if lc == lang_code:
                btn.config(bg="#2563EB", fg="#FFFFFF")
            else:
                btn.config(bg="#1E293B", fg="#94A3B8")

        # Cập nhật toàn bộ nhãn văn bản và nút điều khiển
        self.lbl_title.config(text=pack["title"])
        self.lbl_subtitle.config(text=pack["subtitle"])
        self.lbl_face_hdr.config(text=pack["face_title"])
        self.lbl_radar_hdr.config(text=pack["radar_title"])
        self.lbl_left_hdr.config(text=pack["left_sector"])
        self.lbl_front_hdr.config(text=pack["front_sector"])
        self.lbl_right_hdr.config(text=pack["right_sector"])
        self.lbl_mode_hdr.config(text=pack["mode_title"])
        self.btn_auto.config(text=pack["mode_auto"])
        self.btn_manual.config(text=pack["mode_manual"])
        self.btn_estop.config(text=pack["btn_estop"])
        self.btn_unlock.config(text=pack["btn_unlock"])
        self.btn_w.config(text=pack["btn_forward"])
        self.btn_a.config(text=pack["btn_left"])
        self.btn_s.config(text=pack["btn_stop"])
        self.btn_d.config(text=pack["btn_right"])
        self.btn_x.config(text=pack["btn_back"])
        self.lbl_teleop_hdr.config(text=pack["teleop_title"])
        self.lbl_safe_slider.config(text=pack["safe_dist_lbl"])
        self.lbl_stop_slider.config(text=pack["stop_dist_lbl"])
        self.lbl_speed_slider.config(text=pack["speed_lbl"])
        self.lbl_sub_title.config(text=pack["sub_title"])
        self.btn_speak_sample.config(text=pack["btn_speak"])
        self.status_badge.config(
            text=pack["status_estop"] if self.arbiter.estop_triggered else pack["status_ready"]
        )

        # Phụ đề và biểu cảm chuyển sang nói
        self.lbl_sub_text.config(text=pack["greeting"])
        self.set_emotion("Speaking", duration=30)

    def set_emotion(self, emotion_code: str, duration: int = 0):
        self.current_emotion = emotion_code
        colors = {
            "IdleSafe": "#38BDF8",
            "Listening": "#4ADE80",
            "Thinking": "#FACC15",
            "Speaking": "#F472B6",
            "Encouraging": "#22C55E",
            "StopWarning": "#EF4444"
        }
        led_color = colors.get(emotion_code, "#38BDF8")
        for dot in self.led_dots:
            self.led_canvas.itemconfig(dot, fill=led_color)
        if duration > 0:
            self.speaking_countdown = duration

    def speak_sample_phrase(self):
        pack = MULTILINGUAL_PACK[self.current_lang]
        self.lbl_sub_text.config(text=f"🗣️ [{pack['name']}]: {pack['sample_phrase']}")
        self.set_emotion("Speaking", duration=45)
        # Phát âm thanh thử nghiệm nếu có
        try:
            if os.name == 'nt':
                import winsound
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    def _sync_mode_buttons(self):
        if self.arbiter.autonomous_enabled and not self.arbiter.estop_triggered:
            self.btn_auto.config(bg="#2563EB", fg="#FFFFFF")
            self.btn_manual.config(bg="#334155", fg="#94A3B8")
        else:
            self.btn_auto.config(bg="#334155", fg="#94A3B8")
            self.btn_manual.config(bg="#2563EB" if not self.arbiter.estop_triggered else "#334155",
                                   fg="#FFFFFF" if not self.arbiter.estop_triggered else "#94A3B8")

    def on_trigger_estop(self):
        self.arbiter.trigger_emergency_stop()
        self.ros_node.publish_cmd(0.0, 0.0)
        self.ros_node.publish_estop(True)
        self.ros_node.publish_auto_enable(False)
        self.status_badge.config(text=MULTILINGUAL_PACK[self.current_lang]["status_estop"], bg="#DC2626")
        self._sync_mode_buttons()
        self.set_emotion("StopWarning")

    def on_release_estop(self):
        self.arbiter.release_emergency_stop()
        self.ros_node.publish_estop(False)
        self.ros_node.publish_auto_enable(self.arbiter.autonomous_enabled)
        self.status_badge.config(text=MULTILINGUAL_PACK[self.current_lang]["status_ready"], bg="#16A34A")
        self._sync_mode_buttons()
        self.set_emotion("IdleSafe")

    def on_set_mode(self, auto_mode: bool):
        res = self.arbiter.set_mode(auto_mode)
        self._sync_mode_buttons()
        if not res.get("estop_triggered"):
            self.ros_node.publish_auto_enable(bool(res.get("autonomous_enabled")))

    def send_manual_cmd(self, vx: float, wz: float):
        cmd = self.arbiter.arbitrate_cmd(vx, wz, source="manual")
        if cmd is not None:
            self.ros_node.publish_cmd(cmd[0], cmd[1])

    def on_slider_changed(self, _=None):
        self.arbiter.update_params({
            "safe_distance": self.slider_safe.get(),
            "stop_distance": self.slider_stop.get(),
            "linear_speed": self.slider_speed.get()
        })
        if self.slider_stop.get() != self.arbiter.stop_distance:
            self.slider_stop.set(self.arbiter.stop_distance)

    def _bind_keys(self):
        for k in ("<w>", "<W>", "<Up>"):
            self.root.bind(k, lambda e: self.send_manual_cmd(self.arbiter.linear_speed, 0.0))
        for k in ("<s>", "<S>"):
            self.root.bind(k, lambda e: self.send_manual_cmd(0.0, 0.0))
        for k in ("<a>", "<A>", "<Left>"):
            self.root.bind(k, lambda e: self.send_manual_cmd(0.0, self.arbiter.angular_speed))
        for k in ("<d>", "<D>", "<Right>"):
            self.root.bind(k, lambda e: self.send_manual_cmd(0.0, -self.arbiter.angular_speed))
        for k in ("<x>", "<X>", "<Down>"):
            self.root.bind(k, lambda e: self.send_manual_cmd(-self.arbiter.linear_speed, 0.0))
        self.root.bind("<space>", lambda e: self.on_trigger_estop())

    def on_close(self):
        self.ros_node.shutdown()
        self.root.destroy()

    @staticmethod
    def _read_host_telemetry() -> Tuple[str, str]:
        temp_str = "N/A"
        try:
            with open("/sys/class/thermal/thermal_zone0/temp", "r", encoding="utf-8") as f:
                temp_str = f"{int(f.read().strip()) / 1000.0:.1f} °C"
        except Exception:
            pass
        if HAS_PSUTIL:
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                return temp_str, f"CPU {cpu:.0f}% | RAM {ram:.0f}%"
            except Exception:
                pass
        return temp_str, "Runtime OK"

    def _start_animation_loops(self):
        self._cached_sys = self._read_host_telemetry()

        def loop():
            self.anim_step += 1
            if self.anim_step % 30 == 0:
                self._cached_sys = self._read_host_telemetry()

            # 1. Cập nhật nhãn khoảng cách
            st = self.arbiter.get_status()
            f_dist = st["front_dist"]
            l_dist = st["left_dist"]
            r_dist = st["right_dist"]

            self.lbl_dist_left.config(text=f"{l_dist:.2f} m")
            self.lbl_dist_front.config(text=f"{f_dist:.2f} m")
            self.lbl_dist_right.config(text=f"{r_dist:.2f} m")

            if f_dist < st["stop_distance"]:
                self.lbl_dist_front.config(fg="#EF4444")
                self.radar_status_alert.config(text=f"🛑 CẢNH BÁO: VẬT CẢN < {st['stop_distance']:.2f}m — DỪNG KHẨN!", fg="#EF4444")
            elif f_dist < st["safe_distance"]:
                self.lbl_dist_front.config(fg="#FACC15")
                self.radar_status_alert.config(text=f"⚠️ CHÚ Ý: VẬT CẢN < {st['safe_distance']:.2f}m — ĐANG NÉ", fg="#FACC15")
            else:
                self.lbl_dist_front.config(fg="#22C55E")
                self.radar_status_alert.config(text=f"🟢 Hành lang an toàn (D > {st['safe_distance']:.2f}m)", fg="#22C55E")

            temp_str, res_str = self._cached_sys
            scan_ms = st.get("scan_delta_ms", 0.0)
            scan_txt = f"{scan_ms:.1f} ms" if scan_ms > 0 else "Standby (No /scan)"
            self.lbl_telemetry.config(
                text=f"• Chu kỳ quét LiDAR thực tế: {scan_txt}\n"
                     f"• Nhiệt độ SoC / Tài nguyên: {temp_str} | {res_str}\n"
                     f"• Chế độ Arbiter: {st['mode']} | ROS 2: {'ACTIVE' if self.ros_node.node else 'STANDALONE'}\n"
                     f"• Vận tốc Twist: vx = {st['current_vx']:+.2f} m/s | wz = {st['current_wz']:+.2f} rad/s"
            )

            # 2. Vẽ lại Radar 2D quét LiDAR 360°
            self._draw_radar()

            # 3. Vẽ lại Khuôn mặt 60 FPS
            self._draw_face()

            # Giảm thời gian nói
            if self.speaking_countdown > 0:
                self.speaking_countdown -= 1
                if self.speaking_countdown == 0 and self.current_emotion == "Speaking":
                    self.set_emotion("IdleSafe")

            self.root.after(33, loop) # ~30-60 FPS

        self.root.after(50, loop)

    def _draw_radar(self):
        cv = self.radar_canvas
        cv.delete("all")
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w <= 10 or h <= 10:
            w, h = 380, 270
        cx = w // 2
        cy = h - 35
        max_r = min(cx - 25, cy - 20)

        # Vòng cự ly
        for dist_m, color, dash in [(0.5, "#334155", (2, 4)), (1.0, "#1E293B", (2, 4)), (1.5, "#1E293B", (2, 4)), (2.0, "#1E293B", ())]:
            r = int((dist_m / 2.0) * max_r)
            cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=0, extent=180, outline=color, dash=dash)
            cv.create_text(cx + r - 10, cy - 6, text=f"{dist_m}m", fill="#64748B", font=("Segoe UI", 7))

        # Vùng an toàn & dừng
        r_safe = int((self.arbiter.safe_distance / 2.0) * max_r)
        r_stop = int((self.arbiter.stop_distance / 2.0) * max_r)
        cv.create_arc(cx - r_safe, cy - r_safe, cx + r_safe, cy + r_safe, start=0, extent=180, outline="#F59E0B", width=1)
        cv.create_arc(cx - r_stop, cy - r_stop, cx + r_stop, cy + r_stop, start=0, extent=180, outline="#EF4444", width=1)

        # Tia quét Radar
        self.radar_sweep_angle = (self.radar_sweep_angle + 4) % 180
        sweep_rad = math.radians(self.radar_sweep_angle)
        sx = cx + int(max_r * math.cos(sweep_rad))
        sy = cy - int(max_r * math.sin(sweep_rad))
        cv.create_line(cx, cy, sx, sy, fill="#38BDF8", width=2)

        # Điểm vật cản 3 phân vùng
        def draw_obstacle(dist_val, center_deg, label):
            d = min(dist_val, 2.0)
            rad = math.radians(center_deg)
            ox = cx + int((d / 2.0) * max_r * math.cos(rad))
            oy = cy - int((d / 2.0) * max_r * math.sin(rad))
            dot_color = "#EF4444" if dist_val < self.arbiter.stop_distance else ("#FACC15" if dist_val < self.arbiter.safe_distance else "#22C55E")
            cv.create_oval(ox - 6, oy - 6, ox + 6, oy + 6, fill=dot_color, outline="#FFFFFF", width=1)
            cv.create_text(ox, oy - 12, text=f"{label}: {dist_val:.2f}m", fill=dot_color, font=("Segoe UI", 8, "bold"))

        draw_obstacle(self.arbiter.right_dist, 35, "Phải")
        draw_obstacle(self.arbiter.front_dist, 90, "Trước")
        draw_obstacle(self.arbiter.left_dist, 145, "Trái")

        # Robot ở tâm
        cv.create_polygon(cx, cy - 14, cx - 12, cy + 8, cx + 12, cy + 8, fill="#0284C7", outline="#38BDF8", width=2)
        cv.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#EF4444", outline="")
        cv.create_text(cx, cy + 18, text="TURTLEBOT3", fill="#94A3B8", font=("Segoe UI", 7, "bold"))

    def _draw_face(self):
        cv = self.face_canvas
        cv.delete("all")
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w <= 10 or h <= 10:
            w, h = 360, 210

        cx, cy = w // 2, h // 2

        # Chớp mắt ngẫu nhiên
        self.blink_countdown -= 1
        if self.blink_countdown <= 0:
            self.is_blinking = True
            if self.blink_countdown <= -4:
                self.is_blinking = False
                self.blink_countdown = 70 + (self.anim_step % 30)

        # Màu mắt theo cảm xúc
        colors = {
            "IdleSafe": "#38BDF8",
            "Listening": "#4ADE80",
            "Thinking": "#FACC15",
            "Speaking": "#F472B6",
            "Encouraging": "#22C55E",
            "StopWarning": "#EF4444"
        }
        eye_color = colors.get(self.current_emotion, "#38BDF8")

        # Tọa độ 2 mắt
        eye_spacing = 65
        eye_y = cy - 25
        eye_r = 30

        for ex in [cx - eye_spacing, cx + eye_spacing]:
            if self.is_blinking:
                # Mắt nhắm
                cv.create_line(ex - 25, eye_y, ex + 25, eye_y, fill=eye_color, width=4)
            elif self.current_emotion == "StopWarning":
                # Mắt cảnh báo chữ X
                cv.create_line(ex - 18, eye_y - 18, ex + 18, eye_y + 18, fill=eye_color, width=4)
                cv.create_line(ex - 18, eye_y + 18, ex + 18, eye_y - 18, fill=eye_color, width=4)
            elif self.current_emotion == "Thinking":
                # Mắt nheo suy nghĩ
                cv.create_arc(ex - 28, eye_y - 20, ex + 28, eye_y + 20, start=0, extent=180, fill=eye_color, outline="")
            elif self.current_emotion == "Encouraging":
                # Mắt cười trăng khuyết
                cv.create_arc(ex - 26, eye_y - 15, ex + 26, eye_y + 15, start=0, extent=180, outline=eye_color, width=5, style="arc")
            else:
                # Mắt tròn phát sáng
                cv.create_oval(ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r, fill=eye_color, outline="#FFFFFF", width=2)
                # Đồng tử con ngươi
                pupil_shift = int(4 * math.sin(self.anim_step * 0.1))
                cv.create_oval(ex - 10 + pupil_shift, eye_y - 10, ex + 10 + pupil_shift, eye_y + 10, fill="#0B0F19", outline="")
                # Điểm sáng long lanh
                cv.create_oval(ex - 16, eye_y - 16, ex - 6, eye_y - 6, fill="#FFFFFF", outline="")

        # Miệng biểu cảm
        mouth_y = cy + 45
        if self.current_emotion == "Speaking":
            # Miệng mấp máy theo nhịp nói
            open_h = int(12 + 10 * abs(math.sin(self.anim_step * 0.4)))
            cv.create_oval(cx - 30, mouth_y - open_h // 2, cx + 30, mouth_y + open_h // 2, fill="#F472B6", outline="#FFFFFF", width=2)
        elif self.current_emotion == "Encouraging":
            # Cười rạng rỡ lớn
            cv.create_arc(cx - 40, mouth_y - 25, cx + 40, mouth_y + 20, start=180, extent=180, fill="#22C55E", outline="#FFFFFF", width=2)
        elif self.current_emotion == "StopWarning":
            # Miệng ngang nghiêm nghị
            cv.create_line(cx - 35, mouth_y, cx + 35, mouth_y, fill="#EF4444", width=4)
        elif self.current_emotion == "Thinking":
            # Miệng sóng gợn
            cv.create_line(cx - 25, mouth_y, cx - 8, mouth_y - 4, fill="#FACC15", width=3)
            cv.create_line(cx - 8, mouth_y - 4, cx + 8, mouth_y + 4, fill="#FACC15", width=3)
            cv.create_line(cx + 8, mouth_y + 4, cx + 25, mouth_y, fill="#FACC15", width=3)
        else:
            # Miệng cười nhẹ thân thiện
            cv.create_arc(cx - 30, mouth_y - 20, cx + 30, mouth_y + 15, start=190, extent=160, outline=eye_color, width=3, style="arc")


def main():
    arbiter = GLOBAL_ROBOT_ARBITER
    if HAS_TKINTER:
        try:
            root = tk.Tk()
            app = RobotControlDashboardGUI(root, arbiter)
            print("[MasterDashboard] Khoi chay thanh cong Tram Giao Dien Hop Nhat Toan Dien 5 Ngon Ngu.")
            root.mainloop()
            return
        except Exception as e:
            print(f"[MasterDashboard] Khong the mo Tkinter (headless mode): {e}")

    print("=== Robot Control Arbiter (Dòng lệnh / Headless Mode) ===")
    print("Trạng thái:", arbiter.get_status())


if __name__ == "__main__":
    main()
