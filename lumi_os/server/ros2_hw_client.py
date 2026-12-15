#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/server/ros2_hw_client.py
LUMI ROS 2 REAL HARDWARE BRIDGE CLIENT (v14.0):
  * Genuine RFC-6455 Persistent Bidirectional WebSocket Client to ANY real ROS 2 robot
    running rosbridge_websocket (ws://<ROBOT_IP>:9090) — zero external pip dependencies.
  * Live ROS 2 topic discovery via /rosapi/topics service call.
  * Real-time subscriptions:
      - /odom (nav_msgs/msg/Odometry) -> exact (x, y, yaw_deg, vx, wz)
      - /scan (sensor_msgs/msg/LaserScan) -> 5-sector LiDAR obstacle distances
      - /battery_state (sensor_msgs/msg/BatteryState) -> real voltage, current, pct
      - /lumi/hardware_status (std_msgs/msg/String JSON) -> real GPIO/Servo/CPU temp
  * Real standard ROS 2 publishing:
      - /cmd_vel (geometry_msgs/msg/Twist) with automatic dead-man zero-velocity stop
      - /goal_pose (geometry_msgs/msg/PoseStamped) for real ROS 2 Nav2 navigation
      - /lumi/cmd/estop (std_msgs/msg/Bool) + immediate Twist(0,0) brake
      - /lumi/cmd/servo (std_msgs/msg/String) with soft-limit angle clamping
  * 100% Honest Telemetry Contract: never fabricates sensor numbers when disconnected.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import socket
import struct
import threading
import time
from typing import Any, Dict, List, Optional, Tuple


_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _ws_encode_client_frame(payload: bytes, opcode: int = 0x1) -> bytes:
    """Pack a masked RFC-6455 WebSocket client frame (text=0x1, close=0x8, ping=0x9, pong=0xA)."""
    mask = os.urandom(4)
    length = len(payload)
    b0 = 0x80 | (opcode & 0x0F)
    if length < 126:
        hdr = bytes([b0, 0x80 | length]) + mask
    elif length <= 65535:
        hdr = bytes([b0, 0x80 | 126]) + struct.pack("!H", length) + mask
    else:
        hdr = bytes([b0, 0x80 | 127]) + struct.pack("!Q", length) + mask
    masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
    return hdr + masked


def _recv_exact(sock: socket.socket, n: int) -> Tuple[str, Optional[bytes]]:
    """Return ('ok', bytes), ('timeout', None), or ('eof', None)."""
    buf = bytearray()
    while len(buf) < n:
        try:
            chunk = sock.recv(n - len(buf))
        except socket.timeout:
            if not buf:
                return "timeout", None
            continue
        except OSError:
            return "eof", None
        if not chunk:
            return "eof", None
        buf.extend(chunk)
    return "ok", bytes(buf)


def _ws_read_frame(sock: socket.socket) -> Tuple[Optional[int], Optional[bytes]]:
    """Read one RFC-6455 WebSocket frame from server; returns (None, None) on timeout or (0x8, b'') on EOF/close."""
    st, hdr = _recv_exact(sock, 2)
    if st == "timeout":
        return None, None
    if st != "ok" or not hdr or len(hdr) < 2:
        return 0x8, b""
    opcode = hdr[0] & 0x0F
    masked = (hdr[1] & 0x80) != 0
    length = hdr[1] & 0x7F
    if length == 126:
        st2, ext = _recv_exact(sock, 2)
        if st2 != "ok" or not ext or len(ext) < 2:
            return 0x8, b""
        length = struct.unpack("!H", ext)[0]
    elif length == 127:
        st2, ext = _recv_exact(sock, 8)
        if st2 != "ok" or not ext or len(ext) < 8:
            return 0x8, b""
        length = struct.unpack("!Q", ext)[0]
    # Hard frame bound (4 MB) to prevent memory DoS
    if length > 4 * 1024 * 1024:
        return 0x8, b""
    mask_key = b""
    if masked:
        st3, mk = _recv_exact(sock, 4)
        if st3 != "ok" or not mk or len(mk) < 4:
            return 0x8, b""
        mask_key = mk
    payload = b""
    if length > 0:
        st4, pl = _recv_exact(sock, length)
        if st4 != "ok" or pl is None:
            return 0x8, b""
        payload = pl
    if masked:
        payload = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))
    return opcode, payload


