#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BỘ ĐIỀU KHIỂN ROBOT LUMI 3D TRÊN GAZEBO FORTRESS + NHẬN DIỆN VẬT THỂ & BIỂU CẢM 3D
====================================================================================
- Nhận lệnh giọng nói/Web OS qua rosbridge (:9090):
    /robot/nav_goal, /lumi/cmd/move, /lumi/cmd/estop, /lumi/hud_text,
    /lumi/cmd/expression (18 biểu cảm), /lumi/cmd/mode (8 chế độ thông minh)
- Kết hợp cảm biến thật Gazebo (/odom, /scan 180-tia, /camera/image_raw RGB):
    + Nhận diện vật cản 5 vùng LiDAR & danh sách đồ vật phía trước có khoảng cách thật
    + Xuất luồng ảnh Camera góc nhìn thứ nhất có lớp HUD nhận diện (data/sim3d_front_cam.jpg)
- Điều khiển 12 khớp biểu cảm khuôn mặt, đầu và cánh tay 3D theo thời gian thực (20 Hz)
- Xuất telemetry đầy đủ cho Web OS (data/sim3d_state.json) & Foxglove Studio (:8765)
"""

import json
import math
import os
import socket
import sys
import tempfile
import time
import unicodedata

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Odometry, Path
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import Bool, Float64, String
from visualization_msgs.msg import Marker, MarkerArray

try:
    import cv2
    import numpy as np
    HAS_CV = True
except Exception:
    HAS_CV = False


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
SIM3D_STATE_PATH = os.environ.get("LUMI_SIM3D_STATE_FILE") or os.path.join(ROOT_DIR, "data", "sim3d_state.json")
SIM3D_CAM_PATH = os.environ.get("LUMI_SIM3D_CAM_FILE") or os.path.join(ROOT_DIR, "data", "sim3d_front_cam.jpg")
SIM3D_CMD_INBOX_PATH = os.environ.get("LUMI_SIM3D_CMD_INBOX") or os.path.join(ROOT_DIR, "data", "sim3d_cmd_inbox.jsonl")

try:
    from lumi_os.server.scene_worlds_3d import (
        SCENE_3D_WORLDS,
        get_world_objects_list,
        get_world_stations_list,
        normalize_world_id,
    )
    HAS_SCENE_3D_REGISTRY = True
except Exception:
    SCENE_3D_WORLDS = {}
    HAS_SCENE_3D_REGISTRY = False

_RAW_WORLD_ENV = os.environ.get("LUMI_GAZEBO_WORLD", "").strip().lower()
ACTIVE_WORLD = normalize_world_id(_RAW_WORLD_ENV) if HAS_SCENE_3D_REGISTRY else (_RAW_WORLD_ENV or "vietnam")


def _detect_bridge_host() -> str:
    """Phát hiện địa chỉ IPv4 eth0 của WSL2/Linux để Windows Web OS nối thẳng tới rosbridge (:9090) & Foxglove (:8765)."""
    env_h = (os.environ.get("LUMI_BRIDGE_ADVERTISE_HOST") or "").strip()
    if env_h:
        return env_h
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "127.0.0.1"

HPC_CAMPUS_STATIONS = [
    {"id": "academic", "aliases": ["academic_office", "phong dao tao", "dao tao", "a2 102"], "name": "Phòng Đào tạo A2-102", "x": -3.3, "y": 3.1},
    {"id": "library", "aliases": ["thu vien", "library", "sach"], "name": "Thư viện trung tâm", "x": 3.2, "y": 3.0},
    {"id": "hall", "aliases": ["hall_a", "hoi truong", "hoi truong a"], "name": "Hội trường A", "x": 3.0, "y": -3.0},
    {"id": "canteen", "aliases": ["nha an", "canteen", "cantin"], "name": "Canteen HPC", "x": -3.0, "y": -3.0},
    {"id": "dormitory", "aliases": ["dorm", "ky tuc xa", "ktx"], "name": "Ký túc xá HPC", "x": 0.0, "y": 3.8},
]

VIETNAM_HERITAGE_STATIONS = [
    {"id": "khue_van_cac", "aliases": ["khue van cac", "van mieu", "quoc tu giam", "academic", "phong dao tao"], "name": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "x": -3.4, "y": 0.8},
    {"id": "chua_mot_cot", "aliases": ["chua mot cot", "dien huu", "ho sen", "dormitory", "ky tuc xa"], "name": "Chùa Một Cột & Hồ Sen", "x": -2.4, "y": 3.2},
    {"id": "ngo_mon_hue", "aliases": ["ngo mon", "kinh thanh hue", "co do hue", "lau ngu phung"], "name": "Cổng Ngọ Môn - Kinh thành Huế", "x": 0.6, "y": 4.8},
    {"id": "ho_guom", "aliases": ["ho guom", "ho hoan kiem", "cau the huc", "thap rua", "library", "thu vien"], "name": "Hồ Gươm, Cầu Thê Húc & Tháp Rùa", "x": 2.6, "y": 2.4},
    {"id": "hoi_an", "aliases": ["hoi an", "pho co", "den long", "canteen", "nha an"], "name": "Phố Cổ Hội An & Giàn Đèn Lồng", "x": -3.2, "y": -2.6},
    {"id": "bia_tien_si", "aliases": ["bia tien si", "vuon bia", "rua da", "hall", "hoi truong"], "name": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "x": 3.0, "y": -2.8},
]

GAZEBO_CAMPUS_STATIONS = HPC_CAMPUS_STATIONS if ACTIVE_WORLD == "hpc" else VIETNAM_HERITAGE_STATIONS

# Bản đồ ngữ nghĩa các đồ vật & danh thắng vật lý thật trong thế giới 3D
HPC_PHYSICAL_OBJECTS = [
    {"id": "visitor_student_1", "name_vi": "Sinh viên / Khách tham quan", "name_en": "Campus Visitor", "category": "PERSON", "x": 2.40, "y": 0.90, "radius": 0.25},
    {"id": "safety_cone_1", "name_vi": "Cọc tiêu cảnh báo an toàn (màu cam)", "name_en": "Orange Safety Cone", "category": "OBSTACLE", "x": 2.35, "y": -0.88, "radius": 0.20},
    {"id": "safety_cone_2", "name_vi": "Cọc tiêu cảnh báo lối đi (màu cam)", "name_en": "Orange Safety Cone", "category": "OBSTACLE", "x": -2.55, "y": 0.95, "radius": 0.20},
    {"id": "book_cart_obstacle", "name_vi": "Xe đẩy sách thư viện", "name_en": "Library Book Cart", "category": "OBJECT", "x": 3.40, "y": 1.55, "radius": 0.42},
    {"id": "lobby_bench_west", "name_vi": "Ghế chờ sảnh HPC", "name_en": "Lobby Waiting Bench", "category": "FURNITURE", "x": -2.50, "y": -1.75, "radius": 0.65},
    {"id": "lobby_planter_east", "name_vi": "Chậu cây cảnh phía Đông", "name_en": "Lobby Planter", "category": "PLANT", "x": 3.60, "y": -1.50, "radius": 0.38},
    {"id": "lobby_planter_west", "name_vi": "Chậu cây cảnh phía Tây", "name_en": "Lobby Planter", "category": "PLANT", "x": -3.60, "y": 1.50, "radius": 0.38},
    {"id": "lobby_pillar_ne", "name_vi": "Cột kiến trúc Đông Bắc", "name_en": "Lobby Pillar", "category": "STRUCTURE", "x": 3.20, "y": 2.60, "radius": 0.30},
    {"id": "lobby_pillar_nw", "name_vi": "Cột kiến trúc Tây Bắc", "name_en": "Lobby Pillar", "category": "STRUCTURE", "x": -3.20, "y": 2.60, "radius": 0.30},
    {"id": "lobby_pillar_se", "name_vi": "Cột kiến trúc Đông Nam", "name_en": "Lobby Pillar", "category": "STRUCTURE", "x": 3.20, "y": -2.60, "radius": 0.30},
    {"id": "lobby_pillar_sw", "name_vi": "Cột kiến trúc Tây Nam", "name_en": "Lobby Pillar", "category": "STRUCTURE", "x": -3.20, "y": -2.60, "radius": 0.30},
    {"id": "station_academic_office", "name_vi": "Quầy Phòng Đào tạo A2-102", "name_en": "Academic Office Desk", "category": "STATION", "x": -4.40, "y": 4.40, "radius": 1.00},
    {"id": "station_library", "name_vi": "Kệ sách Thư viện trung tâm", "name_en": "Central Library", "category": "STATION", "x": 4.40, "y": 4.40, "radius": 1.05},
    {"id": "station_hall_a", "name_vi": "Sân khấu Hội trường A", "name_en": "Grand Hall A", "category": "STATION", "x": 4.40, "y": -4.40, "radius": 1.10},
    {"id": "station_canteen", "name_vi": "Quầy phục vụ Canteen HPC", "name_en": "Campus Canteen", "category": "STATION", "x": -4.40, "y": -4.40, "radius": 1.00},
    {"id": "station_dorm", "name_vi": "Cổng chào Ký túc xá HPC", "name_en": "Dormitory Arch", "category": "STATION", "x": 0.00, "y": 5.10, "radius": 1.00},
]

VIETNAM_PHYSICAL_OBJECTS = [
    {"id": "visitor_ao_dai_1", "name_vi": "Du khách mặc Áo Dài & Nón Lá Việt Nam", "name_en": "Ao Dai Visitor", "category": "PERSON", "x": 2.40, "y": 1.35, "radius": 0.28},
    {"id": "heritage_lantern_1", "name_vi": "Đèn đá cổ sân đình (đang phát sáng)", "name_en": "Stone Lantern", "category": "OBJECT", "x": 2.45, "y": -1.35, "radius": 0.22},
    {"id": "heritage_lantern_2", "name_vi": "Đèn đá cổ phía Tây", "name_en": "Stone Lantern", "category": "OBJECT", "x": -2.65, "y": 1.45, "radius": 0.22},
    {"id": "lotus_bonsai_east", "name_vi": "Chậu Hoa Sen hồng Việt Nam", "name_en": "Pink Lotus Planter", "category": "PLANT", "x": 3.60, "y": -1.80, "radius": 0.42},
    {"id": "heritage_bench_south", "name_vi": "Ghế đá sân di sản", "name_en": "Heritage Stone Bench", "category": "FURNITURE", "x": 2.80, "y": -3.00, "radius": 0.65},
    {"id": "bamboo_grove_nw", "name_vi": "Khóm Tre Xanh làng quê Việt Nam", "name_en": "Bamboo Grove", "category": "PLANT", "x": -2.60, "y": 3.20, "radius": 0.45},
    {"id": "bamboo_grove_sw", "name_vi": "Khóm Tre Xanh Tây Nam", "name_en": "Bamboo Grove", "category": "PLANT", "x": -2.60, "y": -2.60, "radius": 0.45},
    {"id": "landmark_khue_van_cac", "name_vi": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "name_en": "Khue Van Cac", "category": "LANDMARK", "x": -5.60, "y": 0.80, "radius": 1.65},
    {"id": "landmark_chua_mot_cot", "name_vi": "Chùa Một Cột & Hồ Sen", "name_en": "One Pillar Pagoda", "category": "LANDMARK", "x": -4.20, "y": 5.40, "radius": 1.85},
    {"id": "landmark_ngo_mon_hue", "name_vi": "Cổng Ngọ Môn - Kinh thành Huế", "name_en": "Ngo Mon Hue", "category": "LANDMARK", "x": 0.60, "y": 6.80, "radius": 1.80},
    {"id": "landmark_ho_guom_the_huc", "name_vi": "Hồ Gươm, Cầu Thê Húc đỏ son & Tháp Rùa", "name_en": "Hoan Kiem & The Huc", "category": "LANDMARK", "x": 5.20, "y": 4.40, "radius": 2.10},
    {"id": "landmark_hoi_an", "name_vi": "Phố Cổ Hội An & Giàn Đèn Lồng", "name_en": "Hoi An Lanterns", "category": "LANDMARK", "x": -5.20, "y": -4.60, "radius": 1.65},
    {"id": "landmark_bia_tien_si", "name_vi": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "name_en": "Doctorate Steles", "category": "LANDMARK", "x": 5.00, "y": -4.60, "radius": 1.45},
]

def _resolve_world_assets(world_key: str):
    if HAS_SCENE_3D_REGISTRY:
        wk = normalize_world_id(world_key)
        return wk, get_world_stations_list(wk), get_world_objects_list(wk)
    wk = "hpc" if str(world_key or "").strip().lower() == "hpc" else "vietnam"
    if wk == "hpc":
        return wk, list(HPC_CAMPUS_STATIONS), list(HPC_PHYSICAL_OBJECTS)
    return wk, list(VIETNAM_HERITAGE_STATIONS), list(VIETNAM_PHYSICAL_OBJECTS)


ACTIVE_WORLD, GAZEBO_CAMPUS_STATIONS, LOBBY_PHYSICAL_OBJECTS = _resolve_world_assets(ACTIVE_WORLD)

JOINT_NAMES = (
    "head_yaw", "head_pitch", "arm_left", "arm_right",
    "brow_left", "brow_right", "eyelid_left", "eyelid_right",
    "mouth_center", "mouth_corners", "cheek_blush", "alert_bar",
)

# 18 cấu hình góc khớp gốc (rad / m) cho 18 biểu cảm khuôn mặt 3D trên Gazebo
EXPRESSION_POSES = {
    "NEUTRAL":   {"head_yaw": 0.00, "head_pitch": 0.00, "arm_left": 0.00,  "arm_right": 0.00,  "brow_left": 0.00,  "brow_right": 0.00,  "eyelid_left": 0.000,  "eyelid_right": 0.000,  "mouth_center": 0.000,  "mouth_corners": 0.000,  "cheek_blush": -0.008, "alert_bar": -0.008},
    "HAPPY":     {"head_yaw": 0.00, "head_pitch": -0.06, "arm_left": -0.35, "arm_right": -0.35, "brow_left": -0.18, "brow_right": 0.18,  "eyelid_left": -0.012, "eyelid_right": -0.012, "mouth_center": -0.006, "mouth_corners": 0.018,  "cheek_blush": 0.012,  "alert_bar": -0.008},
    "EXCITED":   {"head_yaw": 0.00, "head_pitch": -0.12, "arm_left": -1.85, "arm_right": -1.85, "brow_left": -0.28, "brow_right": 0.28,  "eyelid_left": 0.004,  "eyelid_right": 0.004,  "mouth_center": -0.014, "mouth_corners": 0.022,  "cheek_blush": 0.012,  "alert_bar": -0.008},
    "GREETING":  {"head_yaw": 0.05, "head_pitch": -0.08, "arm_left": -0.15, "arm_right": -2.05, "brow_left": -0.16, "brow_right": 0.16,  "eyelid_left": -0.008, "eyelid_right": -0.008, "mouth_center": -0.005, "mouth_corners": 0.018,  "cheek_blush": 0.012,  "alert_bar": -0.008},
    "LISTENING": {"head_yaw": 0.14, "head_pitch": -0.04, "arm_left": -0.10, "arm_right": -0.10, "brow_left": -0.12, "brow_right": 0.12,  "eyelid_left": 0.002,  "eyelid_right": 0.002,  "mouth_center": 0.000,  "mouth_corners": 0.006,  "cheek_blush": -0.008, "alert_bar": -0.008},
    "THINKING":  {"head_yaw": -0.22, "head_pitch": -0.16, "arm_left": -0.15, "arm_right": -0.85, "brow_left": 0.18,  "brow_right": 0.34,  "eyelid_left": -0.016, "eyelid_right": 0.002,  "mouth_center": 0.004,  "mouth_corners": -0.004, "cheek_blush": -0.008, "alert_bar": -0.008},
    "SPEAKING":  {"head_yaw": 0.00, "head_pitch": -0.03, "arm_left": -0.30, "arm_right": -0.35, "brow_left": -0.08, "brow_right": 0.08,  "eyelid_left": 0.000,  "eyelid_right": 0.000,  "mouth_center": -0.008, "mouth_corners": 0.010,  "cheek_blush": 0.004,  "alert_bar": -0.008},
    "SURPRISED": {"head_yaw": 0.00, "head_pitch": -0.20, "arm_left": -0.95, "arm_right": -0.95, "brow_left": -0.32, "brow_right": 0.32,  "eyelid_left": 0.005,  "eyelid_right": 0.005,  "mouth_center": -0.019, "mouth_corners": -0.002, "cheek_blush": -0.008, "alert_bar": 0.006},
    "CURIOUS":   {"head_yaw": 0.28, "head_pitch": -0.10, "arm_left": -0.20, "arm_right": -0.20, "brow_left": -0.26, "brow_right": 0.08,  "eyelid_left": 0.004,  "eyelid_right": 0.004,  "mouth_center": -0.004, "mouth_corners": 0.008,  "cheek_blush": -0.008, "alert_bar": -0.008},
    "WINK":      {"head_yaw": 0.12, "head_pitch": -0.05, "arm_left": -0.10, "arm_right": -0.55, "brow_left": -0.15, "brow_right": 0.15,  "eyelid_left": -0.054, "eyelid_right": 0.004,  "mouth_center": -0.005, "mouth_corners": 0.020,  "cheek_blush": 0.012,  "alert_bar": -0.008},
    "LOVE":      {"head_yaw": 0.10, "head_pitch": -0.06, "arm_left": -0.65, "arm_right": -0.65, "brow_left": -0.18, "brow_right": 0.18,  "eyelid_left": -0.022, "eyelid_right": -0.022, "mouth_center": -0.006, "mouth_corners": 0.022,  "cheek_blush": 0.013,  "alert_bar": -0.008},
    "SHY":       {"head_yaw": -0.26, "head_pitch": 0.16,  "arm_left": -0.25, "arm_right": -0.25, "brow_left": -0.24, "brow_right": 0.24,  "eyelid_left": -0.020, "eyelid_right": -0.020, "mouth_center": 0.000,  "mouth_corners": 0.010,  "cheek_blush": 0.013,  "alert_bar": -0.008},
    "SAD":       {"head_yaw": 0.00, "head_pitch": 0.25,  "arm_left": 0.10,  "arm_right": 0.10,  "brow_left": -0.42, "brow_right": 0.42,  "eyelid_left": -0.026, "eyelid_right": -0.026, "mouth_center": 0.010,  "mouth_corners": -0.016, "cheek_blush": -0.008, "alert_bar": -0.008},
    "ANGRY":     {"head_yaw": 0.00, "head_pitch": 0.10,  "arm_left": -0.40, "arm_right": -0.40, "brow_left": 0.48,  "brow_right": -0.48, "eyelid_left": -0.014, "eyelid_right": -0.014, "mouth_center": 0.008,  "mouth_corners": -0.015, "cheek_blush": -0.008, "alert_bar": 0.012},
    "SLEEPY":    {"head_yaw": 0.00, "head_pitch": 0.22,  "arm_left": 0.05,  "arm_right": 0.05,  "brow_left": -0.10, "brow_right": 0.10,  "eyelid_left": -0.040, "eyelid_right": -0.040, "mouth_center": 0.002,  "mouth_corners": -0.004, "cheek_blush": -0.008, "alert_bar": -0.008},
    "ALERT":     {"head_yaw": 0.00, "head_pitch": -0.04, "arm_left": -0.75, "arm_right": -0.75, "brow_left": 0.36,  "brow_right": -0.36, "eyelid_left": 0.005,  "eyelid_right": 0.005,  "mouth_center": 0.006,  "mouth_corners": -0.014, "cheek_blush": -0.008, "alert_bar": 0.013},
    "PROUD":     {"head_yaw": 0.00, "head_pitch": -0.18, "arm_left": -2.25, "arm_right": -2.25, "brow_left": -0.20, "brow_right": 0.20,  "eyelid_left": -0.010, "eyelid_right": -0.010, "mouth_center": -0.006, "mouth_corners": 0.022,  "cheek_blush": 0.012,  "alert_bar": -0.008},
    "DANCING":   {"head_yaw": 0.00, "head_pitch": -0.06, "arm_left": -1.40, "arm_right": -0.40, "brow_left": -0.20, "brow_right": 0.20,  "eyelid_left": -0.008, "eyelid_right": -0.008, "mouth_center": -0.008, "mouth_corners": 0.022,  "cheek_blush": 0.012,  "alert_bar": -0.008},
}

SHOWCASE_SEQUENCE = ["GREETING", "HAPPY", "WINK", "SURPRISED", "THINKING", "LOVE", "SHY", "PROUD", "DANCING", "CURIOUS"]


def _norm(text: str) -> str:
    s = unicodedata.normalize("NFD", str(text or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return " ".join(s.replace("đ", "d").replace("_", " ").replace("-", " ").split())


def _yaw_from_quat(q) -> float:
    siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
    cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    return math.atan2(siny_cosp, cosy_cosp)


def _norm_angle(a: float) -> float:
    return math.atan2(math.sin(a), math.cos(a))


class GazeboLumiController(Node):
    def __init__(self):
        super().__init__("gazebo_lumi_controller")

        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.vx = 0.0
        self.wz = 0.0
        self.odom_received = False

        # 5-sector LiDAR distances + 36-bin 360 deg polar contour
        self.front_min = 4.0
        self.front_left_min = 4.0
        self.front_right_min = 4.0
        self.left_min = 4.0
        self.right_min = 4.0
        self.lidar_bins_36 = []
        self.last_scan_ts = 0.0
        self.latest_scan_ranges = []
        self.latest_scan_meta = (-2.35619, 0.026, 0.18, 8.0)

        # Runtime World Selection & Bridge Host Advertise (WSL2 -> Windows direct link)
        self.active_world = ACTIVE_WORLD
        self.active_stations = list(GAZEBO_CAMPUS_STATIONS)
        self.active_objects = list(LOBBY_PHYSICAL_OBJECTS)
        self.bridge_host = _detect_bridge_host()
        self.rosbridge_port = int(os.environ.get("ROS2_BRIDGE_PORT", "9090"))
        self.foxglove_port = int(os.environ.get("FOXGLOVE_BRIDGE_PORT", "8765"))
        self._cmd_inbox_offset = 0
        try:
            if os.path.isfile(SIM3D_CMD_INBOX_PATH):
                self._cmd_inbox_offset = os.path.getsize(SIM3D_CMD_INBOX_PATH)
        except Exception:
            self._cmd_inbox_offset = 0

        # Perception & Vision
        self.detected_objects = []
        self.front_summary = "Lối đi phía trước đang thông thoáng."
        self.obstacle_alert = "SAFE"
        self.camera_received = False
        self.camera_brightness = 0.0
        self._last_cam_rgb = None
        self._last_cam_write_ts = 0.0

        # Smart Mode & Expression State
        self.smart_mode = "CONCIERGE_GREET"
        self.expression = "GREETING"
        self.expression_until = time.monotonic() + 4.5
        self.next_blink_ts = time.monotonic() + 3.2
        self.blink_end_ts = 0.0
        self.tour_index = 0
        self.tour_pause_until = 0.0
        self.pattern_queue = []

        # Navigation & Safety
        self.estop_active = False
        self.auto_patrol = False
        self.active_goal = None
        self.manual_move = None
        self.nav_state_str = "GAZEBO 3D READY (SMART CONCIERGE)"
        self.hud_dialogue = "LUMI 3D: SAN SANG GIAO TIEP & QUAN SAT"
        self.history_poses = []

        # Publishers
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.path_pub = self.create_publisher(Path, "/trajectory_history", 10)
        self.hud_pub = self.create_publisher(MarkerArray, "/robot_hud", 10)
        self.joint_pubs = {
            jn: self.create_publisher(Float64, f"/lumi/joint/{jn}", 10)
            for jn in JOINT_NAMES
        }

        # Subscribers
        self.create_subscription(Odometry, "/odom", self._on_odom, 10)
        self.create_subscription(LaserScan, "/scan", self._on_scan, qos_profile_sensor_data)
        self.create_subscription(Image, "/camera/image_raw", self._on_camera, qos_profile_sensor_data)
        self.create_subscription(String, "/robot/nav_goal", self._on_nav_goal, 10)
        self.create_subscription(String, "/lumi/cmd/move", self._on_move_cmd, 10)
        self.create_subscription(Bool, "/lumi/cmd/estop", self._on_estop, 10)
        self.create_subscription(String, "/lumi/hud_text", self._on_hud_text, 10)
        self.create_subscription(String, "/lumi/cmd/expression", self._on_expression_cmd, 10)
        self.create_subscription(String, "/lumi/cmd/mode", self._on_mode_cmd, 10)
        self.create_subscription(String, "/lumi/cmd/world", self._on_world_cmd, 10)

        # Control & Perception Loops
        self.create_timer(0.05, self._control_step)       # 20 Hz motion + smart mode + 12-joint 3D face
        self.create_timer(0.10, self._poll_cmd_inbox)     # 10 Hz shared-file fallback command channel (Windows <-> WSL2)
        self.create_timer(0.30, self._update_perception)  # ~3.3 Hz obstacle + object sensor fusion
        self.create_timer(0.25, self._write_telemetry)    # 4 Hz atomic telemetry JSON
        self.create_timer(0.25, self._publish_viz)        # 4 Hz Foxglove/Gazebo markers

        self.get_logger().info(f"[OK] GazeboLumiController FULL READY! (bridge_host={self.bridge_host}:{self.rosbridge_port})")

    # ------------------------------------------------------------------
    # SENSOR CALLBACKS
    # ------------------------------------------------------------------
    def _on_odom(self, msg: Odometry):
        self.odom_received = True
        self.x = float(msg.pose.pose.position.x)
        self.y = float(msg.pose.pose.position.y)
        self.theta = _yaw_from_quat(msg.pose.pose.orientation)
        self.vx = float(msg.twist.twist.linear.x)
        self.wz = float(msg.twist.twist.angular.z)

        ps = PoseStamped()
        ps.header = msg.header
        ps.pose = msg.pose.pose
        if not self.history_poses or math.hypot(
            ps.pose.position.x - self.history_poses[-1].pose.position.x,
            ps.pose.position.y - self.history_poses[-1].pose.position.y,
        ) > 0.08:
            self.history_poses.append(ps)
            if len(self.history_poses) > 400:
                self.history_poses.pop(0)

    def _on_scan(self, msg: LaserScan):
        self.last_scan_ts = time.monotonic()
        r_min = float(msg.range_min or 0.18)
        r_max = float(msg.range_max or 8.0)
        self.latest_scan_meta = (float(msg.angle_min), float(msg.angle_increment), r_min, r_max)
        self.latest_scan_ranges = list(msg.ranges)

        fc, fl, fr, l_vals, r_vals = [], [], [], [], []
        bins36 = [r_max] * 36
        for i, raw in enumerate(msg.ranges):
            if math.isnan(raw):
                continue
            d = r_max if (math.isinf(raw) and raw > 0) else max(r_min, min(r_max, float(raw)))
            ang = _norm_angle(msg.angle_min + i * msg.angle_increment)
            deg = math.degrees(ang)
            b_idx = int(((deg + 365.0) % 360.0) // 10.0) % 36
            if d < bins36[b_idx]:
                bins36[b_idx] = d
            if -20.0 <= deg <= 20.0:
                fc.append(d)
            elif 20.0 < deg <= 48.0:
                fl.append(d)
            elif -48.0 <= deg < -20.0:
                fr.append(d)
            if 32.0 < deg <= 105.0:
                l_vals.append(d)
            elif -105.0 <= deg < -32.0:
                r_vals.append(d)
        self.lidar_bins_36 = [round(v, 2) for v in bins36]
        self.front_min = min(fc) if fc else r_max
        self.front_left_min = min(fl) if fl else r_max
        self.front_right_min = min(fr) if fr else r_max
        self.left_min = min(l_vals) if l_vals else r_max
        self.right_min = min(r_vals) if r_vals else r_max

        near_front = min(self.front_min, self.front_left_min, self.front_right_min)
        if near_front < 0.72:
            self.obstacle_alert = "DANGER"
        elif near_front < 1.50:
            self.obstacle_alert = "CAUTION"
        else:
            self.obstacle_alert = "SAFE"

    def _on_camera(self, msg: Image):
        self.camera_received = True
        if not HAS_CV:
            return
        try:
            h, w = int(msg.height), int(msg.width)
            if h <= 0 or w <= 0 or len(msg.data) < h * w * 3:
                return
            arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((h, w, 3))
            self._last_cam_rgb = arr
            self.camera_brightness = round(float(arr.mean()), 1)
            now = time.monotonic()
            if (now - self._last_cam_write_ts) >= 0.40:
                self._last_cam_write_ts = now
                self._save_annotated_camera_jpg(arr)
        except Exception:
            pass

    def _save_annotated_camera_jpg(self, rgb_arr):
        """Vẽ lớp HUD nhận diện vật cản & đối tượng lên khung hình Camera thật và lưu JPEG nguyên tử."""
        try:
            bgr = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
            bgr = cv2.resize(bgr, (480, 270), interpolation=cv2.INTER_LINEAR)
            h, w = bgr.shape[:2]

            # Top dark navy telemetry banner (BGR: 42, 24, 14)
            cv2.rectangle(bgr, (0, 0), (w, 28), (42, 24, 14), -1)
            hdr = f"LUMI EYE | MODE: {self.smart_mode} | FACE: {self.expression}"
            cv2.putText(bgr, hdr[:58], (8, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (240, 248, 255), 1, cv2.LINE_AA)

            # Exact pinhole perspective projection for detected objects inside front camera FOV (1.15 rad)
            tan_half_fov = math.tan(1.15 * 0.5)
            used_label_ys = []
            for obj in self.detected_objects[:4]:
                ang = float(obj.get("angle_deg", 0.0))
                dist = float(obj.get("distance_m", 4.0))
                if abs(ang) <= 32.5 and dist <= 5.5:
                    norm_x = math.tan(math.radians(ang)) / tan_half_fov
                    cx = int(w * 0.5 - norm_x * (w * 0.5))
                    cy = int(h * (0.48 + min(0.24, 0.42 / max(0.8, dist))))
                    bw = int(max(36, min(110, 105 / max(0.8, dist))))
                    bh = int(max(40, min(120, 120 / max(0.8, dist))))
                    x1, y1 = max(4, cx - bw // 2), max(32, cy - bh // 2)
                    x2, y2 = min(w - 4, cx + bw // 2), min(h - 30, cy + bh // 2)
                    color = (40, 65, 245) if obj["danger"] == "DANGER" else (0, 190, 255) if obj["danger"] == "CAUTION" else (70, 225, 120)
                    cv2.rectangle(bgr, (x1, y1), (x2, y2), color, 2)
                    lbl = f"{obj['name_en']} {dist:.1f}m"
                    lw = len(lbl) * 7 + 8
                    lx1 = max(4, min(w - lw - 4, x1))
                    ly1 = max(30, y1 - 18)
                    while any(abs(ly1 - uy) < 18 for uy in used_label_ys) and ly1 > 30:
                        ly1 = max(30, ly1 - 18)
                    used_label_ys.append(ly1)
                    cv2.rectangle(bgr, (lx1, ly1), (min(w - 4, lx1 + lw), ly1 + 17), (42, 24, 14), -1)
                    cv2.putText(bgr, lbl, (lx1 + 4, ly1 + 13), cv2.FONT_HERSHEY_SIMPLEX, 0.37, color, 1, cv2.LINE_AA)

            # Bottom LiDAR safety strip (BGR deep navy)
            cv2.rectangle(bgr, (0, h - 26), (w, h), (42, 24, 14), -1)
            bar_col = (50, 75, 250) if self.obstacle_alert == "DANGER" else (0, 195, 255) if self.obstacle_alert == "CAUTION" else (80, 230, 130)
            ftr = f"LIDAR F:{self.front_min:.2f}m  L:{self.left_min:.2f}m  R:{self.right_min:.2f}m  [{self.obstacle_alert}]"
            cv2.putText(bgr, ftr, (8, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.44, bar_col, 1, cv2.LINE_AA)

            os.makedirs(os.path.dirname(SIM3D_CAM_PATH), exist_ok=True)
            ok, enc = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if ok:
                fd, tmp = tempfile.mkstemp(prefix=".cam_", suffix=".jpg", dir=os.path.dirname(SIM3D_CAM_PATH))
                with os.fdopen(fd, "wb") as f:
                    f.write(enc.tobytes())
                os.replace(tmp, SIM3D_CAM_PATH)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # SENSOR-FUSION PERCEPTION ENGINE (LIDAR + POSE + CAMERA)
    # ------------------------------------------------------------------
    def _lidar_dist_at_angle(self, rel_rad: float) -> float:
        if not self.latest_scan_ranges:
            return 8.0
        amin, ainc, rmin, rmax = self.latest_scan_meta
        if ainc <= 1e-6:
            return rmax
        idx = int(round((rel_rad - amin) / ainc))
        if idx < 0 or idx >= len(self.latest_scan_ranges):
            return rmax
        best = rmax
        for j in range(max(0, idx - 2), min(len(self.latest_scan_ranges), idx + 3)):
            raw = self.latest_scan_ranges[j]
            if not math.isnan(raw) and not (math.isinf(raw) and raw > 0):
                best = min(best, max(rmin, min(rmax, float(raw))))
        return best

    def _update_perception(self):
        found = []
        for obj in self.active_objects:
            dx = obj["x"] - self.x
            dy = obj["y"] - self.y
            center_dist = math.hypot(dx, dy)
            edge_dist = max(0.15, center_dist - obj["radius"])
            if edge_dist > 5.2:
                continue
            world_ang = math.atan2(dy, dx)
            rel_rad = _norm_angle(world_ang - self.theta)
            rel_deg = math.degrees(rel_rad)
            # Only report objects within forward 160-degree field of awareness (+/-80 deg)
            if abs(rel_deg) > 82.0:
                continue
            lidar_hit = self._lidar_dist_at_angle(rel_rad)
            # Fuse edge distance with actual LiDAR measurement when beam matches object
            measured = min(edge_dist, lidar_hit) if abs(lidar_hit - edge_dist) < 1.2 else edge_dist
            if abs(rel_deg) <= 16.0:
                dir_vi = "thẳng phía trước"
            elif rel_deg > 16.0:
                dir_vi = "phía trước bên trái"
            else:
                dir_vi = "phía trước bên phải"
            danger = "DANGER" if measured < 0.78 else ("CAUTION" if measured < 1.65 else "SAFE")
            found.append({
                "id": obj["id"],
                "name_vi": obj["name_vi"],
                "name_en": obj["name_en"],
                "category": obj["category"],
                "distance_m": round(measured, 2),
                "angle_deg": round(rel_deg, 1),
                "direction_vi": dir_vi,
                "danger": danger,
                "visual_confirmed": bool(self.camera_received and abs(rel_deg) <= 34.0),
            })

        # Add raw LiDAR unknown close obstacle if front beam sees something closer than known objects
        if self.last_scan_ts > 0.0 and self.front_min < 1.35:
            min_known_front = min([o["distance_m"] for o in found if abs(o["angle_deg"]) <= 28.0] or [9.9])
            if self.front_min + 0.30 < min_known_front:
                found.append({
                    "id": "lidar_wall_or_obstacle",
                    "name_vi": "Tường / Vật cản phía trước (LiDAR)",
                    "name_en": "Obstacle / Wall",
                    "category": "OBSTACLE",
                    "distance_m": round(self.front_min, 2),
                    "angle_deg": 0.0,
                    "direction_vi": "thẳng phía trước",
                    "danger": "DANGER" if self.front_min < 0.75 else "CAUTION",
                    "visual_confirmed": bool(self.camera_received),
                })

        found.sort(key=lambda item: item["distance_m"])
        self.detected_objects = found[:8]
        if self.detected_objects:
            top = self.detected_objects[0]
            self.front_summary = f"Gần nhất: {top['name_vi']} ({top['direction_vi']}, {top['distance_m']}m)"
        else:
            self.front_summary = f"Phía trước thông thoáng (khoảng trống {self.front_min:.2f}m)."

    # ------------------------------------------------------------------
    # COMMAND CALLBACKS (NAV, MOVE, EXPRESSION, SMART MODE, ESTOP, HUD)
    # ------------------------------------------------------------------
    def _set_expression(self, expr_id: str, duration_s: float = 6.0):
        eid = str(expr_id or "NEUTRAL").strip().upper()
        if eid not in EXPRESSION_POSES:
            eid = "NEUTRAL"
        self.expression = eid
        self.expression_until = time.monotonic() + max(1.0, min(30.0, float(duration_s)))

    def _on_expression_cmd(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {"expression": str(msg.data or "HAPPY")}
        eid = str(data.get("expression") or "HAPPY").strip().upper()
        dur = float(data.get("duration_s", 7.0))
        self._set_expression(eid, dur)
        self.get_logger().info(f"[FACE 3D] Expression -> {self.expression} ({dur:.1f}s)")

    def _on_mode_cmd(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {"mode": str(msg.data or "CONCIERGE_GREET")}
        mode = str(data.get("mode") or "CONCIERGE_GREET").strip().upper()
        valid = {
            "CONCIERGE_GREET", "SMART_EXPLORE", "GUIDED_TOUR", "FOLLOW_PERSON",
            "SECURITY_PATROL", "OBSTACLE_SHIELD", "ECO_STANDBY", "SHOWCASE_DEMO",
        }
        if mode not in valid:
            mode = "CONCIERGE_GREET"
        self.smart_mode = mode
        self.manual_move = None
        self.pattern_queue = []
        self.active_goal = None
        self.auto_patrol = mode in ("SMART_EXPLORE", "SECURITY_PATROL")
        if mode == "GUIDED_TOUR":
            self.tour_index = 0
            self.tour_pause_until = 0.0
            self._set_expression("GREETING", 5.0)
        elif mode == "ECO_STANDBY":
            self.cmd_pub.publish(Twist())
            self._set_expression("SLEEPY", 25.0)
        elif mode == "SECURITY_PATROL":
            self._set_expression("ALERT", 10.0)
        elif mode == "SHOWCASE_DEMO":
            self.cmd_pub.publish(Twist())
            self._set_expression("GREETING", 4.0)
        elif mode == "FOLLOW_PERSON":
            self._set_expression("CURIOUS", 8.0)
        elif mode == "OBSTACLE_SHIELD":
            self._set_expression("LISTENING", 8.0)
        else:
            self._set_expression("HAPPY", 5.0)
        self.nav_state_str = f"SMART MODE: {mode}"
        self.get_logger().info(f"[SMART MODE] Switched -> {mode}")

    def _resolve_station(self, data: dict):
        did = _norm(data.get("id") or data.get("destination_id") or "")
        name = str(data.get("name") or data.get("id") or "Mục tiêu HPC").strip()
        nlow = _norm(name)
        for st in self.active_stations:
            keys = [_norm(st["id"])] + [_norm(a) for a in st["aliases"]]
            if did in keys or any(k and k in nlow for k in keys):
                return st["id"], name, float(st["x"]), float(st["y"])
        rx = float(data.get("x", 2.0))
        ry = float(data.get("y", 2.0))
        scale = max(1.0, max(abs(rx), abs(ry)) / 4.2)
        return did or "custom", name, round(max(-4.5, min(4.5, rx / scale)), 2), round(max(-4.5, min(4.5, ry / scale)), 2)

    def _on_nav_goal(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {}
        if self.estop_active:
            return
        if data.get("cancel"):
            self.active_goal = None
            self.manual_move = None
            self.pattern_queue = []
            self.auto_patrol = False
            self.cmd_pub.publish(Twist())
            self.nav_state_str = "NAV CANCELLED (STOPPED)"
            return
        sid, sname, gx, gy = self._resolve_station(data)
        init_d = max(0.3, math.hypot(gx - self.x, gy - self.y))
        self.active_goal = {"id": sid, "name": sname, "x": gx, "y": gy, "initial_dist": init_d}
        self.manual_move = None
        self.pattern_queue = []
        self.auto_patrol = False
        self._set_expression("HAPPY", 6.0)
        self.nav_state_str = f"GAZEBO GUIDING -> {sname}"
        self.get_logger().info(f"[GAZEBO NAV] Dan duong vat ly toi {sname} ({gx:.2f}, {gy:.2f})")

    def _on_move_cmd(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {}
        if self.estop_active:
            return
        act = str(data.get("action") or "stop").strip().lower()
        dist_m = data.get("distance_m")
        dur = max(0.4, min(10.0, float(data.get("duration_s", 2.8))))
        now_m = time.monotonic()

        if act == "auto_patrol":
            self.smart_mode = "SMART_EXPLORE"
            self.active_goal = None
            self.manual_move = None
            self.pattern_queue = []
            self.auto_patrol = True
            self._set_expression("CURIOUS", 8.0)
            self.nav_state_str = "GAZEBO AUTO PATROL (LIDAR)"
            return

        if act == "return_home":
            self.manual_move = None
            self.pattern_queue = []
            self.auto_patrol = False
            init_d = max(0.3, math.hypot(-self.x, -self.y))
            self.active_goal = {"id": "home", "name": "Vị trí trung tâm (0,0)", "x": 0.0, "y": 0.0, "initial_dist": init_d}
            self._set_expression("HAPPY", 6.0)
            self.nav_state_str = "RETURNING HOME (0,0)"
            return

        if act == "pattern_square":
            self.active_goal = None
            self.auto_patrol = False
            self.manual_move = None
            self.pattern_queue = []
            for _ in range(4):
                self.pattern_queue.append({"vx": 0.36, "wz": 0.0, "label": "SQUARE LEG", "dur": 2.2})
                self.pattern_queue.append({"vx": 0.0, "wz": 0.85, "label": "SQUARE TURN 90", "dur": 1.85})
            self._set_expression("EXCITED", 12.0)
            return

        if act == "spin_360":
            self.active_goal = None
            self.auto_patrol = False
            self.pattern_queue = []
            self.manual_move = {"vx": 0.0, "wz": 1.05, "label": "SPIN 360 OBSERVE", "until": now_m + 6.0}
            self._set_expression("CURIOUS", 6.5)
            return

        self.active_goal = None
        self.pattern_queue = []
        self.auto_patrol = False
        if act in ("stop", "halt"):
            self.manual_move = None
            self.cmd_pub.publish(Twist())
            self._set_expression("NEUTRAL", 4.0)
            self.nav_state_str = "STOPPED (VOICE/UI CMD)"
        elif act == "forward":
            vx = 0.24 if self.smart_mode == "OBSTACLE_SHIELD" else 0.40
            if dist_m is not None:
                try:
                    dur = max(0.6, min(10.0, float(dist_m) / vx))
                except Exception:
                    pass
            self.manual_move = {"vx": vx, "wz": 0.0, "label": "GAZEBO FORWARD (TIEN)", "until": now_m + dur}
            self._set_expression("HAPPY", dur + 1.0)
            self.get_logger().info(f"[GAZEBO MOVE] FORWARD vx={vx:.2f} dur={dur:.1f}s")
        elif act in ("backward", "reverse", "back"):
            vx = -0.22 if self.smart_mode == "OBSTACLE_SHIELD" else -0.34
            if dist_m is not None:
                try:
                    dur = max(0.6, min(10.0, float(dist_m) / abs(vx)))
                except Exception:
                    pass
            self.manual_move = {"vx": vx, "wz": 0.0, "label": "GAZEBO REVERSE (LUI)", "until": now_m + dur}
            self._set_expression("CURIOUS", dur + 1.0)
            self.get_logger().info(f"[GAZEBO MOVE] BACKWARD vx={vx:.2f} dur={dur:.1f}s")
        elif act == "left":
            self.manual_move = {"vx": 0.0, "wz": 0.85, "label": "GAZEBO TURN LEFT", "until": now_m + min(dur, 4.0)}
            self._set_expression("CURIOUS", min(dur, 4.0) + 1.0)
        elif act == "right":
            self.manual_move = {"vx": 0.0, "wz": -0.85, "label": "GAZEBO TURN RIGHT", "until": now_m + min(dur, 4.0)}
            self._set_expression("CURIOUS", min(dur, 4.0) + 1.0)
        elif act == "turn_around":
            self.manual_move = {"vx": 0.0, "wz": 1.05, "label": "GAZEBO TURN 180", "until": now_m + 3.0}
            self._set_expression("CURIOUS", 3.5)

    def _on_estop(self, msg: Bool):
        self.estop_active = bool(msg.data)
        if self.estop_active:
            self.active_goal = None
            self.manual_move = None
            self.pattern_queue = []
            self.auto_patrol = False
            self.cmd_pub.publish(Twist())
            self._set_expression("ALERT", 30.0)
            self.nav_state_str = "E-STOP LOCKED (HALTED)"
        else:
            self._set_expression("NEUTRAL", 4.0)
            self.nav_state_str = "E-STOP RELEASED (READY)"

    def _on_hud_text(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {"text": str(msg.data or "")}
        fsm = str(data.get("fsm_state") or "").upper()
        reply = str(data.get("bot_reply") or data.get("text") or "").strip()
        if reply:
            self.hud_dialogue = f"LUMI [{fsm or 'SPEAKING'}]: {reply[:68]}"
            if self.expression in ("NEUTRAL", "SLEEPY", "LISTENING"):
                self._set_expression("SPEAKING", 3.5)
        elif fsm:
            self.hud_dialogue = f"LUMI VOICE OS: {fsm}"
            if fsm == "LISTENING" and self.expression == "SLEEPY":
                self._set_expression("LISTENING", 5.0)

    # ------------------------------------------------------------------
    # 12-JOINT 3D FACE & BODY ANIMATION LOOP (20 Hz)
    # ------------------------------------------------------------------
    def _animate_3d_face(self, now_m: float):
        # Determine effective expression with priority: E-Stop > Close Obstacle Danger > Timed > Mode Default
        if self.estop_active:
            eff = "ALERT"
        elif self.obstacle_alert == "DANGER" and self.vx > 0.05:
            eff = "ALERT"
        elif self.smart_mode == "SHOWCASE_DEMO" and now_m >= self.expression_until:
            idx = int(now_m / 3.0) % len(SHOWCASE_SEQUENCE)
            eff = SHOWCASE_SEQUENCE[idx]
            self.expression = eff
            self.expression_until = now_m + 3.0
        elif now_m > self.expression_until:
            if self.smart_mode == "ECO_STANDBY":
                eff = "SLEEPY"
            elif self.smart_mode == "SECURITY_PATROL":
                eff = "ALERT"
            elif self.smart_mode == "CONCIERGE_GREET" and self.detected_objects and self.detected_objects[0]["distance_m"] < 2.75 and self.detected_objects[0]["category"] == "PERSON":
                eff = "GREETING"
            else:
                eff = "NEUTRAL"
            self.expression = eff
        else:
            eff = self.expression

        pose = dict(EXPRESSION_POSES.get(eff, EXPRESSION_POSES["NEUTRAL"]))

        # Dynamic motion overlays for lifelike animation!
        if eff == "GREETING":
            pose["arm_right"] = -2.00 + 0.32 * math.sin(now_m * 7.5)
            pose["head_pitch"] = -0.06 + 0.06 * math.sin(now_m * 3.0)
        elif eff == "DANCING":
            pose["arm_left"] = -1.25 + 0.75 * math.sin(now_m * 5.2)
            pose["arm_right"] = -1.25 - 0.75 * math.sin(now_m * 5.2)
            pose["head_yaw"] = 0.24 * math.sin(now_m * 2.6)
            pose["head_pitch"] = -0.05 + 0.08 * math.sin(now_m * 5.2)
        elif eff == "SPEAKING":
            pose["mouth_center"] = -0.008 + 0.009 * math.sin(now_m * 14.0)
            pose["head_yaw"] = 0.08 * math.sin(now_m * 1.8)
            pose["arm_right"] = -0.35 + 0.12 * math.sin(now_m * 3.2)
        elif eff == "EXCITED":
            pose["arm_left"] = -1.85 + 0.22 * math.sin(now_m * 8.0)
            pose["arm_right"] = -1.85 + 0.22 * math.sin(now_m * 8.0)
        elif eff == "CURIOUS":
            pose["head_yaw"] = 0.30 * math.sin(now_m * 1.4)
        elif eff == "SLEEPY":
            pose["head_pitch"] = 0.22 + 0.06 * math.sin(now_m * 1.1)
        elif eff == "ALERT":
            pose["alert_bar"] = 0.013 if int(now_m * 5) % 2 == 0 else -0.002
        elif eff == "CONCIERGE_GREET" or (self.smart_mode == "CONCIERGE_GREET" and eff == "NEUTRAL"):
            # Gently track closest detected object in front FOV with head yaw
            if self.detected_objects and abs(self.detected_objects[0]["angle_deg"]) <= 42.0:
                pose["head_yaw"] = max(-0.55, min(0.55, math.radians(self.detected_objects[0]["angle_deg"]) * 0.65))

        # Automatic natural blinking every 3.4s for open-eyed expressions
        if eff in ("NEUTRAL", "HAPPY", "LISTENING", "CURIOUS", "SPEAKING", "GREETING", "EXCITED", "PROUD"):
            if now_m >= self.next_blink_ts:
                self.blink_end_ts = now_m + 0.16
                self.next_blink_ts = now_m + 3.4
            if now_m <= self.blink_end_ts:
                pose["eyelid_left"] = -0.054
                pose["eyelid_right"] = -0.054

        for jn in JOINT_NAMES:
            msg = Float64()
            msg.data = float(pose.get(jn, 0.0))
            self.joint_pubs[jn].publish(msg)

    # ------------------------------------------------------------------
    # MAIN 20 Hz CONTROL & SMART AUTONOMOUS BEHAVIOR LOOP
    # ------------------------------------------------------------------
    def _control_step(self):
        now_m = time.monotonic()
        self._animate_3d_face(now_m)

        t = Twist()
        if self.estop_active:
            self.cmd_pub.publish(t)
            return

        safe_stop = 0.85 if self.smart_mode == "OBSTACLE_SHIELD" else 0.58
        safe_steer = 1.20 if self.smart_mode == "OBSTACLE_SHIELD" else 0.92
        front_eff = min(self.front_min, self.front_left_min + 0.10, self.front_right_min + 0.10)

        # 0. Pattern sequence queue (e.g., drive square)
        if self.manual_move is None and self.pattern_queue:
            seg = self.pattern_queue.pop(0)
            self.manual_move = {"vx": seg["vx"], "wz": seg["wz"], "label": seg["label"], "until": now_m + seg["dur"]}

        # 1. Manual / Voice motion with real Gazebo LiDAR collision guard (forward only; reverse unobstructed)
        if self.manual_move is not None:
            if now_m >= self.manual_move["until"]:
                self.manual_move = None
                self.cmd_pub.publish(t)
                self.nav_state_str = f"STOPPED ({self.smart_mode})"
                return
            if self.manual_move["vx"] > 0 and front_eff < safe_stop:
                t.linear.x = 0.0
                t.angular.z = 0.65 if self.left_min >= self.right_min else -0.65
                self.nav_state_str = "LIDAR SAFETY AVOID"
            else:
                t.linear.x = self.manual_move["vx"]
                t.angular.z = self.manual_move["wz"]
                self.nav_state_str = self.manual_move["label"]
            self.cmd_pub.publish(t)
            return

        # 2. Directed campus goal navigation (also powers GUIDED_TOUR!)
        if self.active_goal is not None:
            gx, gy, gname = self.active_goal["x"], self.active_goal["y"], self.active_goal["name"]
            dist = math.hypot(gx - self.x, gy - self.y)
            if dist <= 0.48:
                self.cmd_pub.publish(t)
                self.nav_state_str = f"ARRIVED: {gname}"
                self.active_goal = None
                self._set_expression("PROUD", 4.5)
                if self.smart_mode == "GUIDED_TOUR":
                    self.tour_index = (self.tour_index + 1) % max(1, len(self.active_stations))
                    self.tour_pause_until = now_m + 3.0
                return
            desired = math.atan2(gy - self.y, gx - self.x)
            err = _norm_angle(desired - self.theta)
            max_v = 0.24 if self.smart_mode == "OBSTACLE_SHIELD" else 0.34
            if front_eff < safe_stop:
                t.linear.x = 0.0
                t.angular.z = 0.65 if self.left_min >= self.right_min else -0.65
                self.nav_state_str = f"AVOIDING -> {gname} ({dist:.1f}m)"
            elif front_eff < safe_steer:
                steer = 0.55 if self.left_min >= self.right_min else -0.55
                t.linear.x = min(0.18, max_v)
                t.angular.z = max(-0.85, min(0.85, 0.55 * steer + 0.85 * err))
                self.nav_state_str = f"STEERING -> {gname} ({dist:.1f}m)"
            else:
                t.angular.z = max(-0.90, min(0.90, 1.40 * err))
                t.linear.x = max_v if abs(err) < 0.65 else 0.08
                self.nav_state_str = f"GUIDING -> {gname} ({dist:.1f}m)"
            self.cmd_pub.publish(t)
            return

        # 3. Smart Mode Autonomous Behaviors
        if self.smart_mode == "GUIDED_TOUR" and now_m >= self.tour_pause_until:
            st = self.active_stations[self.tour_index % len(self.active_stations)]
            init_d = max(0.3, math.hypot(st["x"] - self.x, st["y"] - self.y))
            self.active_goal = {"id": st["id"], "name": st["name"], "x": st["x"], "y": st["y"], "initial_dist": init_d}
            self.nav_state_str = f"TOUR STOP -> {st['name']}"
            return

        if self.smart_mode == "FOLLOW_PERSON":
            target = next((o for o in self.detected_objects if o["category"] == "PERSON"), None)
            if target is None and self.detected_objects:
                target = self.detected_objects[0]
            if target is not None and target["distance_m"] < 4.2:
                err_rad = math.radians(target["angle_deg"])
                t.angular.z = max(-0.75, min(0.75, 1.2 * err_rad))
                if target["distance_m"] > 1.55 and front_eff > 0.70:
                    t.linear.x = 0.28
                    self.nav_state_str = f"FOLLOWING {target['name_en']} ({target['distance_m']}m)"
                elif target["distance_m"] < 0.95:
                    t.linear.x = -0.18
                    self.nav_state_str = f"YIELDING BACK ({target['distance_m']}m)"
                else:
                    t.linear.x = 0.0
                    self.nav_state_str = f"HOLDING POLITE DISTANCE ({target['distance_m']}m)"
            else:
                self.nav_state_str = "FOLLOW MODE: SCANNING..."
            self.cmd_pub.publish(t)
            return

        if self.auto_patrol or self.smart_mode in ("SMART_EXPLORE", "SECURITY_PATROL"):
            if front_eff < safe_stop:
                t.linear.x = 0.0
                t.angular.z = 0.65 if self.left_min >= self.right_min else -0.65
                self.nav_state_str = f"{self.smart_mode}: AVOID"
            elif front_eff < safe_steer:
                t.linear.x = 0.16
                t.angular.z = 0.45 if self.left_min >= self.right_min else -0.45
                self.nav_state_str = f"{self.smart_mode}: STEER"
            else:
                t.linear.x = 0.28
                t.angular.z = 0.0
                self.nav_state_str = f"{self.smart_mode}: PATROL"
            self.cmd_pub.publish(t)

    # ------------------------------------------------------------------
    # TELEMETRY & VIZ
    # ------------------------------------------------------------------
    def _publish_viz(self):
        now = self.get_clock().now().to_msg()
        if self.history_poses:
            path = Path()
            path.header.stamp = now
            path.header.frame_id = "odom"
            path.poses = self.history_poses
            self.path_pub.publish(path)

        ma = MarkerArray()
        m = Marker()
        m.header.stamp = now
        m.header.frame_id = "base_footprint"
        m.ns = "lumi_hud"
        m.id = 0
        m.type = Marker.TEXT_VIEW_FACING
        m.action = Marker.ADD
        m.pose.position.z = 1.42
        m.scale.z = 0.11
        m.color.a = 1.0
        if self.estop_active or self.obstacle_alert == "DANGER":
            m.color.r, m.color.g, m.color.b = (1.0, 0.25, 0.20)
        else:
            m.color.r, m.color.g, m.color.b = (0.15, 0.90, 1.0)
        m.text = f"[{self.smart_mode} | FACE:{self.expression}]\n{self.nav_state_str}\n{self.hud_dialogue}"
        ma.markers.append(m)
        self.hud_pub.publish(ma)

    def _poll_cmd_inbox(self):
        """Kênh dự phòng qua tệp dùng chung data/sim3d_cmd_inbox.jsonl đảm bảo 100% lệnh từ Windows tới Gazebo."""
        if not os.path.isfile(SIM3D_CMD_INBOX_PATH):
            return
        try:
            size = os.path.getsize(SIM3D_CMD_INBOX_PATH)
            if size < self._cmd_inbox_offset:
                self._cmd_inbox_offset = 0
            if size == self._cmd_inbox_offset:
                return
            with open(SIM3D_CMD_INBOX_PATH, "r", encoding="utf-8", errors="replace") as f:
                f.seek(self._cmd_inbox_offset)
                lines = f.readlines()
                self._cmd_inbox_offset = f.tell()
            now_ts = time.time()
            for raw in lines:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    item = json.loads(raw)
                except Exception:
                    continue
                if now_ts - float(item.get("ts", now_ts)) > 15.0:
                    continue
                topic = str(item.get("topic") or "").strip()
                msg_dict = item.get("msg") or {}
                if topic == "/lumi/cmd/estop":
                    bmsg = Bool()
                    bmsg.data = bool(msg_dict.get("data", False))
                    self._on_estop(bmsg)
                else:
                    smsg = String()
                    smsg.data = str(msg_dict.get("data", ""))
                    if topic == "/lumi/cmd/move":
                        self._on_move_cmd(smsg)
                    elif topic == "/robot/nav_goal":
                        self._on_nav_goal(smsg)
                    elif topic == "/lumi/cmd/expression":
                        self._on_expression_cmd(smsg)
                    elif topic == "/lumi/cmd/mode":
                        self._on_mode_cmd(smsg)
                    elif topic == "/lumi/cmd/world":
                        self._on_world_cmd(smsg)
                    elif topic == "/lumi/hud_text":
                        self._on_hud_text(smsg)
        except Exception:
            pass

    def _on_world_cmd(self, msg: String):
        """Chuyển đổi danh mục trạm & vật thể ngữ nghĩa theo bất kỳ thế giới 3D nào (10 phong cảnh + vietnam/hpc)."""
        raw = (msg.data or "").strip()
        w = raw
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                w = str(obj.get("world") or w)
        except Exception:
            pass
        wkey, stations, objects = _resolve_world_assets(w)
        self.active_world = wkey
        self.active_stations = list(stations)
        self.active_objects = list(objects)
        self.tour_index = 0
        self.nav_state_str = f"WORLD SWITCHED -> {wkey.upper()}"

    def _write_telemetry(self):
        goal_dist = None
        progress_pct = 0
        goal_name = None
        goal_coords = None
        if self.active_goal is not None:
            goal_name = self.active_goal["name"]
            goal_coords = {"x": round(float(self.active_goal["x"]), 2), "y": round(float(self.active_goal["y"]), 2)}
            goal_dist = round(math.hypot(self.active_goal["x"] - self.x, self.active_goal["y"] - self.y), 2)
            init_d = max(0.3, float(self.active_goal.get("initial_dist", 1.0)))
            progress_pct = int(max(0, min(99, round((1.0 - goal_dist / init_d) * 100))))

        trail = [
            [round(float(p.pose.position.x), 2), round(float(p.pose.position.y), 2)]
            for p in self.history_poses[-40:]
        ]

        payload = {
            "ts": round(time.time(), 2),
            "engine": "gazebo_fortress",
            "world": self.active_world,
            "bridge_host": self.bridge_host,
            "rosbridge_port": self.rosbridge_port,
            "foxglove_port": self.foxglove_port,
            "x": round(self.x, 3),
            "y": round(self.y, 3),
            "theta_deg": round(math.degrees(self.theta), 1),
            "vx": round(self.vx, 3),
            "wz": round(self.wz, 3),
            "front_min": round(self.front_min, 2),
            "front_left_min": round(self.front_left_min, 2),
            "front_right_min": round(self.front_right_min, 2),
            "left_min": round(self.left_min, 2),
            "right_min": round(self.right_min, 2),
            "lidar_bins_36": self.lidar_bins_36,
            "trajectory": trail,
            "obstacle_alert": self.obstacle_alert,
            "expression": self.expression,
            "smart_mode": self.smart_mode,
            "detected_objects": self.detected_objects,
            "front_summary": self.front_summary,
            "camera_received": self.camera_received,
            "camera_brightness": self.camera_brightness,
            "nav_state": self.nav_state_str,
            "estop_active": self.estop_active,
            "auto_patrol": self.auto_patrol,
            "active_goal": goal_name,
            "active_goal_coords": goal_coords,
            "goal_dist_m": goal_dist,
            "progress_pct": progress_pct,
            "hud_dialogue": self.hud_dialogue,
            "odom_received": self.odom_received,
            "scan_received": bool(self.last_scan_ts > 0.0),
        }
        try:
            os.makedirs(os.path.dirname(SIM3D_STATE_PATH), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".sim3d_", suffix=".json", dir=os.path.dirname(SIM3D_STATE_PATH), text=True)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False)
            os.replace(tmp, SIM3D_STATE_PATH)
        except Exception:
            pass


def main(args=None):
    rclpy.init(args=args)
    node = GazeboLumiController()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, Exception):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
