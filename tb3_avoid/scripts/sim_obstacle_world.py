#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỆ THỐNG MÔ PHỎNG KHÔNG GIAN 3D & ĐIỀU HƯỚNG TỰ HÀNH CHUYÊN SÂU (TÍCH HỢP VOICE OS)
Sinh viên: Nguyễn Văn Dịu (Lớp 2624CNT01) - GVHD: ThS. Hoàng Ngọc Hưng
Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC) - 12/2026

TÍNH NĂNG CHUYÊN SÂU:
1. Bản đồ chi phí thời gian thực Costmap 2D (OccupancyGrid) với vùng giãn nở (Inflation Layer).
2. Đường quỹ đạo di chuyển lịch sử (Trajectory History Path) và đường dự đoán chuyển động (Local Path).
3. Đám mây điểm LiDAR 360 độ phản xạ đa tia từ 7 vật cản và 4 tường bao.
4. 5 Điểm mốc 3D khuôn viên HPC (Đào tạo A2-102, Thư viện, Hội trường A, Canteen, KTX)
   kết nối trực tiếp giọng nói/Web UI qua /robot/nav_goal, /lumi/cmd/move, /lumi/cmd/estop, /lumi/hud_text.
5. Bảng thông số nổi 3D HUD (Floating 3D Text) bay trên đầu xe cập nhật thuật toán né Sector-Min
   và trạng thái giao tiếp trực tiếp của Robot Lumi.