def quaternion_to_yaw_deg(qx: float, qy: float, qz: float, qw: float) -> float:
    siny_cosp = 2.0 * (qw * qz + qx * qy)
    cosy_cosp = 1.0 - 2.0 * (qy * qy + qz * qz)
    return round(math.degrees(math.atan2(siny_cosp, cosy_cosp)), 2)


def yaw_rad_to_quaternion(yaw_rad: float) -> Dict[str, float]:
    half = 0.5 * float(yaw_rad)
    return {"x": 0.0, "y": 0.0, "z": round(math.sin(half), 6), "w": round(math.cos(half), 6)}


def compute_5_sector_lidar(msg: Dict[str, Any]) -> Dict[str, Any]:
    """Compute real 5-sector minimum obstacle distances (m) from a standard sensor_msgs/LaserScan dict."""
    ranges = msg.get("ranges") or []
    r_min = float(msg.get("range_min") or 0.12)
    r_max = float(msg.get("range_max") or 10.0)
    ang_min = float(msg.get("angle_min") or -math.pi)
    ang_inc = float(msg.get("angle_increment") or (2.0 * math.pi / max(1, len(ranges))))

    sectors = {
        "front_m": r_max,
        "front_left_m": r_max,
        "left_m": r_max,
        "front_right_m": r_max,
        "right_m": r_max,
    }
    valid_rays = 0
    for idx, val in enumerate(ranges):
        try:
            d = float(val)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(d) or d < r_min or d > r_max:
            continue
        valid_rays += 1
        ang_deg = math.degrees(ang_min + idx * ang_inc)
        # Normalize to [-180, 180]
        while ang_deg > 180.0:
            ang_deg -= 360.0
        while ang_deg < -180.0:
            ang_deg += 360.0

        if -25.0 <= ang_deg <= 25.0:
            if d < sectors["front_m"]:
                sectors["front_m"] = d
        elif 25.0 < ang_deg <= 65.0:
            if d < sectors["front_left_m"]:
                sectors["front_left_m"] = d
        elif 65.0 < ang_deg <= 125.0:
            if d < sectors["left_m"]:
                sectors["left_m"] = d
        elif -65.0 <= ang_deg < -25.0:
            if d < sectors["front_right_m"]:
                sectors["front_right_m"] = d
        elif -125.0 <= ang_deg < -65.0:
            if d < sectors["right_m"]:
                sectors["right_m"] = d

    min_all = min(sectors.values()) if valid_rays > 0 else None
    front_v = sectors["front_m"] if valid_rays > 0 else None
    alert = "SAFE"
    if front_v is not None:
        if front_v < 0.40:
            alert = "DANGER"
        elif front_v < 0.85:
            alert = "CAUTION"

    return {
        "measured": valid_rays > 0,
        "valid_rays": valid_rays,
        "total_rays": len(ranges),
        "front_m": round(sectors["front_m"], 3) if valid_rays > 0 else None,
        "front_min": round(sectors["front_m"], 3) if valid_rays > 0 else None,
        "front_left_m": round(sectors["front_left_m"], 3) if valid_rays > 0 else None,
        "left_m": round(sectors["left_m"], 3) if valid_rays > 0 else None,
        "left_min": round(sectors["left_m"], 3) if valid_rays > 0 else None,
        "front_right_m": round(sectors["front_right_m"], 3) if valid_rays > 0 else None,
        "right_m": round(sectors["right_m"], 3) if valid_rays > 0 else None,
        "right_min": round(sectors["right_m"], 3) if valid_rays > 0 else None,
        "min_m": round(min_all, 3) if min_all is not None else None,
        "alert": alert,
    }


