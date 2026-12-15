#!/usr/bin/env python3
"""
Mô-đun điều khiển tự hành tránh vật cản TurtleBot3 Waffle (tb3_avoid/obstacle_avoider.py).
Thuật toán phân vùng LiDAR 3 khu vực (Sector-Min): Trước (-30° -> +30°), Trái (+30° -> +90°), Phải (-90° -> -30°).
Được mô tả chi tiết tại Mục 2.6 và Phụ lục A.2 của Báo cáo Đồ án.
Sinh viên thực hiện: Nguyễn Văn Dịu (Lớp 2624CNT01) – GVHD: ThS. Hoàng Ngọc Hưng.
Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội (10/2026).
"""
import math
import time
from typing import Tuple

try:
    import rclpy
    from rclpy.node import Node as _RosNode
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from sensor_msgs.msg import LaserScan
    from std_msgs.msg import Bool
    HAS_RCLPY = True
except ImportError:
    HAS_RCLPY = False
    _RosNode = object
    qos_profile_sensor_data = None
    Bool = None

    class Twist:
        def __init__(self, linear_x: float = 0.0, angular_z: float = 0.0):
            class V:
                def __init__(self, x=0.0):
                    self.x = x
                    self.y = 0.0
                    self.z = 0.0

            class W:
                def __init__(self, z=0.0):
                    self.x = 0.0
                    self.y = 0.0
                    self.z = z

            self.linear = V(linear_x)
            self.angular = W(angular_z)

    class LaserScan:
        def __init__(self):
            self.ranges = []
            self.range_min = 0.12
            self.range_max = 3.50
            self.angle_min = -math.pi
            self.angle_increment = math.pi / 180.0


class _StandaloneParam:
    def __init__(self, val):
        self.value = val


class _StandaloneLogger:
    def info(self, s):
        print(f"[INFO] {s}")

    def warn(self, s):
        print(f"[WARN] {s}")

    def error(self, s):
        print(f"[ERROR] {s}")