6. Ghi tệp telemetry đo thật nguyên tử data/sim3d_state.json cho giao diện Web Voice OS.
"""

import json
import math
import os
import random
import tempfile
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, TransformStamped, Quaternion, PolygonStamped, Point32, PoseStamped
from nav_msgs.msg import Odometry, OccupancyGrid, Path
from sensor_msgs.msg import JointState, LaserScan
from std_msgs.msg import Bool, String
from visualization_msgs.msg import Marker, MarkerArray
import tf2_ros


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIM3D_STATE_PATH = os.path.join(ROOT_DIR, "data", "sim3d_state.json")

# 5 mốc khuôn viên HPC bố trí an toàn trong đấu trường 3D 10m x 10m (tránh trùng 7 vật cản)
CAMPUS_ARENA_LANDMARKS = [
    {"id": "academic_office", "aliases": ["phong_dao_tao", "a2-102", "dao tao"], "name": "Phong Dao tao A2-102", "x": -3.4, "y": 3.0},
    {"id": "library", "aliases": ["thu_vien", "thuvien", "library"], "name": "Thu vien trung tam", "x": 3.4, "y": 3.2},
    {"id": "hall_a", "aliases": ["hoi_truong_a", "hoi truong"], "name": "Hoi truong A", "x": 3.4, "y": -3.0},
    {"id": "canteen", "aliases": ["cantin", "nha an", "canteen"], "name": "Canteen HPC", "x": -3.4, "y": -3.0},
    {"id": "dorm", "aliases": ["ky_tuc_xa", "ktx", "dorm"], "name": "Ky tuc xa HPC", "x": 0.0, "y": 3.6},
]


def euler_to_quaternion(yaw: float) -> Quaternion:
    q = Quaternion()
    q.x = 0.0
    q.y = 0.0
    q.z = math.sin(yaw / 2.0)
    q.w = math.cos(yaw / 2.0)
    return q


def normalize_angle(a: float) -> float:
    return math.atan2(math.sin(a), math.cos(a))


class AdvancedSimWorld(Node):
    def __init__(self):
        super().__init__('sim_obstacle_world')

        # Tọa độ và vận tốc robot (odom frame)
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.vx = 0.0
        self.wz = 0.0
        self.wheel_left_pos = 0.0
        self.wheel_right_pos = 0.0
        self.wheel_radius = 0.033
        self.wheel_separation = 0.287
        self.robot_radius = 0.22
        self.last_time = self.get_clock().now()
        self.last_cmd_time = self.last_time

        # Bán kính phòng 10m x 10m (nửa rộng = 4.8m)
        self.room_half = 4.8

        # 7 Vật cản trong không gian (x, y, bán kính r, loại vật thể)
        self.obstacles = [
            (1.5, 0.25, 0.45, "column"),
            (2.8, -1.3, 0.50, "crate"),
            (-1.5, 1.8, 0.55, "column"),
            (-2.2, -1.5, 0.48, "crate"),
            (0.5, 2.2, 0.42, "column"),
            (2.4, 2.4, 0.52, "crate"),
            (-1.2, -2.4, 0.48, "column"),
        ]

        # Bộ nhớ lưu vết quỹ đạo lịch sử
        self.history_poses = []
        self.max_history = 400

        # Khoảng cách đo được từ LiDAR 3 phân vùng Sector-Min
        self.front_min = 2.0
        self.left_min = 2.0
        self.right_min = 2.0
        self.nav_state_str = "READY (VOICE + 3D LINKED)"
        self.nav_color = (0.1, 0.9, 0.25)

        # Trạng thái tương tác trực tiếp với Web Voice OS
        self.estop_active = False
        self.auto_patrol = True
        self.active_goal = None          # {"id", "name", "x", "y", "initial_dist"}
        self.manual_move = None          # {"vx", "wz", "label", "until"}
        self.hud_dialogue = "LUMI: SAN SANG GIAO TIEP 5 NGON NGU"

        # Khởi tạo các Publisher
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.joint_pub = self.create_publisher(JointState, '/joint_states', 10)
        self.scan_pub = self.create_publisher(LaserScan, '/scan', 10)
        self.costmap_pub = self.create_publisher(OccupancyGrid, '/costmap', 5)
        self.history_path_pub = self.create_publisher(Path, '/trajectory_history', 10)
        self.local_path_pub = self.create_publisher(Path, '/local_planned_path', 10)
        self.safety_poly_pub = self.create_publisher(PolygonStamped, '/safety_zone', 10)
        self.hud_pub = self.create_publisher(MarkerArray, '/robot_hud', 10)
        self.marker_pub = self.create_publisher(MarkerArray, '/obstacle_markers', 10)
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.auto_enable_pub = self.create_publisher(Bool, '/tb3/auto_enable', 10)

        self.tf_broadcaster = tf2_ros.TransformBroadcaster(self)

        # Đăng ký nhận lệnh vận tốc + lệnh tương tác trực tiếp từ Web Voice OS / rosbridge
        self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        self.create_subscription(String, '/robot/nav_goal', self.nav_goal_callback, 10)
        self.create_subscription(String, '/lumi/cmd/move', self.move_cmd_callback, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self.estop_callback, 10)
        self.create_subscription(String, '/lumi/hud_text', self.hud_text_callback, 10)

        # Xây dựng Costmap tĩnh trước (tiết kiệm CPU)
        self.precompute_costmap()

        # Timers
        self.timer_physics = self.create_timer(0.02, self.update_physics)     # 50 Hz
        self.timer_control = self.create_timer(0.05, self.update_controller)  # 20 Hz
        self.timer_scan = self.create_timer(0.1, self.publish_scan)           # 10 Hz
        self.timer_costmap = self.create_timer(1.0, self.publish_costmap)     # 1 Hz
        self.timer_paths = self.create_timer(0.1, self.publish_paths)         # 10 Hz
        self.timer_hud = self.create_timer(0.1, self.publish_hud)             # 10 Hz
        self.timer_markers = self.create_timer(0.5, self.publish_markers)     # 2 Hz
        self.timer_telemetry = self.create_timer(0.25, self.write_telemetry)  # 4 Hz

        self.get_logger().info("[OK] Mo phong 3D Gazebo Fortress da kich hoat + Lien thong Web Voice OS (/robot/nav_goal, /lumi/cmd/move, /lumi/cmd/estop, /lumi/hud_text)")

    def _set_auto_patrol(self, enabled: bool):
        self.auto_patrol = bool(enabled)
        msg = Bool()
        msg.data = self.auto_patrol
        self.auto_enable_pub.publish(msg)

    def _resolve_arena_coords(self, data: dict):
        dest_id = str(data.get("id") or data.get("destination_id") or "").strip().lower()
        dest_name = str(data.get("name") or dest_id or "Muc tieu").strip()
        low_name = dest_name.lower()

        for lm in CAMPUS_ARENA_LANDMARKS:
            keys = [lm["id"]] + lm["aliases"]
            if dest_id in keys or any(k in low_name for k in keys):
                return lm["id"], dest_name, float(lm["x"]), float(lm["y"])

        # Clamp arbitrary campus coordinates safely inside the 10m x 10m arena
        raw_x = float(data.get("x", 2.0))
        raw_y = float(data.get("y", 2.0))
        scale = max(1.0, max(abs(raw_x), abs(raw_y)) / 3.6)
        tx = max(-3.8, min(3.8, raw_x / scale))
        ty = max(-3.8, min(3.8, raw_y / scale))
        return dest_id or "custom", dest_name, round(tx, 2), round(ty, 2)

    def nav_goal_callback(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {}
        if self.estop_active:
            return
        if data.get("cancel"):
            self.active_goal = None
            self.manual_move = None
            self.vx = 0.0
            self.wz = 0.0
            self._set_auto_patrol(False)
            self.nav_state_str = "NAV CANCELLED (STOPPED)"
            self.nav_color = (0.65, 0.72, 0.85)
            return

        gid, gname, gx, gy = self._resolve_arena_coords(data)
        init_dist = max(0.25, math.hypot(gx - self.x, gy - self.y))
        self.active_goal = {
            "id": gid,
            "name": gname,
            "x": gx,
            "y": gy,
            "initial_dist": init_dist,
        }
        self.manual_move = None
        self._set_auto_patrol(False)
        self.nav_state_str = f"NAV -> {gname}"
        self.nav_color = (0.15, 0.65, 1.0)
        self.get_logger().info(f"[NAV_GOAL] Nhan lenh dan duong toi {gname} ({gx:.2f}, {gy:.2f})")

    def move_cmd_callback(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {}
        if self.estop_active:
            return
        action = str(data.get("action") or "stop").strip().lower()
        dist_m = data.get("distance_m")
        duration = max(0.4, min(10.0, float(data.get("duration_s", 2.6))))
        speed = max(0.05, min(0.40, float(data.get("linear_speed", 0.30))))
        turn = max(0.15, min(1.1, float(data.get("angular_speed", 0.80))))

        if action == "auto_patrol":
            self.active_goal = None
            self.manual_move = None
            self._set_auto_patrol(True)
            self.nav_state_str = "AUTO PATROL (SECTOR-MIN)"
            self.nav_color = (0.10, 0.90, 0.25)
            return

        self.active_goal = None
        self._set_auto_patrol(False)
        now_m = time.monotonic()

        if action in ("stop", "halt"):
            self.manual_move = None
            self.vx = 0.0
            self.wz = 0.0
            t = Twist()
            self.cmd_vel_pub.publish(t)
            self.nav_state_str = "STOPPED (VOICE/UI CMD)"
            self.nav_color = (0.65, 0.72, 0.85)
        elif action == "forward":
            if dist_m is not None:
                try:
                    duration = max(0.6, min(10.0, float(dist_m) / speed))
                except Exception:
                    pass
            self.manual_move = {"vx": speed, "wz": 0.0, "label": "VOICE/UI FORWARD", "until": now_m + duration}
        elif action in ("backward", "reverse", "back"):
            rvx = speed * 0.85
            if dist_m is not None:
                try:
                    duration = max(0.6, min(10.0, float(dist_m) / rvx))
                except Exception:
                    pass
            self.manual_move = {"vx": -rvx, "wz": 0.0, "label": "VOICE/UI REVERSE", "until": now_m + duration}
        elif action == "left":
            self.manual_move = {"vx": 0.0, "wz": turn, "label": "VOICE/UI TURN LEFT", "until": now_m + min(duration, 2.2)}
        elif action == "right":
            self.manual_move = {"vx": 0.0, "wz": -turn, "label": "VOICE/UI TURN RIGHT", "until": now_m + min(duration, 2.2)}
        elif action == "turn_around":
            self.manual_move = {"vx": 0.0, "wz": 1.05, "label": "VOICE/UI TURN 180", "until": now_m + 3.0}

    def estop_callback(self, msg: Bool):
        self.estop_active = bool(msg.data)
        if self.estop_active:
            self.active_goal = None
            self.manual_move = None
            self.vx = 0.0
            self.wz = 0.0
            self._set_auto_patrol(False)
            self.cmd_vel_pub.publish(Twist())
            self.nav_state_str = "E-STOP LOCKED (HALTED)"
            self.nav_color = (0.98, 0.12, 0.12)
        else:
            self.nav_state_str = "E-STOP RELEASED (READY)"
            self.nav_color = (0.10, 0.90, 0.25)

    def hud_text_callback(self, msg: String):
        try:
            data = json.loads(msg.data) if msg.data else {}
        except Exception:
            data = {"text": str(msg.data or "")}
        fsm_st = str(data.get("fsm_state") or "").strip().upper()
        reply = str(data.get("bot_reply") or data.get("text") or "").strip()
        user_q = str(data.get("user_text") or "").strip()
        if reply:
            short_r = (reply[:64] + "...") if len(reply) > 64 else reply
            prefix = f"LUMI [{fsm_st or 'REPLY'}]: "
            self.hud_dialogue = prefix + short_r
        elif user_q:
            short_q = (user_q[:56] + "...") if len(user_q) > 56 else user_q
            self.hud_dialogue = f"USER: {short_q}"
        elif fsm_st:
            self.hud_dialogue = f"LUMI VOICE OS: {fsm_st}"

    def update_controller(self):
        """Bộ điều khiển dẫn đường mục tiêu & lệnh giọng nói có tránh vật cản LiDAR."""
        if self.estop_active:
            self.vx = 0.0
            self.wz = 0.0
            return

        # 1. Xử lý lệnh di chuyển thủ công / giọng nói có kiểm tra va chạm phía trước
        if self.manual_move is not None:
            if time.monotonic() >= self.manual_move["until"]:
                self.manual_move = None
                self.cmd_vel_pub.publish(Twist())
                self.nav_state_str = "STOPPED (READY)"
                self.nav_color = (0.65, 0.72, 0.85)
                return
            t = Twist()
            req_vx = self.manual_move["vx"]
            req_wz = self.manual_move["wz"]
            if req_vx > 0 and self.front_min < 0.42:
                # Khóa an toàn chống đâm tường/vật cản
                t.linear.x = 0.0
                t.angular.z = 0.55 if self.left_min >= self.right_min else -0.55
                self.nav_state_str = "SAFETY AVOID OBSTACLE"
                self.nav_color = (0.95, 0.65, 0.10)
            else:
                t.linear.x = req_vx
                t.angular.z = req_wz
                self.nav_state_str = self.manual_move["label"]
                self.nav_color = (0.15, 0.75, 1.0)
            self.cmd_vel_pub.publish(t)
            return

        # 2. Xử lý dẫn đường tới điểm mốc khuôn viên HPC (Goal-Seeking + Sector-Min Avoidance)
        if self.active_goal is not None:
            gx = self.active_goal["x"]
            gy = self.active_goal["y"]
            gname = self.active_goal["name"]
            dist = math.hypot(gx - self.x, gy - self.y)
            t = Twist()

            if dist <= 0.35:
                self.cmd_vel_pub.publish(t)
                self.nav_state_str = f"ARRIVED: {gname}"
                self.nav_color = (0.10, 0.95, 0.35)
                self.active_goal = None
                return

            desired_yaw = math.atan2(gy - self.y, gx - self.x)
            err_yaw = normalize_angle(desired_yaw - self.theta)

            if self.front_min < 0.45:
                # Né vật cản ưu tiên phía trống hơn
                t.linear.x = 0.0
                t.angular.z = 0.65 if self.left_min >= self.right_min else -0.65
                self.nav_state_str = f"AVOIDING -> {gname} ({dist:.1f}m)"
                self.nav_color = (0.95, 0.65, 0.10)
            elif self.front_min < 0.78:
                steer = 0.55 if self.left_min >= self.right_min else -0.55
                t.linear.x = 0.14
                t.angular.z = max(-0.85, min(0.85, 0.6 * steer + 0.8 * err_yaw))
                self.nav_state_str = f"STEERING -> {gname} ({dist:.1f}m)"
                self.nav_color = (0.95, 0.78, 0.15)
            else:
                t.angular.z = max(-0.90, min(0.90, 1.45 * err_yaw))
                t.linear.x = 0.28 if abs(err_yaw) < 0.65 else 0.08
                self.nav_state_str = f"GUIDING -> {gname} ({dist:.1f}m)"
                self.nav_color = (0.15, 0.72, 1.0)

            self.cmd_vel_pub.publish(t)

    def precompute_costmap(self):
        """Khởi tạo trước bản đồ chi phí 2D OccupancyGrid (100x100 ô, độ phân giải 0.1m)"""
        self.res = 0.10
        self.grid_size = 100
        self.costmap_data = [0] * (self.grid_size * self.grid_size)

        inflation_r = 0.60

        for gy in range(self.grid_size):
            for gx in range(self.grid_size):
                wx = -5.0 + (gx + 0.5) * self.res
                wy = -5.0 + (gy + 0.5) * self.res
                idx = gy * self.grid_size + gx

                if abs(wx) >= self.room_half or abs(wy) >= self.room_half:
                    self.costmap_data[idx] = 100
                    continue

                min_dist = min(
                    self.room_half - abs(wx),
                    self.room_half - abs(wy)
                )

                is_lethal = False
                for ox, oy, r, _ in self.obstacles:
                    d = math.hypot(wx - ox, wy - oy) - r
                    if d <= 0.0:
                        is_lethal = True
                        break
                    if d < min_dist:
                        min_dist = d

                if is_lethal:
                    self.costmap_data[idx] = 100
                elif min_dist < inflation_r:
                    cost = int(99.0 * (1.0 - min_dist / inflation_r))
                    self.costmap_data[idx] = max(1, min(99, cost))
                else:
                    self.costmap_data[idx] = 0

    def cmd_vel_callback(self, msg: Twist):
        if self.estop_active:
            self.vx = 0.0
            self.wz = 0.0
            return
        self.vx = float(msg.linear.x)
        self.wz = float(msg.angular.z)
        self.last_cmd_time = self.get_clock().now()

        if self.active_goal is not None or self.manual_move is not None:
            return

        if abs(self.vx) < 0.005 and abs(self.wz) < 0.005:
            self.nav_state_str = "STOPPED (IDLE)"
            self.nav_color = (0.60, 0.70, 0.85)
        elif abs(self.vx) < 0.01 and abs(self.wz) >= 0.05:
            self.nav_state_str = "EMERGENCY_STOP & SPIN"
            self.nav_color = (0.95, 0.15, 0.15)
        elif self.vx < -0.01:
            self.nav_state_str = "REVERSING"
            self.nav_color = (0.95, 0.55, 0.15)
        elif abs(self.wz) > 0.2:
            self.nav_state_str = f"DECEL & AVOID ({'LEFT' if self.wz > 0 else 'RIGHT'})"
            self.nav_color = (0.95, 0.75, 0.10)
        else:
            self.nav_state_str = "FORWARD_SAFE (NOMINAL)"
            self.nav_color = (0.10, 0.90, 0.25)

    def update_physics(self):
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time

        if dt <= 0.0 or dt > 0.5:
            return

        if (current_time - self.last_cmd_time).nanoseconds / 1e9 > 1.5 and (abs(self.vx) > 0 or abs(self.wz) > 0):
            self.vx = 0.0
            self.wz = 0.0
            if not self.estop_active and self.active_goal is None:
                self.nav_state_str = "STOPPED (WATCHDOG)"
                self.nav_color = (0.60, 0.70, 0.85)

        self.theta = normalize_angle(self.theta + self.wz * dt)

        v_left = self.vx - (self.wz * self.wheel_separation / 2.0)
        v_right = self.vx + (self.wz * self.wheel_separation / 2.0)
        self.wheel_left_pos += (v_left / self.wheel_radius) * dt
        self.wheel_right_pos += (v_right / self.wheel_radius) * dt

        new_x = self.x + self.vx * math.cos(self.theta) * dt
        new_y = self.y + self.vx * math.sin(self.theta) * dt

        new_x = max(-self.room_half + 0.35, min(self.room_half - 0.35, new_x))
        new_y = max(-self.room_half + 0.35, min(self.room_half - 0.35, new_y))

        collided = False
        for ox, oy, r, _ in self.obstacles:
            if math.hypot(new_x - ox, new_y - oy) < (r + self.robot_radius):
                collided = True
                break
        if not collided:
            self.x = new_x
            self.y = new_y

        js = JointState()
        js.header.stamp = current_time.to_msg()
        js.name = ['wheel_left_joint', 'wheel_right_joint']
        js.position = [self.wheel_left_pos, self.wheel_right_pos]
        self.joint_pub.publish(js)

        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_footprint'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        t.transform.rotation = euler_to_quaternion(self.theta)
        self.tf_broadcaster.sendTransform(t)

        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_footprint'
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation = t.transform.rotation
        odom.twist.twist.linear.x = self.vx
        odom.twist.twist.angular.z = self.wz
        self.odom_pub.publish(odom)

        p = PoseStamped()
        p.header = odom.header
        p.pose = odom.pose.pose
        if not self.history_poses or math.hypot(
            p.pose.position.x - self.history_poses[-1].pose.position.x,
            p.pose.position.y - self.history_poses[-1].pose.position.y,
        ) > 0.05:
            self.history_poses.append(p)
            if len(self.history_poses) > self.max_history:
                self.history_poses.pop(0)

    def publish_scan(self):
        current_time = self.get_clock().now()
        scan = LaserScan()
        scan.header.stamp = current_time.to_msg()
        scan.header.frame_id = 'base_scan'

        num_samples = 360
        scan.angle_min = -math.pi
        scan.angle_increment = 2.0 * math.pi / num_samples
        scan.angle_max = scan.angle_min + (num_samples - 1) * scan.angle_increment
        scan.time_increment = 0.1 / num_samples
        scan.scan_time = 0.1
        scan.range_min = 0.12
        scan.range_max = 4.0

        ranges = []
        intensities = []

        scan_x = self.x - 0.064 * math.cos(self.theta)
        scan_y = self.y - 0.064 * math.sin(self.theta)

        f_dists, l_dists, r_dists = [], [], []

        for i in range(num_samples):
            angle = scan.angle_min + i * scan.angle_increment
            global_angle = self.theta + angle
            cos_a = math.cos(global_angle)
            sin_a = math.sin(global_angle)

            dist = scan.range_max

            if cos_a > 1e-4:
                d = (self.room_half - scan_x) / cos_a
                if 0.0 < d < dist:
                    dist = d
            elif cos_a < -1e-4:
                d = (-self.room_half - scan_x) / cos_a
                if 0.0 < d < dist:
                    dist = d

            if sin_a > 1e-4:
                d = (self.room_half - scan_y) / sin_a
                if 0.0 < d < dist:
                    dist = d
            elif sin_a < -1e-4:
                d = (-self.room_half - scan_y) / sin_a
                if 0.0 < d < dist:
                    dist = d

            for ox, oy, radius, _ in self.obstacles:
                vx = ox - scan_x
                vy = oy - scan_y
                t_proj = vx * cos_a + vy * sin_a
                if t_proj > 0.0:
                    d_perp_sq = (vx * vx + vy * vy) - (t_proj * t_proj)
                    r_sq = radius * radius
                    if d_perp_sq < r_sq:
                        intersect_dist = t_proj - math.sqrt(max(0.0, r_sq - d_perp_sq))
                        if 0.0 < intersect_dist < dist:
                            dist = intersect_dist

            dist += random.gauss(0.0, 0.004)
            dist = max(scan.range_min, min(scan.range_max, dist))
            ranges.append(dist)
            intensities.append(max(10.0, min(255.0, 220.0 / (dist + 0.4))))

            deg = math.degrees(angle)
            if -30.0 <= deg <= 30.0:
                f_dists.append(dist)
            elif 30.0 < deg <= 90.0:
                l_dists.append(dist)
            elif -90.0 <= deg < -30.0:
                r_dists.append(dist)

        scan.ranges = ranges
        scan.intensities = intensities
        self.scan_pub.publish(scan)

        if f_dists:
            self.front_min = min(f_dists)
        if l_dists:
            self.left_min = min(l_dists)
        if r_dists:
            self.right_min = min(r_dists)

    def publish_costmap(self):
        msg = OccupancyGrid()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'odom'
        msg.info.resolution = self.res
        msg.info.width = self.grid_size
        msg.info.height = self.grid_size
        msg.info.origin.position.x = -5.0
        msg.info.origin.position.y = -5.0
        msg.info.origin.position.z = -0.01
        msg.info.origin.orientation.w = 1.0
        msg.data = self.costmap_data
        self.costmap_pub.publish(msg)

    def publish_paths(self):
        now = self.get_clock().now().to_msg()

        hist_msg = Path()
        hist_msg.header.stamp = now
        hist_msg.header.frame_id = 'odom'
        hist_msg.poses = self.history_poses
        self.history_path_pub.publish(hist_msg)

        local_msg = Path()
        local_msg.header.stamp = now
        local_msg.header.frame_id = 'odom'
        pred_poses = []
        sim_x, sim_y, sim_th = self.x, self.y, self.theta
        dt_p = 0.08
        for _ in range(25):
            sim_th += self.wz * dt_p
            sim_x += self.vx * math.cos(sim_th) * dt_p
            sim_y += self.vx * math.sin(sim_th) * dt_p
            ps = PoseStamped()
            ps.header.stamp = now
            ps.header.frame_id = 'odom'
            ps.pose.position.x = sim_x
            ps.pose.position.y = sim_y
            ps.pose.position.z = 0.03
            ps.pose.orientation = euler_to_quaternion(sim_th)
            pred_poses.append(ps)
        local_msg.poses = pred_poses
        self.local_path_pub.publish(local_msg)

        poly = PolygonStamped()
        poly.header.stamp = now
        poly.header.frame_id = 'base_footprint'
        pts = [Point32(x=0.0, y=0.0, z=0.02)]
        arc_radius = 0.60
        for a_deg in range(-35, 36, 5):
            rad = math.radians(a_deg)
            pts.append(Point32(
                x=float(arc_radius * math.cos(rad)),
                y=float(arc_radius * math.sin(rad)),
                z=0.02,
            ))
        poly.polygon.points = pts
        self.safety_poly_pub.publish(poly)

    def publish_hud(self):
        """Phát bảng thông số nổi 3D HUD bay trên đầu robot trong Gazebo Fortress (cả hội thoại + điều hướng)."""
        ma = MarkerArray()
        now = self.get_clock().now().to_msg()

        # Dòng 0: Trạng thái hội thoại trực tiếp từ Web Voice OS
        m0 = Marker()
        m0.header.stamp = now
        m0.header.frame_id = 'base_footprint'
        m0.ns = 'hud_text'
        m0.id = 2
        m0.type = Marker.TEXT_VIEW_FACING
        m0.action = Marker.ADD
        m0.pose.position.z = 0.58
        m0.scale.z = 0.075
        m0.color.r = 0.40
        m0.color.g = 0.78
        m0.color.b = 1.00
        m0.color.a = 1.0
        m0.text = self.hud_dialogue
        ma.markers.append(m0)

        # Dòng 1: Trạng thái & Quyết định thuật toán
        m1 = Marker()
        m1.header.stamp = now
        m1.header.frame_id = 'base_footprint'
        m1.ns = 'hud_text'
        m1.id = 0
        m1.type = Marker.TEXT_VIEW_FACING
        m1.action = Marker.ADD
        m1.pose.position.z = 0.46
        m1.scale.z = 0.08
        m1.color.r = self.nav_color[0]
        m1.color.g = self.nav_color[1]
        m1.color.b = self.nav_color[2]
        m1.color.a = 1.0
        m1.text = f"[DECISION]: {self.nav_state_str}"
        ma.markers.append(m1)

        # Dòng 2: Vận tốc & Khoảng cách 3 vùng Sector-Min
        m2 = Marker()
        m2.header.stamp = now
        m2.header.frame_id = 'base_footprint'
        m2.ns = 'hud_text'
        m2.id = 1
        m2.type = Marker.TEXT_VIEW_FACING
        m2.action = Marker.ADD
        m2.pose.position.z = 0.35
        m2.scale.z = 0.065
        m2.color.r = 0.95
        m2.color.g = 0.95
        m2.color.b = 0.95
        m2.color.a = 0.95
        m2.text = f"v={self.vx:.2f}m/s, w={self.wz:+.2f}r/s | F:{self.front_min:.2f}m L:{self.left_min:.2f}m R:{self.right_min:.2f}m"
        ma.markers.append(m2)

        self.hud_pub.publish(ma)

    def publish_markers(self):
        now = self.get_clock().now().to_msg()
        ma = MarkerArray()
        mid = 0

        # 4 Tường bao
        walls = [
            (0.0, self.room_half, self.room_half * 2, 0.2),
            (0.0, -self.room_half, self.room_half * 2, 0.2),
            (self.room_half, 0.0, 0.2, self.room_half * 2),
            (-self.room_half, 0.0, 0.2, self.room_half * 2),
        ]
        for wx, wy, sx, sy in walls:
            m = Marker()
            m.header.stamp = now
            m.header.frame_id = 'odom'
            m.ns = 'room_walls'
            m.id = mid
            mid += 1
            m.type = Marker.CUBE
            m.action = Marker.ADD
            m.pose.position.x = wx
            m.pose.position.y = wy
            m.pose.position.z = 0.6
            m.pose.orientation.w = 1.0
            m.scale.x = sx
            m.scale.y = sy
            m.scale.z = 1.2
            m.color.r = 0.35
            m.color.g = 0.42
            m.color.b = 0.50
            m.color.a = 0.55
            ma.markers.append(m)

        # 7 Vật cản 3D
        for ox, oy, r, kind in self.obstacles:
            m = Marker()
            m.header.stamp = now
            m.header.frame_id = 'odom'
            m.ns = 'obstacles_3d'
            m.id = mid
            mid += 1

            if kind == "crate":
                m.type = Marker.CUBE
                m.scale.x = r * 1.8
                m.scale.y = r * 1.8
                m.scale.z = 0.90
                m.pose.position.z = 0.45
                m.color.r = 0.85
                m.color.g = 0.55
                m.color.b = 0.20
            else:
                m.type = Marker.CYLINDER
                m.scale.x = r * 2.0
                m.scale.y = r * 2.0
                m.scale.z = 1.20
                m.pose.position.z = 0.60
                m.color.r = 1.00
                m.color.g = 0.30
                m.color.b = 0.05

            m.action = Marker.ADD
            m.pose.position.x = ox
            m.pose.position.y = oy
            m.pose.orientation.w = 1.0
            m.color.a = 0.92
            ma.markers.append(m)

        # 5 Điểm mốc khuôn viên HPC có nhãn 3D nổi trực quan
        active_id = self.active_goal["id"] if self.active_goal else None
        for lm in CAMPUS_ARENA_LANDMARKS:
            is_target = (active_id == lm["id"])
            pad = Marker()
            pad.header.stamp = now
            pad.header.frame_id = 'odom'
            pad.ns = 'campus_landmarks'
            pad.id = mid
            mid += 1
            pad.type = Marker.CYLINDER
            pad.action = Marker.ADD
            pad.pose.position.x = lm["x"]
            pad.pose.position.y = lm["y"]
            pad.pose.position.z = 0.04
            pad.pose.orientation.w = 1.0
            pad.scale.x = 0.72 if is_target else 0.55
            pad.scale.y = 0.72 if is_target else 0.55
            pad.scale.z = 0.08
            pad.color.r = 0.10 if is_target else 0.15
            pad.color.g = 0.85 if is_target else 0.45
            pad.color.b = 1.00 if is_target else 0.85
            pad.color.a = 0.95 if is_target else 0.70
            ma.markers.append(pad)

            lbl = Marker()
            lbl.header.stamp = now
            lbl.header.frame_id = 'odom'
            lbl.ns = 'campus_labels'
            lbl.id = mid
            mid += 1
            lbl.type = Marker.TEXT_VIEW_FACING
            lbl.action = Marker.ADD
            lbl.pose.position.x = lm["x"]
            lbl.pose.position.y = lm["y"]
            lbl.pose.position.z = 0.42
            lbl.scale.z = 0.14 if is_target else 0.11
            lbl.color.r = 0.25 if is_target else 0.88
            lbl.color.g = 0.95 if is_target else 0.92
            lbl.color.b = 1.00
            lbl.color.a = 1.0
            lbl.text = f"[TARGET] {lm['name']}" if is_target else lm["name"]
            ma.markers.append(lbl)

        self.marker_pub.publish(ma)

    def write_telemetry(self):
        """Ghi số liệu đo 3D thật (atomic JSON) để Web Voice OS đọc trực tiếp không giả lập."""
        goal_dist = None
        progress_pct = 0
        goal_name = None
        if self.active_goal is not None:
            goal_name = self.active_goal["name"]
            goal_dist = round(math.hypot(self.active_goal["x"] - self.x, self.active_goal["y"] - self.y), 2)
            init_d = max(0.25, float(self.active_goal.get("initial_dist", 1.0)))
            progress_pct = int(max(0, min(99, round((1.0 - goal_dist / init_d) * 100))))

        payload = {
            "ts": round(time.time(), 2),
            "x": round(self.x, 3),
            "y": round(self.y, 3),
            "theta_deg": round(math.degrees(self.theta), 1),
            "vx": round(self.vx, 3),
            "wz": round(self.wz, 3),
            "front_min": round(self.front_min, 2),
            "left_min": round(self.left_min, 2),
            "right_min": round(self.right_min, 2),
            "nav_state": self.nav_state_str,
            "estop_active": self.estop_active,
            "auto_patrol": self.auto_patrol,
            "active_goal": goal_name,
            "goal_dist_m": goal_dist,
            "progress_pct": progress_pct,
            "hud_dialogue": self.hud_dialogue,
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
    node = AdvancedSimWorld()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, Exception):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
