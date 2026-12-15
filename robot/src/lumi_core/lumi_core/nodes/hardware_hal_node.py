"""hardware_hal_node: ROS 2 Hardware Abstraction Layer (HAL) cho Robot LUMI vat ly.

Nhiem vu:
- Doc so do chan tu config/hardware_pins.yaml (Servo Pan GPIO 12, Tilt GPIO 13, LED GPIO 23/24/25, INA219 I2C 0x40).
- Chuyen doi lenh cap cao (/lumi/cmd/move, /robot/nav_goal, /lumi/cmd/estop, /lumi/cmd/servo)
  sang chuan cong nghiep ROS 2:
    * /cmd_vel (geometry_msgs/msg/Twist) co khoa E-STOP & Watchdog 600ms tu dong dung xe khi mat mang.
    * /goal_pose (geometry_msgs/msg/PoseStamped) cho Nav2 stack.
    * /battery_state (sensor_msgs/msg/BatteryState) tu cam bien INA219 that (khong bao gio gia lap pin).
    * /lumi/hardware_status (std_msgs/msg/String JSON) bao cao trang thai GPIO/I2C/CPU temp trung thuc.
"""
from __future__ import annotations

import json
import math
import os
import platform
import time
from typing import Any, Dict, Optional, Tuple

try:
    import yaml as _yaml
except ImportError:
    _yaml = None

try:
    import rclpy
    from rclpy.node import Node as _RclpyNode
    from std_msgs.msg import Bool as _RosBool
    from std_msgs.msg import String as _RosString
    from geometry_msgs.msg import PoseStamped as _RosPoseStamped
    from geometry_msgs.msg import Twist as _RosTwist
    from sensor_msgs.msg import BatteryState as _RosBatteryState
    _ROS2_AVAILABLE = True
except ImportError:
    rclpy = None
    _RclpyNode = object
    _RosBool = None
    _RosString = None
    _RosPoseStamped = None
    _RosTwist = None
    _RosBatteryState = None
    _ROS2_AVAILABLE = False


DEFAULT_PIN_CONFIG: Dict[str, Any] = {
    "pan_gpio": 12,
    "pan_pwm_hz": 50,
    "pan_min_deg": 0.0,
    "pan_max_deg": 180.0,
    "pan_neutral_deg": 90.0,
    "tilt_gpio": 13,
    "tilt_pwm_hz": 50,
    "tilt_min_deg": 45.0,
    "tilt_max_deg": 135.0,
    "tilt_neutral_deg": 90.0,
    "network_led_gpio": 23,
    "ros_active_led_gpio": 24,
    "speech_active_led_gpio": 25,
    "i2c_bus": 1,
    "ina219_address": 0x40,
    "max_voltage_v": 12.6,
    "min_voltage_v": 9.9,
    "warning_temp_c": 68.0,
    "critical_temp_c": 82.0,
}

ACTION_VELOCITY_MAP: Dict[str, Tuple[float, float]] = {
    "forward": (0.18, 0.0),
    "backward": (-0.15, 0.0),
    "left": (0.0, 0.55),
    "right": (0.0, -0.55),
    "stop": (0.0, 0.0),
}


def _parse_int_or_hex(val: Any, default: int) -> int:
    try:
        if isinstance(val, int):
            return val
        s = str(val).strip().strip('"').strip("'")
        return int(s, 0)
    except (ValueError, TypeError):
        return default