class ObstacleAvoider(_RosNode):
    """
    Node ROS 2 điều khiển tránh vật cản tự hành cho robot TurtleBot3 Waffle.
    Sử dụng giải thuật Sector-Min 3 phân vùng với bộ lọc tia lỗi, chống dao động lái
    (hysteresis), tuân thủ E-Stop/Auto-Enable và cơ chế dừng an toàn Watchdog.
    """
    def __init__(self, use_ros: bool = None):
        if use_ros is None:
            self._ros_active = bool(HAS_RCLPY and rclpy.ok())
        else:
            self._ros_active = bool(use_ros and HAS_RCLPY and rclpy.ok())

        self._local_params = {}
        self._standalone_logger = _StandaloneLogger()

        if self._ros_active:
            super().__init__("obstacle_avoider")

        self.declare_parameter("front_angle_deg", 30.0)
        self.declare_parameter("safe_distance", 0.60)
        self.declare_parameter("stop_distance", 0.35)
        self.declare_parameter("linear_speed", 0.15)
        self.declare_parameter("angular_speed", 0.50)

        self.last_scan_time = time.monotonic()
        self.is_stopped = False
        self.estop_active = False
        self.auto_enabled = True
        self._last_turn_dir = 1.0  # +1 trái, -1 phải (chống rung lắc khi left ≈ right)

        if self._ros_active:
            self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
            self.scan_sub = self.create_subscription(
                LaserScan, "/scan", self.scan_callback, qos_profile_sensor_data
            )
            self.estop_sub = self.create_subscription(
                Bool, "/lumi/cmd/estop", self._on_estop, 10
            )
            self.auto_sub = self.create_subscription(
                Bool, "/tb3/auto_enable", self._on_auto_enable, 10
            )
            # Bộ định thời giám sát Watchdog (10 Hz = 0.1s)
            self.watchdog_timer = self.create_timer(0.1, self.watchdog_callback)
        else:
            self.cmd_pub = None
            self.scan_sub = None
            self.estop_sub = None
            self.auto_sub = None
            self.watchdog_timer = None

        self.get_logger().info("Node Python ObstacleAvoider (tb3_avoid) da khoi chay thanh cong!")

    def declare_parameter(self, name: str, value: float, *args, **kwargs):
        if self._ros_active:
            return super().declare_parameter(name, value, *args, **kwargs)
        self._local_params[name] = value
        return _StandaloneParam(value)

    def get_parameter(self, name: str):
        if self._ros_active:
            return super().get_parameter(name)
        return _StandaloneParam(self._local_params.get(name, 0.0))

    def get_logger(self):
        if self._ros_active:
            return super().get_logger()
        return self._standalone_logger

    def _on_estop(self, msg):
        self.estop_active = bool(msg.data)
        if self.estop_active:
            self.get_logger().warn("Nhận lệnh E-Stop -> Phanh dừng khẩn cấp tức thì!")
            self.stop_robot()
            self.is_stopped = True

    def _on_auto_enable(self, msg):
        self.auto_enabled = bool(msg.data)
        if not self.auto_enabled:
            self.stop_robot()

    def sector_min(self, msg, low: float, high: float, include_low: bool = True, include_high: bool = True) -> float:
        """
        Tính khoảng cách nhỏ nhất trong phân vùng góc quét [low, high] radian.
        - Chuẩn hóa góc về [-pi, +pi].
        - Tia +inf / > range_max là không gian trống (tính bằng range_max), KHÔNG coi là lỗi cảm biến.
        - Chỉ trả 0.0 (fail-safe) khi không có tia hợp lệ nào (toàn NaN, -inf hoặc < range_min).
        """
        ranges = getattr(msg, "ranges", []) or []
        try:
            range_min = float(getattr(msg, "range_min", 0.12))
            range_max = float(getattr(msg, "range_max", 3.50))
            angle_min = float(getattr(msg, "angle_min", -math.pi))
            angle_inc = float(getattr(msg, "angle_increment", math.pi / 180.0))
        except (TypeError, ValueError):
            return 0.0
        if not (math.isfinite(range_min) and math.isfinite(range_max) and math.isfinite(angle_min) and math.isfinite(angle_inc)):
            return 0.0
        if range_max <= range_min:
            return 0.0

        best = range_max
        valid_count = 0

        for i, raw_r in enumerate(ranges):
            if raw_r is None or isinstance(raw_r, bool):
                continue
            try:
                r = float(raw_r)
            except (TypeError, ValueError):
                continue
            angle = angle_min + i * angle_inc
            angle = math.atan2(math.sin(angle), math.cos(angle))
            in_low = (angle >= low) if include_low else (angle > low)
            in_high = (angle <= high) if include_high else (angle < high)
            if not (in_low and in_high):
                continue

            if math.isnan(r):
                continue
            if math.isinf(r):
                if r > 0:
                    # Tia +inf biểu thị hành lang hoàn toàn thông thoáng vượt tầm quét
                    valid_count += 1
                    best = min(best, range_max)
                continue
            if r < range_min:
                continue
            if r > range_max:
                valid_count += 1
                best = min(best, range_max)
                continue

            best = min(best, r)
            valid_count += 1

        return best if valid_count > 0 else 0.0

    def extract_sectors(self, msg, half_rad: float) -> Tuple[float, float, float]:
        """Quét một lượt 3 phân vùng rời nhau: Trước [-half, +half], Trái (+half, +pi/2], Phải [-pi/2, -half)."""
        front = self.sector_min(msg, -half_rad, half_rad, include_low=True, include_high=True)
        left = self.sector_min(msg, half_rad, math.pi / 2.0, include_low=False, include_high=True)
        right = self.sector_min(msg, -math.pi / 2.0, -half_rad, include_low=True, include_high=False)
        return front, left, right

    @staticmethod
    def _finite_or_default(val, default: float) -> float:
        if val is None or isinstance(val, bool):
            return default
        try:
            f = float(val)
        except (TypeError, ValueError):
            return default
        return f if math.isfinite(f) else default

    def compute_decision(self, front: float, left: float, right: float,
                          safe: float = 0.60, stop: float = 0.35,
                          v: float = 0.15, w: float = 0.50) -> Tuple[float, float, str]:
        """
        Hàm logic cốt lõi đưa ra quyết định vận tốc theo thuật toán Sector-Min (Mục 2.6):
        - Chống lỗi NaN/Inf/âm cho toàn bộ đầu vào cảm biến và tham số vận tốc.
        - Đảm bảo bất biến an toàn stop < safe.
        - Dải trễ chống rung lái (deadband 0.05m) khi left ≈ right.
        - front < stop hoặc front <= 0.0 hoặc front không hữu hạn: Dừng tiến (linear.x = 0), quay tại chỗ (angular.z = turn)
        - front < safe: Giảm 50% vận tốc tiến (linear.x = 0.5 * v) và bẻ lái (angular.z = turn)
        - front >= safe: Tiến thẳng an toàn (linear.x = v, angular.z = 0.0)
        """
        safe_v = max(0.20, min(2.50, self._finite_or_default(safe, 0.60)))
        stop_v = max(0.10, min(self._finite_or_default(stop, 0.35), max(0.10, safe_v - 0.05)))
        lin_v = max(0.0, min(0.60, self._finite_or_default(v, 0.15)))
        ang_w = max(0.0, min(2.00, abs(self._finite_or_default(w, 0.50))))

        left_v = self._finite_or_default(left, 0.0)
        right_v = self._finite_or_default(right, 0.0)
        if (left_v - right_v) > 0.05:
            self._last_turn_dir = 1.0
        elif (right_v - left_v) > 0.05:
            self._last_turn_dir = -1.0
        turn = ang_w * self._last_turn_dir

        front_f = None if (front is None or isinstance(front, bool)) else self._finite_or_default(front, -1.0)
        if front_f is None or front_f < stop_v or front_f <= 0.0:
            return 0.0, turn, "STOP_AND_SPIN"
        elif front_f < safe_v:
            return 0.5 * lin_v, turn, "DECEL_AND_AVOID"
        else:
            return lin_v, 0.0, "FORWARD_SAFE"

    def scan_callback(self, msg):
        """Hàm callback xử lý dữ liệu LaserScan từ topic /scan."""
        self.last_scan_time = time.monotonic()
        if self.estop_active:
            self.stop_robot()
            return
        if not self.auto_enabled:
            return

        self.is_stopped = False

        half = math.radians(float(self.get_parameter("front_angle_deg").value))
        safe = float(self.get_parameter("safe_distance").value)
        stop = float(self.get_parameter("stop_distance").value)
        v = float(self.get_parameter("linear_speed").value)
        w = float(self.get_parameter("angular_speed").value)

        # Phân vùng 3 khu vực không chồng lấn biên: Trước, Trái, Phải
        front, left, right = self.extract_sectors(msg, half)
        vx, wz, _ = self.compute_decision(front, left, right, safe, stop, v, w)

        cmd = Twist()
        cmd.linear.x = vx
        cmd.angular.z = wz
        if self.cmd_pub:
            self.cmd_pub.publish(cmd)

    def watchdog_callback(self):
        """Cơ chế giám sát an toàn (Mục 2.9.1): nếu mất /scan quá 1.0s, tự động dừng xe."""
        if self.estop_active or not self.auto_enabled:
            return
        if time.monotonic() - self.last_scan_time > 1.0 and not self.is_stopped:
            self.get_logger().warn("Mất tín hiệu /scan quá 1.0s! Kích hoạt phanh an toàn dừng xe.")
            self.stop_robot()
            self.is_stopped = True

    def stop_robot(self):
        """Phát bản tin Twist(0, 0) dừng xe hoàn toàn."""
        cmd = Twist()
        cmd.linear.x = 0.0
        cmd.angular.z = 0.0
        if self.cmd_pub:
            try:
                self.cmd_pub.publish(cmd)
            except Exception:
                pass


def main(args=None):
    if not HAS_RCLPY:
        print("[ObstacleAvoider] rclpy không khả dụng trong môi trường Python hiện tại.")
        print("Đang chạy kiểm tra cấu trúc node độc lập...")
        node = ObstacleAvoider(use_ros=False)
        vx, wz, action = node.compute_decision(1.2, 1.5, 1.4)
        print(f"Kiểm thử: front=1.2m -> {action}, linear.x={vx}, angular.z={wz}")
        return

    rclpy.init(args=args)
    node = None
    try:
        node = ObstacleAvoider(use_ros=True)
        rclpy.spin(node)
    except (KeyboardInterrupt, Exception):
        pass
    finally:
        if node is not None:
            node.stop_robot()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