class ROS2HardwareBridgeClient:
    """
    Persistent Bidirectional ROSBridge v2 WebSocket Client for Real Physical ROS 2 Robots.
    Handles standard /cmd_vel, /goal_pose, /odom, /scan, /battery_state, /lumi/cmd/estop,
    /lumi/cmd/servo, /lumi/hardware_status, and live /rosapi/topics discovery.
    """

    def __init__(self):
        self._lock = threading.RLock()
        self._send_lock = threading.Lock()
        self._sock: Optional[socket.socket] = None
        self._rx_thread: Optional[threading.Thread] = None
        self._stop_timer: Optional[threading.Timer] = None
        self._stop_event = threading.Event()

        self.host: str = os.environ.get("ROS2_ROBOT_HOST") or os.environ.get("ROS2_BRIDGE_HOST") or "127.0.0.1"
        self.port: int = int(os.environ.get("ROS2_BRIDGE_PORT") or "9090")
        self.connected: bool = False
        self.connected_at: Optional[float] = None
        self.last_rx_ts: float = 0.0
        self.last_error: str = ""
        self.tx_count: int = 0
        self.rx_count: int = 0
        self._advertised: set = set()

        # Real sensor telemetry (None when not yet measured — ZERO fake data!)
        self.discovered_topics: List[str] = []
        self.discovered_types: Dict[str, str] = {}
        self.odom: Optional[Dict[str, Any]] = None
        self.lidar: Optional[Dict[str, Any]] = None
        self.battery: Optional[Dict[str, Any]] = None
        self.hardware_status: Optional[Dict[str, Any]] = None
        self.last_cmd_vel: Optional[Dict[str, Any]] = None

    @staticmethod
    def _sanitize_host(host: str) -> str:
        h = str(host or "").strip()
        if not h:
            return "127.0.0.1"
        # Strip ws:// or http:// prefix if user pasted full URL
        h = h.replace("ws://", "").replace("wss://", "").replace("http://", "").replace("https://", "")
        h = h.split("/")[0].split(":")[0].strip()
        return h or "127.0.0.1"

    def connect(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        timeout: float = 2.0,
        timeout_s: Optional[float] = None,
    ) -> Dict[str, Any]:
        eff_timeout = float(timeout_s) if timeout_s is not None else float(timeout)
        target_host = self._sanitize_host(host or self.host)
        try:
            target_port = max(1, min(65535, int(port if port is not None else self.port)))
        except (TypeError, ValueError):
            target_port = 9090

        # Close any previous connection cleanly
        self.disconnect(send_stop=False)

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(eff_timeout)
        try:
            sock.connect((target_host, target_port))
            ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
            req = (
                f"GET / HTTP/1.1\r\n"
                f"Host: {target_host}:{target_port}\r\n"
                f"Upgrade: websocket\r\n"
                f"Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {ws_key}\r\n"
                f"Sec-WebSocket-Version: 13\r\n\r\n"
            ).encode("ascii")
            sock.sendall(req)

            # Read HTTP 101 Switching Protocols headers byte-by-byte so zero WebSocket frame bytes are consumed
            resp_buf = bytearray()
            while not resp_buf.endswith(b"\r\n\r\n") and len(resp_buf) < 4096:
                b1 = sock.recv(1)
                if not b1:
                    raise ConnectionError("ROSBridge đóng kết nối trước khi hoàn tất WebSocket handshake.")
                resp_buf.extend(b1)
            header_text = bytes(resp_buf).decode("iso-8859-1", errors="replace")
            if "101" not in header_text.splitlines()[0]:
                raise ConnectionError(f"Server không chấp nhận WebSocket (HTTP: {header_text.splitlines()[0][:80]})")

            sock.settimeout(0.4)
        except Exception as exc:
            try:
                sock.close()
            except Exception:
                pass
            with self._lock:
                self.host = target_host
                self.port = target_port
                self.connected = False
                self.last_error = f"{type(exc).__name__}: {exc}"
            return self.get_status()

        with self._lock:
            self._sock = sock
            self.host = target_host
            self.port = target_port
            self.connected = True
            self.connected_at = time.time()
            self.last_rx_ts = time.time()
            self.last_error = ""
            self._advertised.clear()
            self.discovered_topics = []
            self.discovered_types = {}
            self.odom = None
            self.lidar = None
            self.battery = None
            self.hardware_status = None
            self._stop_event.clear()

        self._rx_thread = threading.Thread(target=self._rx_loop, daemon=True, name="lumi-ros2-hw-rx")
        self._rx_thread.start()

        # Subscribe to real ROS 2 topics + query live /rosapi/topics
        self.subscribe("/odom", "nav_msgs/msg/Odometry", throttle_rate_ms=100)
        self.subscribe("/scan", "sensor_msgs/msg/LaserScan", throttle_rate_ms=150)
        self.subscribe("/battery_state", "sensor_msgs/msg/BatteryState", throttle_rate_ms=500)
        self.subscribe("/lumi/hardware_status", "std_msgs/msg/String", throttle_rate_ms=250)
        self.request_topics()
        return self.get_status()

    def disconnect(self, send_stop: bool = True) -> Dict[str, Any]:
        if send_stop and self.connected:
            try:
                self.publish_cmd_vel(0.0, 0.0, duration_s=0.0)
            except Exception:
                pass
        self._stop_event.set()
        with self._lock:
            if self._stop_timer is not None:
                try:
                    self._stop_timer.cancel()
                except Exception:
                    pass
                self._stop_timer = None
            sock = self._sock
            self._sock = None
            self.connected = False
            self._advertised.clear()
            self.discovered_topics = []
            self.discovered_types = {}
            self.odom = None
            self.lidar = None
            self.battery = None
            self.hardware_status = None
        if sock is not None:
            try:
                with self._send_lock:
                    sock.sendall(_ws_encode_client_frame(b"", opcode=0x8))
            except Exception:
                pass
            try:
                sock.close()
            except Exception:
                pass
        return self.get_status()

    def _send_json(self, obj: Dict[str, Any]) -> bool:
        with self._lock:
            sock = self._sock
            if not self.connected or sock is None:
                return False
        raw = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
        frame = _ws_encode_client_frame(raw, opcode=0x1)
        try:
            with self._send_lock:
                sock.sendall(frame)
            with self._lock:
                self.tx_count += 1
            return True
        except Exception as exc:
            with self._lock:
                self.last_error = f"Send failed: {exc}"
                self.connected = False
            return False

    def _rx_loop(self):
        while not self._stop_event.is_set():
            with self._lock:
                sock = self._sock
                if not self.connected or sock is None:
                    break
            opcode, payload = _ws_read_frame(sock)
            if opcode is None:
                # Normal read timeout — keep polling
                continue
            if opcode == 0x8:
                # Server Close frame
                with self._lock:
                    self.connected = False
                    self.last_error = "ROSBridge server closed connection"
                break
            if opcode == 0x9:
                # PING -> reply PONG
                try:
                    with self._send_lock:
                        sock.sendall(_ws_encode_client_frame(payload or b"", opcode=0xA))
                except Exception:
                    pass
                continue
            if opcode == 0x1 and payload:
                try:
                    msg_obj = json.loads(payload.decode("utf-8", errors="replace"))
                    self._handle_incoming_message(msg_obj)
                except Exception:
                    pass

    def _handle_incoming_message(self, data: Dict[str, Any]):
        if not isinstance(data, dict):
            return
        now = time.time()
        with self._lock:
            self.rx_count += 1
            self.last_rx_ts = now

        op = str(data.get("op") or "")
        if op == "service_response" and data.get("service") == "/rosapi/topics":
            vals = data.get("values") or {}
            topics = list(vals.get("topics") or [])
            types = list(vals.get("types") or [])
            tmap = {topics[i]: types[i] for i in range(min(len(topics), len(types)))}
            with self._lock:
                self.discovered_topics = topics
                self.discovered_types = tmap
            return

        if op != "publish":
            return

        topic = str(data.get("topic") or "")
        msg = data.get("msg") or {}
        if not isinstance(msg, dict):
            return

        if topic == "/odom":
            pose = ((msg.get("pose") or {}).get("pose") or {})
            pos = pose.get("position") or {}
            ori = pose.get("orientation") or {}
            tw = ((msg.get("twist") or {}).get("twist") or {})
            lin = tw.get("linear") or {}
            ang = tw.get("angular") or {}
            odom_snap = {
                "measured": True,
                "x": round(float(pos.get("x") or 0.0), 3),
                "y": round(float(pos.get("y") or 0.0), 3),
                "yaw_deg": quaternion_to_yaw_deg(
                    float(ori.get("x") or 0.0),
                    float(ori.get("y") or 0.0),
                    float(ori.get("z") or 0.0),
                    float(ori.get("w") if ori.get("w") is not None else 1.0),
                ),
                "vx": round(float(lin.get("x") or 0.0), 3),
                "wz": round(float(ang.get("z") or 0.0), 3),
                "updated_at": round(now, 2),
            }
            with self._lock:
                self.odom = odom_snap

        elif topic == "/scan":
            lidar_snap = compute_5_sector_lidar(msg)
            lidar_snap["updated_at"] = round(now, 2)
            with self._lock:
                self.lidar = lidar_snap

        elif topic == "/battery_state":
            volt = msg.get("voltage")
            curr = msg.get("current")
            pct = msg.get("percentage")
            # ROS 2 BatteryState percentage may be [0..1] or [0..100]
            pct_norm = None
            if pct is not None:
                try:
                    pv = float(pct)
                    if math.isfinite(pv):
                        pct_norm = round(pv * 100.0 if 0.0 <= pv <= 1.0 else pv, 1)
                except (TypeError, ValueError):
                    pass
            bat_snap = {
                "measured": True,
                "voltage_v": round(float(volt), 2) if volt is not None else None,
                "current_a": round(float(curr), 2) if curr is not None else None,
                "percentage": pct_norm,
                "updated_at": round(now, 2),
            }
            with self._lock:
                self.battery = bat_snap

        elif topic == "/lumi/hardware_status":
            raw_s = msg.get("data")
            try:
                parsed = json.loads(raw_s) if isinstance(raw_s, str) else raw_s
                if isinstance(parsed, dict):
                    parsed["measured"] = True
                    parsed["updated_at"] = round(now, 2)
                    with self._lock:
                        self.hardware_status = parsed
            except Exception:
                pass

    def subscribe(self, topic: str, msg_type: str, throttle_rate_ms: int = 100) -> bool:
        return self._send_json({
            "op": "subscribe",
            "topic": topic,
            "type": msg_type,
            "throttle_rate": max(0, int(throttle_rate_ms)),
            "queue_length": 1,
        })

    def request_topics(self) -> bool:
        return self._send_json({
            "op": "call_service",
            "id": f"topics_{int(time.time() * 1000)}",
            "service": "/rosapi/topics",
            "args": {},
        })

    def publish(self, topic: str, msg_type: str, msg_dict: Dict[str, Any]) -> bool:
        with self._lock:
            if not self.connected:
                return False
            need_adv = topic not in self._advertised
            if need_adv:
                self._advertised.add(topic)
        if need_adv:
            self._send_json({"op": "advertise", "topic": topic, "type": msg_type})
        return self._send_json({"op": "publish", "topic": topic, "type": msg_type, "msg": msg_dict})

    def publish_cmd_vel(self, linear_x: float, angular_z: float, duration_s: float = 0.0) -> bool:
        """Publish genuine geometry_msgs/msg/Twist to /cmd_vel with automatic dead-man stop timer."""
        try:
            vx = float(linear_x)
            wz = float(angular_z)
            if not (math.isfinite(vx) and math.isfinite(wz)):
                vx, wz = 0.0, 0.0
        except (TypeError, ValueError):
            vx, wz = 0.0, 0.0
        # Enforce safe indoor hardware velocity bounds
        vx = round(max(-0.50, min(0.50, vx)), 3)
        wz = round(max(-1.80, min(1.80, wz)), 3)

        twist_msg = {
            "linear": {"x": vx, "y": 0.0, "z": 0.0},
            "angular": {"x": 0.0, "y": 0.0, "z": wz},
        }
        ok = self.publish("/cmd_vel", "geometry_msgs/msg/Twist", twist_msg)
        with self._lock:
            self.last_cmd_vel = {"vx": vx, "wz": wz, "ts": round(time.time(), 2), "dispatched": ok}
            if self._stop_timer is not None:
                try:
                    self._stop_timer.cancel()
                except Exception:
                    pass
                self._stop_timer = None
            if ok and duration_s > 0.0 and (abs(vx) > 1e-4 or abs(wz) > 1e-4):
                dur = max(0.1, min(15.0, float(duration_s)))
                self._stop_timer = threading.Timer(dur, self.publish_cmd_vel, args=(0.0, 0.0, 0.0))
                self._stop_timer.daemon = True
                self._stop_timer.start()
        return ok

    def publish_nav2_goal(self, x: float, y: float, yaw_rad: float = 0.0, frame_id: str = "map") -> bool:
        """Publish standard ROS 2 Nav2 geometry_msgs/msg/PoseStamped to /goal_pose."""
        tx = float(x) if math.isfinite(float(x)) else 0.0
        ty = float(y) if math.isfinite(float(y)) else 0.0
        tyaw = float(yaw_rad) if math.isfinite(float(yaw_rad)) else 0.0
        now_s = time.time()
        sec = int(now_s)
        nsec = int((now_s - sec) * 1e9)
        pose_msg = {
            "header": {
                "stamp": {"sec": sec, "nanosec": nsec},
                "frame_id": str(frame_id or "map"),
            },
            "pose": {
                "position": {"x": round(tx, 3), "y": round(ty, 3), "z": 0.0},
                "orientation": yaw_rad_to_quaternion(tyaw),
            },
        }
        return self.publish("/goal_pose", "geometry_msgs/msg/PoseStamped", pose_msg)

    def publish_estop(self, locked: bool) -> bool:
        """Immediate hardware brake: zero /cmd_vel + publish /lumi/cmd/estop Bool."""
        if locked:
            self.publish_cmd_vel(0.0, 0.0, duration_s=0.0)
        return self.publish("/lumi/cmd/estop", "std_msgs/msg/Bool", {"data": bool(locked)})

    def publish_servo(self, pan_deg: float, tilt_deg: float) -> bool:
        """Publish safely clamped Pan/Tilt servo angles to /lumi/cmd/servo."""
        try:
            fp = float(pan_deg)
            ft = float(tilt_deg)
            if not (math.isfinite(fp) and math.isfinite(ft)):
                return False
        except (TypeError, ValueError):
            return False
        pan = round(max(15.0, min(165.0, fp)), 1)
        tilt = round(max(30.0, min(120.0, ft)), 1)
        return self.publish(
            "/lumi/cmd/servo",
            "std_msgs/msg/String",
            {"data": json.dumps({"pan": pan, "tilt": tilt})},
        )

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            return {
                "connected": bool(self.connected),
                "endpoint": f"ws://{self.host}:{self.port}",
                "host": self.host,
                "port": self.port,
                "uptime_s": round(now - self.connected_at, 1) if (self.connected and self.connected_at) else 0.0,
                "tx_count": self.tx_count,
                "rx_count": self.rx_count,
                "last_error": self.last_error,
                "discovered_topics": list(self.discovered_topics),
                "discovered_types": dict(self.discovered_types),
                "has_cmd_vel": "/cmd_vel" in self.discovered_topics,
                "has_scan": "/scan" in self.discovered_topics,
                "has_odom": "/odom" in self.discovered_topics,
                "has_goal_pose": "/goal_pose" in self.discovered_topics,
                "odom": dict(self.odom) if self.odom else None,
                "lidar": dict(self.lidar) if self.lidar else None,
                "battery": dict(self.battery) if self.battery else None,
                "hardware_status": dict(self.hardware_status) if self.hardware_status else None,
                "last_cmd_vel": dict(self.last_cmd_vel) if self.last_cmd_vel else None,
            }


_ROS2_HW_LOCK = threading.Lock()
_ROS2_HW_SINGLETON: Optional[ROS2HardwareBridgeClient] = None


def get_ros2_hardware_client() -> ROS2HardwareBridgeClient:
    global _ROS2_HW_SINGLETON
    with _ROS2_HW_LOCK:
        if _ROS2_HW_SINGLETON is None:
            _ROS2_HW_SINGLETON = ROS2HardwareBridgeClient()
        return _ROS2_HW_SINGLETON