def _parse_float(val: Any, default: float) -> float:
    try:
        f = float(val)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def load_hardware_pins(yaml_path: Optional[str] = None) -> Dict[str, Any]:
    """Doc cau hinh chan tu config/hardware_pins.yaml (an toan ngay ca khi khong co PyYAML)."""
    cfg = dict(DEFAULT_PIN_CONFIG)
    candidates = []
    if yaml_path:
        candidates.append(yaml_path)
    here = os.path.dirname(os.path.abspath(__file__))
    candidates.extend([
        os.path.abspath(os.path.join(here, "..", "..", "..", "..", "..", "config", "hardware_pins.yaml")),
        os.path.abspath(os.path.join(os.getcwd(), "config", "hardware_pins.yaml")),
    ])
    resolved = next((p for p in candidates if p and os.path.isfile(p)), None)
    if not resolved:
        cfg["config_path"] = None
        return cfg

    cfg["config_path"] = resolved
    if _yaml is not None:
        try:
            with open(resolved, "r", encoding="utf-8") as fh:
                data = _yaml.safe_load(fh) or {}
            if isinstance(data, dict):
                act = data.get("actuators") or {}
                pan = act.get("head_pan_servo") or {}
                tilt = act.get("head_tilt_servo") or {}
                leds = data.get("status_indicators") or {}
                pwr = data.get("power_telemetry") or {}
                cfg["pan_gpio"] = _parse_int_or_hex(pan.get("gpio_bcm"), cfg["pan_gpio"])
                cfg["pan_pwm_hz"] = _parse_int_or_hex(pan.get("pwm_freq_hz"), cfg["pan_pwm_hz"])
                cfg["pan_min_deg"] = _parse_float(pan.get("min_angle_deg"), cfg["pan_min_deg"])
                cfg["pan_max_deg"] = _parse_float(pan.get("max_angle_deg"), cfg["pan_max_deg"])
                cfg["pan_neutral_deg"] = _parse_float(pan.get("neutral_deg"), cfg["pan_neutral_deg"])
                cfg["tilt_gpio"] = _parse_int_or_hex(tilt.get("gpio_bcm"), cfg["tilt_gpio"])
                cfg["tilt_pwm_hz"] = _parse_int_or_hex(tilt.get("pwm_freq_hz"), cfg["tilt_pwm_hz"])
                cfg["tilt_min_deg"] = _parse_float(tilt.get("min_angle_deg"), cfg["tilt_min_deg"])
                cfg["tilt_max_deg"] = _parse_float(tilt.get("max_angle_deg"), cfg["tilt_max_deg"])
                cfg["tilt_neutral_deg"] = _parse_float(tilt.get("neutral_deg"), cfg["tilt_neutral_deg"])
                cfg["network_led_gpio"] = _parse_int_or_hex(leds.get("network_led_gpio"), cfg["network_led_gpio"])
                cfg["ros_active_led_gpio"] = _parse_int_or_hex(leds.get("ros_active_led_gpio"), cfg["ros_active_led_gpio"])
                cfg["speech_active_led_gpio"] = _parse_int_or_hex(leds.get("speech_active_led_gpio"), cfg["speech_active_led_gpio"])
                cfg["i2c_bus"] = _parse_int_or_hex(pwr.get("i2c_bus"), cfg["i2c_bus"])
                cfg["ina219_address"] = _parse_int_or_hex(pwr.get("ina219_address"), cfg["ina219_address"])
                cfg["max_voltage_v"] = _parse_float(pwr.get("max_voltage_v"), cfg["max_voltage_v"])
                cfg["warning_temp_c"] = _parse_float(pwr.get("warning_temp_c"), cfg["warning_temp_c"])
                cfg["critical_temp_c"] = _parse_float(pwr.get("critical_temp_c"), cfg["critical_temp_c"])
                return cfg
        except Exception:
            pass

    # Fallback stdlib parser (khi khong cai PyYAML)
    try:
        section = ""
        with open(resolved, "r", encoding="utf-8") as fh:
            for raw_line in fh:
                line = raw_line.split("#", 1)[0].rstrip()
                if not line.strip():
                    continue
                stripped = line.strip()
                if stripped.endswith(":"):
                    key = stripped[:-1].strip()
                    if key in ("head_pan_servo", "head_tilt_servo", "status_indicators", "power_telemetry"):
                        section = key
                    continue
                if ":" not in stripped:
                    continue
                k, v = [part.strip() for part in stripped.split(":", 1)]
                if section == "head_pan_servo":
                    if k == "gpio_bcm":
                        cfg["pan_gpio"] = _parse_int_or_hex(v, cfg["pan_gpio"])
                    elif k == "min_angle_deg":
                        cfg["pan_min_deg"] = _parse_float(v, cfg["pan_min_deg"])
                    elif k == "max_angle_deg":
                        cfg["pan_max_deg"] = _parse_float(v, cfg["pan_max_deg"])
                elif section == "head_tilt_servo":
                    if k == "gpio_bcm":
                        cfg["tilt_gpio"] = _parse_int_or_hex(v, cfg["tilt_gpio"])
                    elif k == "min_angle_deg":
                        cfg["tilt_min_deg"] = _parse_float(v, cfg["tilt_min_deg"])
                    elif k == "max_angle_deg":
                        cfg["tilt_max_deg"] = _parse_float(v, cfg["tilt_max_deg"])
                elif section == "status_indicators":
                    if k in ("network_led_gpio", "ros_active_led_gpio", "speech_active_led_gpio"):
                        cfg[k] = _parse_int_or_hex(v, cfg[k])
                elif section == "power_telemetry":
                    if k == "i2c_bus":
                        cfg["i2c_bus"] = _parse_int_or_hex(v, cfg["i2c_bus"])
                    elif k == "ina219_address":
                        cfg["ina219_address"] = _parse_int_or_hex(v, cfg["ina219_address"])
                    elif k in ("max_voltage_v", "warning_temp_c", "critical_temp_c"):
                        cfg[k] = _parse_float(v, cfg[k])
    except OSError:
        pass
    return cfg


