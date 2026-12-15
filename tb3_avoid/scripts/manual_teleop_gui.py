#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BẢNG ĐIỀU KHIỂN ROBOT DI CHUYỂN THỦ CÔNG & QUAN SÁT 3D (MANUAL TELEOP GUI)
Sinh viên thực hiện: Nguyễn Văn Dịu (Lớp 2624CNT01) - GVHD: ThS. Hoàng Ngọc Hưng
Trường Cao đẳng Công nghệ Bách khoa Hà Nội (10/2026)
"""

import sys
import math
import threading
import time
import tkinter as tk
from tkinter import ttk, font

try:
    import rclpy
    from rclpy.node import Node as _RosNode
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from sensor_msgs.msg import LaserScan
    HAS_ROS2 = True
except ImportError:
    HAS_ROS2 = False
    _RosNode = object
    qos_profile_sensor_data = None
    Twist = None
    LaserScan = None


def compute_front_left_right_sectors(msg, half_deg: float = 30.0):
    """Tính khoảng cách nhỏ nhất 3 phân vùng (Trước/Trái/Phải) bằng góc lượng giác chuẩn [-pi, pi]."""
    ranges = getattr(msg, 'ranges', [])
    range_min = float(getattr(msg, 'range_min', 0.12))
    range_max = float(getattr(msg, 'range_max', 3.50))
    angle_min = float(getattr(msg, 'angle_min', -math.pi))
    angle_inc = float(getattr(msg, 'angle_increment', math.pi / 180.0))
    half = math.radians(half_deg)

    front, left, right = range_max, range_max, range_max
    f_cnt = l_cnt = r_cnt = 0
    for i, r in enumerate(ranges):
        if math.isnan(r) or r < range_min:
            continue
        if math.isinf(r):
            if r < 0:
                continue
            r_eff = range_max
        else:
            r_eff = min(r, range_max)
        ang = math.atan2(math.sin(angle_min + i * angle_inc), math.cos(angle_min + i * angle_inc))
        if -half <= ang <= half:
            front = min(front, r_eff)
            f_cnt += 1
        elif half < ang <= math.pi / 2.0:
            left = min(left, r_eff)
            l_cnt += 1
        elif -math.pi / 2.0 <= ang < -half:
            right = min(right, r_eff)
            r_cnt += 1

    return (
        front if f_cnt > 0 else 0.0,
        left if l_cnt > 0 else 0.0,
        right if r_cnt > 0 else 0.0,
    )


class TeleopNode(_RosNode):
    def __init__(self, use_ros: bool = None):
        self._lock = threading.Lock()
        self.vx = 0.0
        self.wz = 0.0
        self.front_dist = 2.0
        self.left_dist = 2.0
        self.right_dist = 2.0
        self.auto_mode = False
        self.cmd_pub = None
        self.scan_sub = None
        self.timer = None

        if use_ros is None:
            self._ros_active = bool(HAS_ROS2 and rclpy.ok())
        else:
            self._ros_active = bool(use_ros and HAS_ROS2 and rclpy.ok())

        if self._ros_active:
            super().__init__('manual_teleop_gui_node')
            self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
            self.scan_sub = self.create_subscription(LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data)
            # Publish timer ở tần số 15 Hz
            self.timer = self.create_timer(0.067, self.publish_loop)

    def scan_cb(self, msg):
        f_d, l_d, r_d = compute_front_left_right_sectors(msg, half_deg=30.0)
        with self._lock:
            self.front_dist = f_d
            self.left_dist = l_d
            self.right_dist = r_d

    def publish_loop(self):
        with self._lock:
            if self.auto_mode:
                turn_sign = 1.0 if self.left_dist >= self.right_dist else -1.0
                if self.front_dist < 0.45:
                    self.vx, self.wz = 0.0, 0.65 * turn_sign
                elif self.front_dist < 0.70:
                    self.vx, self.wz = 0.08, 0.50 * turn_sign
                else:
                    self.vx, self.wz = 0.18, 0.0
            vx_out = float(self.vx)
            wz_out = float(self.wz)

        if self.cmd_pub is not None and Twist is not None:
            msg = Twist()
            msg.linear.x = vx_out
            msg.angular.z = wz_out
            try:
                self.cmd_pub.publish(msg)
            except Exception:
                pass

    def set_vel(self, vx: float, wz: float):
        with self._lock:
            self.vx = float(vx)
            self.wz = float(wz)

    def publish_stop_now(self):
        self.set_vel(0.0, 0.0)
        if self.cmd_pub is not None and Twist is not None:
            msg = Twist()
            msg.linear.x = 0.0
            msg.angular.z = 0.0
            try:
                self.cmd_pub.publish(msg)
            except Exception:
                pass


class ManualTeleopApp:
    def __init__(self, root, node: TeleopNode):
        self.root = root
        self.node = node
        
        self.linear_speed = 0.20   # m/s
        self.angular_speed = 0.70  # rad/s
        self.estop = False
        self.current_state = "ĐANG DỪNG"

        self.root.title("🎮 ĐIỀU KHIỂN ROBOT QUA LẠI & QUAN SÁT 3D (LUMI / TURTLEBOT3)")
        self.root.geometry("520x680+50+80")
        self.root.configure(bg="#0F172A")
        self.root.resizable(False, False)

        self._build_ui()
        self._bind_keys()
        self._update_telemetry()

    def _build_ui(self):
        # Tiêu đề
        header = tk.Frame(self.root, bg="#1E293B", pady=12)
        header.pack(fill="x")
        
        tk.Label(
            header, text="🎮 BẢNG ĐIỀU KHIỂN DI CHUYỂN ROBOT",
            font=("Segoe UI", 13, "bold"), fg="#38BDF8", bg="#1E293B"
        ).pack()
        tk.Label(
            header, text="Quan sát chuyển động thực tế trong cửa sổ 3D Gazebo Fortress song song",
            font=("Segoe UI", 9), fg="#94A3B8", bg="#1E293B"
        ).pack(pady=(2, 0))

        # Khung trạng thái tức thời
        status_card = tk.Frame(self.root, bg="#1E293B", padx=16, pady=10)
        status_card.pack(fill="x", padx=14, pady=12)

        self.lbl_status = tk.Label(
            status_card, text="TRẠNG THÁI: ĐANG DỪNG",
            font=("Segoe UI", 11, "bold"), fg="#10B981", bg="#1E293B"
        )
        self.lbl_status.pack(anchor="w")

        info_frame = tk.Frame(status_card, bg="#1E293B")
        info_frame.pack(fill="x", pady=(6, 0))

        self.lbl_speed = tk.Label(
            info_frame, text="Vận tốc: 0.00 m/s  |  Góc quay: 0.00 rad/s",
            font=("Segoe UI", 9), fg="#CBD5E1", bg="#1E293B"
        )
        self.lbl_speed.pack(side="left")

        self.lbl_lidar = tk.Label(
            info_frame, text="Vật cản trước: 2.00 m",
            font=("Segoe UI", 9, "bold"), fg="#F59E0B", bg="#1E293B"
        )
        self.lbl_lidar.pack(side="right")

        # CỤM NÚT BẤM ĐIỀU KHIỂN DI CHUYỂN D-PAD
        dpad_frame = tk.LabelFrame(
            self.root, text=" CỤM PHÍM ĐIỀU KHIỂN QUA LẠI (D-PAD / WASD) ",
            font=("Segoe UI", 10, "bold"), fg="#93C5FD", bg="#0F172A", padx=10, pady=10
        )
        dpad_frame.pack(padx=14, pady=6, fill="x")

        # Hàng 1: Nút TIẾN
        r1 = tk.Frame(dpad_frame, bg="#0F172A")
        r1.pack(pady=4)
        btn_fwd = tk.Button(
            r1, text="⬆️ TIẾN THẲNG (W / ↑)", width=22, height=2,
            font=("Segoe UI", 10, "bold"), bg="#2563EB", fg="#FFFFFF",
            activebackground="#1D4ED8", activeforeground="#FFFFFF",
            relief="raised", bd=3,
            command=self.cmd_forward
        )
        btn_fwd.pack()

        # Hàng 2: QUAY TRÁI - DỪNG - QUAY PHẢI
        r2 = tk.Frame(dpad_frame, bg="#0F172A")
        r2.pack(pady=4)
        btn_left = tk.Button(
            r2, text="⬅️ RẼ TRÁI (A / ←)", width=13, height=2,
            font=("Segoe UI", 9, "bold"), bg="#334155", fg="#F8FAFC",
            activebackground="#475569", activeforeground="#FFFFFF",
            relief="raised", bd=3,
            command=self.cmd_left
        )
        btn_left.pack(side="left", padx=4)

        btn_stop = tk.Button(
            r2, text="⏹️ DỪNG (S / Space)", width=13, height=2,
            font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="#FFFFFF",
            activebackground="#B91C1C", activeforeground="#FFFFFF",
            relief="raised", bd=3,
            command=self.cmd_stop
        )
        btn_stop.pack(side="left", padx=4)

        btn_right = tk.Button(
            r2, text="➡️ RẼ PHẢI (D / →)", width=13, height=2,
            font=("Segoe UI", 9, "bold"), bg="#334155", fg="#F8FAFC",
            activebackground="#475569", activeforeground="#FFFFFF",
            relief="raised", bd=3,
            command=self.cmd_right
        )
        btn_right.pack(side="left", padx=4)

        # Hàng 3: Nút LÙI
        r3 = tk.Frame(dpad_frame, bg="#0F172A")
        r3.pack(pady=4)
        btn_back = tk.Button(
            r3, text="⬇️ LÙI LẠI (X / ↓)", width=22, height=2,
            font=("Segoe UI", 10, "bold"), bg="#2563EB", fg="#FFFFFF",
            activebackground="#1D4ED8", activeforeground="#FFFFFF",
            relief="raised", bd=3,
            command=self.cmd_backward
        )
        btn_back.pack()

        # THANH TRƯỢT ĐIỀU CHỈNH TỐC ĐỘ
        speed_frame = tk.Frame(self.root, bg="#1E293B", padx=16, pady=8)
        speed_frame.pack(fill="x", padx=14, pady=8)

        tk.Label(
            speed_frame, text="Tốc độ di chuyển (Linear Speed):",
            font=("Segoe UI", 9), fg="#94A3B8", bg="#1E293B"
        ).pack(anchor="w")

        self.scale_speed = tk.Scale(
            speed_frame, from_=0.05, to=0.40, resolution=0.05, orient="horizontal",
            font=("Segoe UI", 8), fg="#38BDF8", bg="#1E293B", highlightthickness=0,
            command=self._on_speed_change
        )
        self.scale_speed.set(self.linear_speed)
        self.scale_speed.pack(fill="x", pady=(2, 6))

        # CÁC CHỨC NĂNG CHUYÊN SÂU
        bottom_frame = tk.Frame(self.root, bg="#0F172A")
        bottom_frame.pack(fill="x", padx=14, pady=6)

        self.btn_auto = tk.Button(
            bottom_frame, text="🤖 CHUYỂN SANG CHẾ ĐỘ TỰ HÀNH NÉ VẬT CẢN",
            font=("Segoe UI", 9, "bold"), bg="#4F46E5", fg="#FFFFFF",
            height=2, command=self.toggle_auto
        )
        self.btn_auto.pack(fill="x", pady=2)

        self.btn_estop = tk.Button(
            bottom_frame, text="🛑 PHANH DỪNG KHẨN CẤP (EMERGENCY STOP)",
            font=("Segoe UI", 10, "bold"), bg="#991B1B", fg="#FFFFFF",
            height=2, command=self.trigger_estop
        )
        self.btn_estop.pack(fill="x", pady=4)

        # Chú thích phím tắt
        tip_lbl = tk.Label(
            self.root,
            text="💡 Mẹo: Dùng phím W / S / A / D / X hoặc phím Mũi tên trên bàn phím để lái trực tiếp!",
            font=("Segoe UI", 8, "italic"), fg="#64748B", bg="#0F172A"
        )
        tip_lbl.pack(pady=(4, 0))

    def _bind_keys(self):
        self.root.bind('<w>', lambda e: self.cmd_forward())
        self.root.bind('<W>', lambda e: self.cmd_forward())
        self.root.bind('<Up>', lambda e: self.cmd_forward())

        self.root.bind('<s>', lambda e: self.cmd_stop())
        self.root.bind('<S>', lambda e: self.cmd_stop())
        self.root.bind('<space>', lambda e: self.cmd_stop())

        self.root.bind('<x>', lambda e: self.cmd_backward())
        self.root.bind('<X>', lambda e: self.cmd_backward())
        self.root.bind('<Down>', lambda e: self.cmd_backward())

        self.root.bind('<a>', lambda e: self.cmd_left())
        self.root.bind('<A>', lambda e: self.cmd_left())
        self.root.bind('<Left>', lambda e: self.cmd_left())

        self.root.bind('<d>', lambda e: self.cmd_right())
        self.root.bind('<D>', lambda e: self.cmd_right())
        self.root.bind('<Right>', lambda e: self.cmd_right())

    def _on_speed_change(self, val):
        self.linear_speed = float(val)

    def cmd_forward(self):
        if self.estop: return
        self.node.set_vel(self.linear_speed, 0.0)
        self._set_state(f"ĐANG TIẾN THẲNG ({self.linear_speed:.2f} m/s)", "#38BDF8")

    def cmd_backward(self):
        if self.estop: return
        self.node.set_vel(-self.linear_speed, 0.0)
        self._set_state(f"ĐANG LÙI LẠI (-{self.linear_speed:.2f} m/s)", "#F59E0B")

    def cmd_left(self):
        if self.estop: return
        self.node.set_vel(0.05, self.angular_speed)
        self._set_state(f"ĐANG BẺ CUA TRÁI (+{self.angular_speed:.2f} rad/s)", "#A855F7")

    def cmd_right(self):
        if self.estop: return
        self.node.set_vel(0.05, -self.angular_speed)
        self._set_state(f"ĐANG BẺ CUA PHẢI (-{self.angular_speed:.2f} rad/s)", "#A855F7")

    def cmd_stop(self):
        if self.node.auto_mode:
            self.node.auto_mode = False
            self.btn_auto.configure(text="🤖 CHUYỂN SANG CHẾ ĐỘ TỰ HÀNH NÉ VẬT CẢN", bg="#4F46E5")
        self.node.publish_stop_now()
        self._set_state("ĐÃ DỪNG LẠI", "#10B981")

    def trigger_estop(self):
        self.estop = not self.estop
        if self.estop:
            self.node.set_vel(0.0, 0.0)
            self.node.auto_mode = False
            self.btn_auto.configure(text="🤖 CHUYỂN SANG CHẾ ĐỘ TỰ HÀNH NÉ VẬT CẢN", bg="#4F46E5")
            self.btn_estop.configure(text="🟢 MỞ KHÓA E-STOP (UNLOCK)", bg="#059669")
            self._set_state("🛑 ĐÃ KHÓA DỪNG KHẨN CẤP (E-STOP)", "#EF4444")
        else:
            self.btn_estop.configure(text="🛑 PHANH DỪNG KHẨN CẤP (EMERGENCY STOP)", bg="#991B1B")
            self._set_state("ĐÃ DỪNG LẠI (SẴN SÀNG)", "#10B981")

    def toggle_auto(self):
        if self.estop: return
        self.node.auto_mode = not self.node.auto_mode
        if self.node.auto_mode:
            self.btn_auto.configure(text="🎮 ĐANG TỰ HÀNH (BẤM ĐỂ VỀ LÁI THỦ CÔNG)", bg="#16A34A")
            self._set_state("ĐANG TỰ HÀNH NÉ VẬT CẢN 3D (SECTOR-MIN)", "#10B981")
        else:
            self.cmd_stop()
            self.btn_auto.configure(text="🤖 CHUYỂN SANG CHẾ ĐỘ TỰ HÀNH NÉ VẬT CẢN", bg="#4F46E5")

    def _set_state(self, txt, color):
        self.current_state = txt
        self.lbl_status.configure(text=f"TRẠNG THÁI: {txt}", fg=color)

    def _update_telemetry(self):
        vx = self.node.vx
        wz = self.node.wz
        dist = self.node.front_dist
        self.lbl_speed.configure(text=f"Vận tốc: {vx:+.2f} m/s  |  Góc quay: {wz:+.2f} rad/s")
        self.lbl_lidar.configure(text=f"Vật cản trước: {dist:.2f} m")
        self.root.after(100, self._update_telemetry)


def main():
    if HAS_ROS2:
        rclpy.init()
        node = TeleopNode(use_ros=True)
        # Chạy rclpy spin trong luồng nền
        spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
        spin_thread.start()
    else:
        node = TeleopNode(use_ros=False)
        print("[WARN] ROS 2 chưa được nạp, chạy ở chế độ giao diện độc lập (Standalone).")

    root = tk.Tk()
    app = ManualTeleopApp(root, node)
    try:
        root.mainloop()
    finally:
        node.publish_stop_now()
        if HAS_ROS2 and getattr(node, '_ros_active', False):
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()

if __name__ == '__main__':
    main()