def read_linux_cpu_temp_c() -> Optional[float]:
    """Doc nhiet do CPU that tu kernel Linux (/sys/class/thermal/thermal_zone0/temp)."""
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r", encoding="utf-8") as fh:
            return round(int(fh.read().strip()) / 1000.0, 1)
    except (OSError, ValueError):
        return None


class LinuxHardwareBackend:
    """Bo dieu khien phan cung Linux that (GPIO PWM Servo + LED + INA219 I2C).

    Tu dong phat hien kha nang cua board (Raspberry Pi / Jetson / PC Linux).
    Khong bao gio crash neu chay tren may tinh khong co GPIO/I2C va khong bao gio gia lap du lieu.
    """

    def __init__(self, pin_config: Dict[str, Any]) -> None:
        self.pins = dict(pin_config)
        self.gpio_driver = "unavailable"
        self.i2c_driver = "unavailable"
        self._gpio = None
        self._pwm_pan = None
        self._pwm_tilt = None
        self._i2c_bus = None
        self._probe_hardware()

    def _probe_hardware(self) -> None:
        # 1. Probe GPIO (RPi.GPIO) khi ton tai /dev/gpiomem hoac /dev/gpiochip0
        if os.path.exists("/dev/gpiomem") or os.path.exists("/dev/gpiochip0"):
            try:
                import RPi.GPIO as GPIO  # type: ignore
                GPIO.setwarnings(False)
                GPIO.setmode(GPIO.BCM)
                for led_key in ("network_led_gpio", "ros_active_led_gpio", "speech_active_led_gpio"):
                    GPIO.setup(int(self.pins[led_key]), GPIO.OUT, initial=GPIO.LOW)
                GPIO.setup(int(self.pins["pan_gpio"]), GPIO.OUT)
                GPIO.setup(int(self.pins["tilt_gpio"]), GPIO.OUT)
                self._pwm_pan = GPIO.PWM(int(self.pins["pan_gpio"]), int(self.pins["pan_pwm_hz"]))
                self._pwm_tilt = GPIO.PWM(int(self.pins["tilt_gpio"]), int(self.pins["tilt_pwm_hz"]))
                self._pwm_pan.start(0)
                self._pwm_tilt.start(0)
                GPIO.output(int(self.pins["ros_active_led_gpio"]), GPIO.HIGH)
                self._gpio = GPIO
                self.gpio_driver = "RPi.GPIO"
            except Exception:
                self.gpio_driver = "ros2_only"
        else:
            self.gpio_driver = "ros2_only"

        # 2. Probe I2C INA219 qua smbus2
        bus_num = int(self.pins.get("i2c_bus", 1))
        if os.path.exists(f"/dev/i2c-{bus_num}"):
            try:
                import smbus2  # type: ignore
                self._i2c_bus = smbus2.SMBus(bus_num)
                self.i2c_driver = f"smbus2:/dev/i2c-{bus_num}"
            except Exception:
                self.i2c_driver = "unavailable"

    def write_servo_pwm(self, pan_duty: float, tilt_duty: float) -> bool:
        if self._pwm_pan is None or self._pwm_tilt is None:
            return False
        try:
            self._pwm_pan.ChangeDutyCycle(pan_duty)
            self._pwm_tilt.ChangeDutyCycle(tilt_duty)
            return True
        except Exception:
            return False

    def set_led(self, led_name: str, state: bool) -> bool:
        if self._gpio is None:
            return False
        pin = self.pins.get(led_name)
        if pin is None:
            return False
        try:
            self._gpio.output(int(pin), self._gpio.HIGH if state else self._gpio.LOW)
            return True
        except Exception:
            return False

    def read_ina219_battery(self) -> Optional[Dict[str, float]]:
        """Doc dien ap bus (reg 0x02) tu INA219 that; tra ve None neu khong co cam bien."""
        if self._i2c_bus is None:
            return None
        try:
            addr = int(self.pins.get("ina219_address", 0x40))
            raw = self._i2c_bus.read_word_data(addr, 0x02)
            # INA219 big-endian -> swap bytes
            swapped = ((raw & 0xFF) << 8) | (raw >> 8)
            voltage_v = round(((swapped >> 3) * 4) / 1000.0, 3)
            vmax = float(self.pins.get("max_voltage_v", 12.6))
            vmin = float(self.pins.get("min_voltage_v", 9.9))
            pct = max(0.0, min(100.0, ((voltage_v - vmin) / max(0.1, vmax - vmin)) * 100.0))
            return {"voltage_v": voltage_v, "percentage": round(pct, 1)}
        except Exception:
            return None

    def close(self) -> None:
        try:
            if self._pwm_pan is not None:
                self._pwm_pan.stop()
            if self._pwm_tilt is not None:
                self._pwm_tilt.stop()
            if self._gpio is not None:
                self._gpio.cleanup()
        except Exception:
            pass
        try:
            if self._i2c_bus is not None:
                self._i2c_bus.close()
        except Exception:
            pass


class HardwareHALCore:
    """Loi tinh toan an toan & dieu khien phan cung thuan Python (kiem thu 100% khong can rclpy)."""

    def __init__(
        self,
        pin_config: Optional[Dict[str, Any]] = None,
        max_linear_mps: float = 0.50,
        max_angular_rps: float = 1.80,
        watchdog_timeout_s: float = 0.60,
    ) -> None:
        self.pins = dict(pin_config) if pin_config is not None else load_hardware_pins()
        self.max_linear_mps = max(0.05, float(max_linear_mps))
        self.max_angular_rps = max(0.10, float(max_angular_rps))
        self.watchdog_timeout_s = max(0.10, float(watchdog_timeout_s))

        self.estop_triggered: bool = False
        self.current_vx: float = 0.0
        self.current_wz: float = 0.0
        self.last_cmd_ts: float = 0.0
        self.watchdog_trips: int = 0
        self.pan_deg: float = float(self.pins.get("pan_neutral_deg", 90.0))
        self.tilt_deg: float = float(self.pins.get("tilt_neutral_deg", 90.0))
        self.total_commands: int = 0

    def set_estop(self, triggered: bool) -> Tuple[float, float]:
        self.estop_triggered = bool(triggered)
        if self.estop_triggered:
            self.current_vx = 0.0
            self.current_wz = 0.0
        return (0.0, 0.0)

    def apply_velocity(
        self,
        vx: float,
        wz: float,
        now_ts: Optional[float] = None,
    ) -> Tuple[float, float]:
        ts = time.monotonic() if now_ts is None else float(now_ts)
        if self.estop_triggered:
            self.current_vx = 0.0
            self.current_wz = 0.0
            return (0.0, 0.0)

        fv = _parse_float(vx, 0.0)
        fw = _parse_float(wz, 0.0)
        safe_vx = round(max(-self.max_linear_mps, min(self.max_linear_mps, fv)), 4)
        safe_wz = round(max(-self.max_angular_rps, min(self.max_angular_rps, fw)), 4)
        self.current_vx = safe_vx
        self.current_wz = safe_wz
        self.last_cmd_ts = ts
        self.total_commands += 1
        return (safe_vx, safe_wz)

    def translate_move_action(
        self,
        action: str,
        speed_scale: float = 1.0,
        now_ts: Optional[float] = None,
    ) -> Tuple[float, float]:
        act = str(action or "stop").strip().lower()
        base_vx, base_wz = ACTION_VELOCITY_MAP.get(act, (0.0, 0.0))
        scale = max(0.1, min(2.0, _parse_float(speed_scale, 1.0)))
        return self.apply_velocity(base_vx * scale, base_wz * scale, now_ts=now_ts)

    def check_watchdog(self, now_ts: Optional[float] = None) -> Tuple[float, float, bool]:
        """Kiem tra Watchdog: tu dong ngat dong co ve (0,0) neu qua timeout khong nhan lenh moi."""
        ts = time.monotonic() if now_ts is None else float(now_ts)
        if self.estop_triggered:
            self.current_vx = 0.0
            self.current_wz = 0.0
            return (0.0, 0.0, True)

        moving = abs(self.current_vx) > 1e-6 or abs(self.current_wz) > 1e-6
        if moving and (ts - self.last_cmd_ts) > self.watchdog_timeout_s:
            self.current_vx = 0.0
            self.current_wz = 0.0
            self.watchdog_trips += 1
            return (0.0, 0.0, True)

        return (self.current_vx, self.current_wz, False)

    def clamp_servo(self, pan_deg: float, tilt_deg: float) -> Tuple[float, float]:
        pmin = float(self.pins.get("pan_min_deg", 0.0))
        pmax = float(self.pins.get("pan_max_deg", 180.0))
        tmin = float(self.pins.get("tilt_min_deg", 45.0))
        tmax = float(self.pins.get("tilt_max_deg", 135.0))
        pan = round(max(pmin, min(pmax, _parse_float(pan_deg, self.pan_deg))), 2)
        tilt = round(max(tmin, min(tmax, _parse_float(tilt_deg, self.tilt_deg))), 2)
        self.pan_deg = pan
        self.tilt_deg = tilt
        return (pan, tilt)

    @staticmethod
    def angle_to_pwm_duty(angle_deg: float) -> float:
        """Quy doi goc 0..180 deg sang PWM duty 50Hz (2.5% .. 12.5%, tuong duong xung 0.5ms .. 2.5ms)."""
        clamped = max(0.0, min(180.0, _parse_float(angle_deg, 90.0)))
        return round(2.5 + (clamped / 180.0) * 10.0, 3)

    @staticmethod
    def build_nav2_pose(
        x: float,
        y: float,
        yaw_rad: float = 0.0,
        frame_id: str = "map",
    ) -> Dict[str, Any]:
        fx = _parse_float(x, 0.0)
        fy = _parse_float(y, 0.0)
        fyaw = _parse_float(yaw_rad, 0.0)
        half = fyaw * 0.5
        return {
            "frame_id": str(frame_id or "map").strip() or "map",
            "x": round(fx, 4),
            "y": round(fy, 4),
            "z": 0.0,
            "qx": 0.0,
            "qy": 0.0,
            "qz": round(math.sin(half), 6),
            "qw": round(math.cos(half), 6),
        }

    def snapshot(
        self,
        gpio_driver: str = "ros2_only",
        i2c_driver: str = "unavailable",
        cpu_temp_c: Optional[float] = None,
        battery: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        return {
            "node": "lumi_hardware_hal",
            "platform": platform.platform(),
            "gpio_driver": gpio_driver,
            "i2c_driver": i2c_driver,
            "estop_triggered": self.estop_triggered,
            "watchdog_timeout_s": self.watchdog_timeout_s,
            "watchdog_trips": self.watchdog_trips,
            "total_commands": self.total_commands,
            "cmd_vel": {"linear_x": self.current_vx, "angular_z": self.current_wz},
            "servo": {
                "pan_deg": self.pan_deg,
                "tilt_deg": self.tilt_deg,
                "pan_gpio": self.pins.get("pan_gpio"),
                "tilt_gpio": self.pins.get("tilt_gpio"),
            },
            "cpu_temp_c": cpu_temp_c,
            "battery_voltage_v": battery["voltage_v"] if battery else None,
            "battery_pct": battery["percentage"] if battery else None,
            "ts": round(time.time(), 3),
        }


class HardwareHALNode(_RclpyNode):  # type: ignore[misc]
    """ROS 2 Node phan cung that chay tren Raspberry Pi / Jetson / Ubuntu ROS 2."""

    def __init__(self) -> None:
        if not _ROS2_AVAILABLE:
            raise RuntimeError("rclpy is not installed; HardwareHALNode requires ROS 2 runtime.")
        super().__init__("hardware_hal_node")
        self.declare_parameter("hardware_pins_path", "")
        self.declare_parameter("max_linear_mps", 0.50)
        self.declare_parameter("max_angular_rps", 1.80)
        self.declare_parameter("watchdog_timeout_s", 0.60)

        pins_path = str(self.get_parameter("hardware_pins_path").value or "").strip() or None
        self.core = HardwareHALCore(
            pin_config=load_hardware_pins(pins_path),
            max_linear_mps=float(self.get_parameter("max_linear_mps").value),
            max_angular_rps=float(self.get_parameter("max_angular_rps").value),
            watchdog_timeout_s=float(self.get_parameter("watchdog_timeout_s").value),
        )
        self.hw = LinuxHardwareBackend(self.core.pins)

        # Publishers chuan ROS 2
        self._pub_cmd_vel = self.create_publisher(_RosTwist, "/cmd_vel", 10)
        self._pub_goal_pose = self.create_publisher(_RosPoseStamped, "/goal_pose", 10)
        self._pub_battery = self.create_publisher(_RosBatteryState, "/battery_state", 10)
        self._pub_hw_status = self.create_publisher(_RosString, "/lumi/hardware_status", 10)

        # Subscribers tu Lumi Server / Web UI / Voice Pipeline
        self.create_subscription(_RosString, "/lumi/cmd/move", self._on_move_cmd, 10)
        self.create_subscription(_RosBool, "/lumi/cmd/estop", self._on_estop_cmd, 10)
        self.create_subscription(_RosString, "/lumi/cmd/servo", self._on_servo_cmd, 10)
        self.create_subscription(_RosString, "/robot/nav_goal", self._on_nav_goal, 10)
        self.create_subscription(_RosString, "/lumi/state", self._on_lumi_state, 10)

        # Timers an toan & giam sat
        self.create_timer(0.10, self._watchdog_tick)
        self.create_timer(0.50, self._telemetry_tick)

        self.get_logger().info(
            "hardware_hal_node khoi dong: gpio=%s i2c=%s watchdog=%.2fs"
            % (self.hw.gpio_driver, self.hw.i2c_driver, self.core.watchdog_timeout_s)
        )

    def _publish_twist(self, vx: float, wz: float) -> None:
        msg = _RosTwist()
        msg.linear.x = float(vx)
        msg.angular.z = float(wz)
        self._pub_cmd_vel.publish(msg)

    def _on_move_cmd(self, msg: Any) -> None:
        raw = str(getattr(msg, "data", "") or "").strip()
        if not raw:
            return
        try:
            payload = json.loads(raw) if raw.startswith("{") else {"action": raw}
        except json.JSONDecodeError:
            payload = {"action": raw}
        if not isinstance(payload, dict):
            return
        if "linear_x" in payload or "vx" in payload or "angular_z" in payload or "wz" in payload:
            vx = payload.get("linear_x", payload.get("vx", 0.0))
            wz = payload.get("angular_z", payload.get("wz", 0.0))
            safe_vx, safe_wz = self.core.apply_velocity(vx, wz)
        else:
            safe_vx, safe_wz = self.core.translate_move_action(
                str(payload.get("action", "stop")),
                speed_scale=float(payload.get("speed_scale", 1.0)),
            )
        self._publish_twist(safe_vx, safe_wz)

    def _on_estop_cmd(self, msg: Any) -> None:
        triggered = bool(getattr(msg, "data", True))
        vx, wz = self.core.set_estop(triggered)
        if triggered:
            self._publish_twist(vx, wz)
            self.get_logger().warn("E-STOP kich hoat -> da khoa /cmd_vel ve 0.0")
        else:
            self.get_logger().info("E-STOP da mo khoa -> san sang nhan lenh van dong")

    def _on_servo_cmd(self, msg: Any) -> None:
        raw = str(getattr(msg, "data", "") or "").strip()
        try:
            payload = json.loads(raw)
        except Exception:
            return
        if not isinstance(payload, dict):
            return
        pan, tilt = self.core.clamp_servo(
            payload.get("pan", self.core.pan_deg),
            payload.get("tilt", self.core.tilt_deg),
        )
        self.hw.write_servo_pwm(
            self.core.angle_to_pwm_duty(pan),
            self.core.angle_to_pwm_duty(tilt),
        )

    def _on_nav_goal(self, msg: Any) -> None:
        if self.core.estop_triggered:
            return
        raw = str(getattr(msg, "data", "") or "").strip()
        try:
            payload = json.loads(raw)
        except Exception:
            return
        if not isinstance(payload, dict):
            return
        pose_data = self.core.build_nav2_pose(
            payload.get("x", 0.0),
            payload.get("y", 0.0),
            payload.get("yaw", 0.0),
            payload.get("frame_id", "map"),
        )
        goal = _RosPoseStamped()
        goal.header.frame_id = pose_data["frame_id"]
        goal.header.stamp = self.get_clock().now().to_msg()
        goal.pose.position.x = pose_data["x"]
        goal.pose.position.y = pose_data["y"]
        goal.pose.position.z = 0.0
        goal.pose.orientation.x = pose_data["qx"]
        goal.pose.orientation.y = pose_data["qy"]
        goal.pose.orientation.z = pose_data["qz"]
        goal.pose.orientation.w = pose_data["qw"]
        self._pub_goal_pose.publish(goal)

    def _on_lumi_state(self, msg: Any) -> None:
        text = str(getattr(msg, "data", "") or "").upper()
        speaking = "SPEAK" in text or "LISTEN" in text
        self.hw.set_led("speech_active_led_gpio", speaking)

    def _watchdog_tick(self) -> None:
        vx, wz, tripped = self.core.check_watchdog()
        if tripped:
            self._publish_twist(vx, wz)

    def _telemetry_tick(self) -> None:
        cpu_temp = read_linux_cpu_temp_c()
        batt = self.hw.read_ina219_battery()
        if batt is not None:
            bmsg = _RosBatteryState()
            bmsg.voltage = float(batt["voltage_v"])
            bmsg.percentage = float(batt["percentage"]) / 100.0
            bmsg.present = True
            self._pub_battery.publish(bmsg)

        snap = self.core.snapshot(
            gpio_driver=self.hw.gpio_driver,
            i2c_driver=self.hw.i2c_driver,
            cpu_temp_c=cpu_temp,
            battery=batt,
        )
        smsg = _RosString()
        smsg.data = json.dumps(snap, ensure_ascii=False)
        self._pub_hw_status.publish(smsg)

    def destroy_node(self) -> bool:
        self.hw.close()
        return super().destroy_node()


def main(args=None) -> None:
    if not _ROS2_AVAILABLE:
        raise RuntimeError("Khong tim thay ROS 2 (rclpy). Hay chay node nay trong moi truong ROS 2 Humble/Jazzy.")
    from lumi_core.common.runner import run_node
    run_node(HardwareHALNode, args)
