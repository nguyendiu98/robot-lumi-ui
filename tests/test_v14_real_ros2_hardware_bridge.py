#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_v14_real_ros2_hardware_bridge.py
Kiem chung thuc te (end-to-end) giao thuc WebSocket RFC-6455 hai chieu voi ROS 2:
  1. May chu ROSBridge v2 RFC-6455 that tren loopback (Sec-WebSocket-Accept SHA-1, unmask client frames,
     tra loi /rosapi/topics, day live /odom, /scan 360 tia, /battery_state, /lumi/hardware_status).
  2. ROS2HardwareBridgeClient: phat hien topic, giai ma telemetry trung thuc, phat /cmd_vel (Twist) +
     tu dong phanh (dead-man timer), phat Nav2 /goal_pose (PoseStamped), khoa E-STOP, clamp Servo,
     va reset telemetry ve None khi ngat ket noi.
  3. HardwareHALCore (hardware_hal_node.py): doc config/hardware_pins.yaml, Watchdog 600ms tu ngat
     dong co, khoa E-STOP, gioi han mem Servo + PWM duty 50Hz, quaternion Nav2.
  4. Kiem thu live HTTP API (/api/ros2/hardware/*, /api/robot/move, /api/planner/astar, /api/robot/estop)
     tren server co lap (khong lam ban DB san xuat).
"""
import base64
import hashlib
import http.client
import importlib.util
import json
import math
import os
import socket
import struct
import sys
import threading
import time
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from lumi_os.server.ros2_hw_client import ROS2HardwareBridgeClient, _WS_GUID

_HAL_PATH = os.path.join(ROOT, "robot", "src", "lumi_core", "lumi_core", "nodes", "hardware_hal_node.py")


def _load_hal_module():
    spec = importlib.util.spec_from_file_location("lumi_hardware_hal_test_mod", _HAL_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _ws_server_text_frame(text: str) -> bytes:
    """Dong goi khung RFC-6455 tu server (khong mask theo chuan RFC-6455 section 5.1)."""
    payload = text.encode("utf-8")
    n = len(payload)
    if n < 126:
        return bytes([0x81, n]) + payload
    if n <= 65535:
        return bytes([0x81, 126]) + struct.pack("!H", n) + payload
    return bytes([0x81, 127]) + struct.pack("!Q", n) + payload


class LocalMockROSBridgeServer:
    """May chu ROSBridge v2 RFC-6455 that tren 127.0.0.1:<ephemeral_port> de kiem chung giao thuc that."""

    def __init__(self):
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", 0))
        self.port = self._srv.getsockname()[1]
        self._srv.listen(5)
        self._srv.settimeout(0.25)

        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._client_socks = []
        self.received_messages = []
        self.received_publishes = []
        self.received_subscribes = []
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                conn, _ = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            t = threading.Thread(target=self._handle_client, args=(conn,), daemon=True)
            t.start()

    @staticmethod
    def _recv_exact(sock: socket.socket, n: int):
        buf = bytearray()
        while len(buf) < n:
            try:
                chunk = sock.recv(n - len(buf))
            except socket.timeout:
                return None
            except OSError:
                return None
            if not chunk:
                return None
            buf.extend(chunk)
        return bytes(buf)

    def _handle_client(self, conn: socket.socket):
        conn.settimeout(0.4)
        try:
            # 1. RFC-6455 HTTP Upgrade Handshake
            req = b""
            while b"\r\n\r\n" not in req and len(req) < 8192:
                chunk = conn.recv(1024)
                if not chunk:
                    return
                req += chunk
            headers = {}
            for line in req.decode("utf-8", errors="replace").split("\r\n")[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip().lower()] = v.strip()
            ws_key = headers.get("sec-websocket-key", "")
            accept = base64.b64encode(hashlib.sha1((ws_key + _WS_GUID).encode("ascii")).digest()).decode("ascii")
            resp = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
            )
            conn.sendall(resp.encode("ascii"))

            with self._lock:
                self._client_socks.append(conn)

            # 2. Read masked RFC-6455 client frames
            while not self._stop.is_set():
                hdr = self._recv_exact(conn, 2)
                if hdr is None:
                    continue
                opcode = hdr[0] & 0x0F
                masked = (hdr[1] & 0x80) != 0
                length = hdr[1] & 0x7F
                if length == 126:
                    ext = self._recv_exact(conn, 2)
                    if not ext:
                        break
                    length = struct.unpack("!H", ext)[0]
                elif length == 127:
                    ext = self._recv_exact(conn, 8)
                    if not ext:
                        break
                    length = struct.unpack("!Q", ext)[0]
                mask = self._recv_exact(conn, 4) if masked else b""
                payload = self._recv_exact(conn, length) if length > 0 else b""
                if payload is None:
                    break
                if masked and mask:
                    payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
                if opcode == 0x8:  # Close
                    break
                if opcode == 0x1 and payload:
                    try:
                        obj = json.loads(payload.decode("utf-8"))
                    except Exception:
                        continue
                    self._process_msg(conn, obj)
        except OSError:
            pass
        finally:
            with self._lock:
                if conn in self._client_socks:
                    self._client_socks.remove(conn)
            try:
                conn.close()
            except OSError:
                pass

    def _process_msg(self, conn: socket.socket, obj: dict):
        with self._lock:
            self.received_messages.append(obj)
            op = obj.get("op")
            if op == "publish":
                self.received_publishes.append(obj)
            elif op == "subscribe":
                self.received_subscribes.append(obj)

        if obj.get("op") == "call_service" and obj.get("service") == "/rosapi/topics":
            reply = {
                "op": "service_response",
                "id": obj.get("id"),
                "service": "/rosapi/topics",
                "result": True,
                "values": {
                    "topics": [
                        "/cmd_vel",
                        "/odom",
                        "/scan",
                        "/goal_pose",
                        "/battery_state",
                        "/lumi/hardware_status",
                    ],
                    "types": [
                        "geometry_msgs/msg/Twist",
                        "nav_msgs/msg/Odometry",
                        "sensor_msgs/msg/LaserScan",
                        "geometry_msgs/msg/PoseStamped",
                        "sensor_msgs/msg/BatteryState",
                        "std_msgs/msg/String",
                    ],
                },
            }
            self._send_to(conn, reply)

    def _send_to(self, conn: socket.socket, obj: dict):
        frame = _ws_server_text_frame(json.dumps(obj))
        try:
            conn.sendall(frame)
        except OSError:
            pass

    def broadcast_publish(self, topic: str, msg_dict: dict):
        frame = _ws_server_text_frame(json.dumps({"op": "publish", "topic": topic, "msg": msg_dict}))
        with self._lock:
            socks = list(self._client_socks)
        for s in socks:
            try:
                s.sendall(frame)
            except OSError:
                pass

    def push_odom(self, x=1.25, y=-0.4, yaw_rad=math.pi / 2.0, vx=0.18, wz=0.05):
        half = yaw_rad * 0.5
        self.broadcast_publish(
            "/odom",
            {
                "pose": {
                    "pose": {
                        "position": {"x": x, "y": y, "z": 0.0},
                        "orientation": {"x": 0.0, "y": 0.0, "z": math.sin(half), "w": math.cos(half)},
                    }
                },
                "twist": {
                    "twist": {
                        "linear": {"x": vx, "y": 0.0, "z": 0.0},
                        "angular": {"x": 0.0, "y": 0.0, "z": wz},
                    }
                },
            },
        )

    def push_scan(self, front_m=0.85, left_m=1.40, right_m=2.10):
        # 360 rays covering [-pi, +pi)
        ranges = [4.5] * 360
        for deg in range(-180, 180):
            idx = deg + 180
            if -20 <= deg <= 20:
                ranges[idx] = front_m
            elif 70 <= deg <= 110:
                ranges[idx] = left_m
            elif -110 <= deg <= -70:
                ranges[idx] = right_m
        self.broadcast_publish(
            "/scan",
            {
                "angle_min": -math.pi,
                "angle_increment": (2.0 * math.pi) / 360.0,
                "range_min": 0.12,
                "range_max": 10.0,
                "ranges": ranges,
            },
        )

    def push_battery(self, voltage=12.15, percentage=0.84, current=-1.2):
        self.broadcast_publish(
            "/battery_state",
            {"voltage": voltage, "current": current, "percentage": percentage},
        )

    def push_hardware_status(self):
        self.broadcast_publish(
            "/lumi/hardware_status",
            {
                "data": json.dumps(
                    {
                        "node": "lumi_hardware_hal",
                        "gpio_driver": "RPi.GPIO",
                        "i2c_driver": "smbus2:/dev/i2c-1",
                        "cpu_temp_c": 48.6,
                        "estop_triggered": False,
                    }
                )
            },
        )

    def stop(self):
        self._stop.set()
        with self._lock:
            for s in list(self._client_socks):
                try:
                    s.close()
                except OSError:
                    pass
            self._client_socks.clear()
        try:
            self._srv.close()
        except OSError:
            pass


def _wait_until(predicate, timeout_s=2.0, step_s=0.03):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return bool(predicate())


def test_ros2_hw_client_full_bidirectional_protocol():
    srv = LocalMockROSBridgeServer()
    client = ROS2HardwareBridgeClient()
    try:
        # 1. 100% trung thuc khi chua ket noi
        st0 = client.get_status()
        assert st0["connected"] is False
        assert st0["odom"] is None
        assert st0["lidar"] is None
        assert st0["battery"] is None
        assert st0["hardware_status"] is None

        # 2. Ket noi RFC-6455 that toi mock rosbridge
        st = client.connect("127.0.0.1", srv.port, timeout_s=2.0)
        assert st["connected"] is True

        # 3. Tu dong phat hien topic qua /rosapi/topics
        assert _wait_until(lambda: "/cmd_vel" in client.get_status()["discovered_topics"])
        st1 = client.get_status()
        assert st1["has_cmd_vel"] is True
        assert st1["has_odom"] is True
        assert st1["has_scan"] is True
        assert st1["has_goal_pose"] is True

        # 4. Nhan telemetry live (/odom, /scan, /battery_state, /lumi/hardware_status)
        srv.push_odom(x=2.34, y=-1.12, yaw_rad=math.pi / 2.0, vx=0.22, wz=-0.15)
        srv.push_scan(front_m=0.85, left_m=1.40, right_m=2.10)
        srv.push_battery(voltage=12.15, percentage=0.84, current=-1.2)
        srv.push_hardware_status()

        assert _wait_until(
            lambda: all(
                client.get_status()[k] is not None
                for k in ("odom", "lidar", "battery", "hardware_status")
            )
        )
        st2 = client.get_status()
        assert st2["odom"]["measured"] is True
        assert abs(st2["odom"]["x"] - 2.34) < 0.01
        assert abs(st2["odom"]["y"] - (-1.12)) < 0.01
        assert abs(st2["odom"]["yaw_deg"] - 90.0) < 0.5
        assert abs(st2["lidar"]["front_min"] - 0.85) < 0.02
        assert abs(st2["lidar"]["left_min"] - 1.40) < 0.02
        assert abs(st2["lidar"]["right_min"] - 2.10) < 0.02
        assert abs(st2["battery"]["voltage_v"] - 12.15) < 0.01
        assert abs(st2["battery"]["percentage"] - 84.0) < 0.2
        assert st2["hardware_status"]["gpio_driver"] == "RPi.GPIO"
        assert abs(st2["hardware_status"]["cpu_temp_c"] - 48.6) < 0.1

        # 5. Phat /cmd_vel (geometry_msgs/msg/Twist) + kiem chung dead-man auto-stop!
        assert client.publish_cmd_vel(0.25, 0.40, duration_s=0.20) is True
        assert _wait_until(
            lambda: sum(1 for p in srv.received_publishes if p.get("topic") == "/cmd_vel") >= 2,
            timeout_s=1.5,
        )
        cmd_vels = [p for p in srv.received_publishes if p.get("topic") == "/cmd_vel"]
        assert cmd_vels[0]["type"] == "geometry_msgs/msg/Twist"
        assert abs(cmd_vels[0]["msg"]["linear"]["x"] - 0.25) < 1e-4
        assert abs(cmd_vels[0]["msg"]["angular"]["z"] - 0.40) < 1e-4
        # Dead-man timer phai tu dong gui phanh (0.0, 0.0)!
        assert cmd_vels[-1]["msg"]["linear"]["x"] == 0.0
        assert cmd_vels[-1]["msg"]["angular"]["z"] == 0.0

        # 6. Phat Nav2 /goal_pose (geometry_msgs/msg/PoseStamped)
        assert client.publish_nav2_goal(3.5, -2.0, math.pi / 2.0, frame_id="map") is True
        assert _wait_until(lambda: any(p.get("topic") == "/goal_pose" for p in srv.received_publishes))
        nav_pkt = [p for p in srv.received_publishes if p.get("topic") == "/goal_pose"][-1]
        assert nav_pkt["type"] == "geometry_msgs/msg/PoseStamped"
        assert nav_pkt["msg"]["header"]["frame_id"] == "map"
        assert abs(nav_pkt["msg"]["pose"]["position"]["x"] - 3.5) < 1e-3
        assert abs(nav_pkt["msg"]["pose"]["orientation"]["z"] - math.sin(math.pi / 4.0)) < 1e-4
        assert abs(nav_pkt["msg"]["pose"]["orientation"]["w"] - math.cos(math.pi / 4.0)) < 1e-4

        # 7. Servo soft-limit clamping + NaN guard
        assert client.publish_servo(float("nan"), 90.0) is False
        assert client.publish_servo(220.0, 5.0) is True
        assert _wait_until(lambda: any(p.get("topic") == "/lumi/cmd/servo" for p in srv.received_publishes))
        servo_pkt = [p for p in srv.received_publishes if p.get("topic") == "/lumi/cmd/servo"][-1]
        servo_data = json.loads(servo_pkt["msg"]["data"])
        assert servo_data == {"pan": 165.0, "tilt": 30.0}

        # 8. E-STOP phanh tuc thi + gui Bool(True)
        assert client.publish_estop(True) is True
        assert _wait_until(lambda: any(p.get("topic") == "/lumi/cmd/estop" for p in srv.received_publishes))
        estop_pkt = [p for p in srv.received_publishes if p.get("topic") == "/lumi/cmd/estop"][-1]
        assert estop_pkt["msg"]["data"] is True

        # 9. Disconnect xoa sach telemetry (khong luu du lieu cu)
        st_off = client.disconnect(send_stop=True)
        assert st_off["connected"] is False
        assert st_off["odom"] is None
        assert st_off["lidar"] is None
        assert st_off["battery"] is None
        assert st_off["discovered_topics"] == []
    finally:
        client.disconnect(send_stop=False)
        srv.stop()


def test_hardware_hal_core_safety_watchdog_and_pins():
    hal_mod = _load_hal_module()
    pins = hal_mod.load_hardware_pins(os.path.join(ROOT, "config", "hardware_pins.yaml"))
    assert pins["pan_gpio"] == 12
    assert pins["tilt_gpio"] == 13
    assert pins["network_led_gpio"] == 23
    assert pins["ros_active_led_gpio"] == 24
    assert pins["speech_active_led_gpio"] == 25
    assert pins["ina219_address"] == 0x40

    core = hal_mod.HardwareHALCore(pin_config=pins, max_linear_mps=0.50, max_angular_rps=1.80, watchdog_timeout_s=0.60)

    # Clamp van toc qua nguong & NaN
    assert core.apply_velocity(2.5, -5.0, now_ts=10.0) == (0.50, -1.80)
    assert core.apply_velocity(float("nan"), float("inf"), now_ts=10.1) == (0.0, 0.0)

    # Watchdog 600ms tu dong dung xe khi mat mang
    assert core.translate_move_action("forward", now_ts=20.0) == (0.18, 0.0)
    vx1, wz1, tripped1 = core.check_watchdog(now_ts=20.4)
    assert (vx1, wz1, tripped1) == (0.18, 0.0, False)
    vx2, wz2, tripped2 = core.check_watchdog(now_ts=20.75)
    assert (vx2, wz2, tripped2) == (0.0, 0.0, True)
    assert core.watchdog_trips == 1

    # Khoa E-STOP chan moi lenh van dong
    core.set_estop(True)
    assert core.apply_velocity(0.25, 0.30, now_ts=21.0) == (0.0, 0.0)
    core.set_estop(False)
    assert core.apply_velocity(0.25, 0.30, now_ts=21.5) == (0.25, 0.30)

    # Servo soft-limits theo hardware_pins.yaml (pan 0..180, tilt 45..135) & 50Hz PWM duty
    assert core.clamp_servo(250.0, 10.0) == (180.0, 45.0)
    assert core.clamp_servo(-20.0, 170.0) == (0.0, 135.0)
    assert hal_mod.HardwareHALCore.angle_to_pwm_duty(0.0) == 2.5
    assert hal_mod.HardwareHALCore.angle_to_pwm_duty(90.0) == 7.5
    assert hal_mod.HardwareHALCore.angle_to_pwm_duty(180.0) == 12.5

    # Quaternion Nav2 chuan don vi
    pose = hal_mod.HardwareHALCore.build_nav2_pose(1.5, -2.5, math.pi / 3.0, "map")
    q_norm = pose["qx"] ** 2 + pose["qy"] ** 2 + pose["qz"] ** 2 + pose["qw"] ** 2
    assert abs(q_norm - 1.0) < 1e-4


def test_ros2_hardware_http_api_live_e2e(tmp_path):
    from lumi_os.runtime.flight_recorder import RobotFlightRecorder
    from lumi_os.server import app as srv_app

    ros_srv = LocalMockROSBridgeServer()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv_app.Handler)
    port = httpd.server_address[1]
    t_http = threading.Thread(target=httpd.serve_forever, daemon=True)
    t_http.start()

    orig_fr = srv_app.CONVERSATION_ENGINE.flight_recorder
    orig_iso = getattr(srv_app.CONVERSATION_ENGINE, "_isolated_signature_db", False)
    srv_app.CONVERSATION_ENGINE.flight_recorder = RobotFlightRecorder(db_path=str(tmp_path / "fr_v14.db"))
    srv_app.CONVERSATION_ENGINE._isolated_signature_db = True

    def _req(method: str, path: str, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5.0)
        headers = {}
        payload = None
        if body is not None:
            payload = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        conn.close()
        return resp.status, json.loads(raw)

    try:
        srv_app.GLOBAL_ROBOT_ARBITER.release_emergency_stop()

        # 1. Connect via REST API
        code, data = _req("POST", "/api/ros2/hardware/connect", {"host": "127.0.0.1", "port": ros_srv.port})
        assert code == 200 and data["success"] is True and data["connected"] is True

        # 2. Push telemetry & read GET /api/ros2/hardware/status?refresh_topics=1
        ros_srv.push_odom(x=0.75, y=1.10, yaw_rad=0.0, vx=0.15, wz=0.0)
        ros_srv.push_scan(front_m=1.25, left_m=1.80, right_m=2.00)
        ros_srv.push_battery(voltage=11.9, percentage=0.72)
        assert _wait_until(lambda: srv_app.ROS2_HW_CLIENT.get_status()["odom"] is not None)

        code, st = _req("GET", "/api/ros2/hardware/status?refresh_topics=1")
        assert code == 200 and st["connected"] is True
        assert "/cmd_vel" in st["discovered_topics"]
        assert abs(st["odom"]["x"] - 0.75) < 0.01
        assert abs(st["lidar"]["front_min"] - 1.25) < 0.02
        assert abs(st["battery"]["percentage"] - 72.0) < 0.2

        # 3. Direct /cmd_vel & invalid NaN rejection
        code_bad, _ = _req("POST", "/api/ros2/hardware/cmd_vel", {"linear_x": "not_a_number"})
        assert code_bad == 400
        code_v, d_v = _req("POST", "/api/ros2/hardware/cmd_vel", {"linear_x": 0.20, "angular_z": 0.15, "duration_s": 0.0})
        assert code_v == 200 and d_v["dispatched"] is True

        # 4. Existing /api/robot/move forward ALSO publishes real /cmd_vel Twist!
        before_cnt = sum(1 for p in ros_srv.received_publishes if p.get("topic") == "/cmd_vel")
        code_m, d_m = _req("POST", "/api/robot/move", {"action": "forward", "duration_s": 0.2})
        assert code_m == 200 and d_m["dispatched_real_ros2"] is True
        assert _wait_until(
            lambda: sum(1 for p in ros_srv.received_publishes if p.get("topic") == "/cmd_vel") > before_cnt
        )

        # 5. Direct Nav2 /goal_pose & A* dispatch_3d ALSO publishes real /goal_pose PoseStamped!
        code_n, d_n = _req("POST", "/api/ros2/hardware/nav2_goal", {"x": 2.0, "y": -1.0, "yaw": 0.5})
        assert code_n == 200 and d_n["dispatched"] is True
        code_a, d_a = _req("POST", "/api/planner/astar", {"world": "hpc", "start": "origin", "goal": "library", "dispatch_3d": True})
        assert code_a == 200 and d_a.get("dispatched_real_ros2") is True

        # 6. Servo API
        code_s, d_s = _req("POST", "/api/ros2/hardware/servo", {"pan": 115, "tilt": 75})
        assert code_s == 200 and d_s["dispatched"] is True

        # 7. E-STOP locks /cmd_vel & /nav2_goal with HTTP 409!
        code_e, _ = _req("POST", "/api/robot/estop", {"reason": "v14 test estop"})
        assert code_e == 200
        code_blk1, _ = _req("POST", "/api/ros2/hardware/cmd_vel", {"linear_x": 0.2, "angular_z": 0.0})
        code_blk2, _ = _req("POST", "/api/ros2/hardware/nav2_goal", {"x": 1.0, "y": 1.0})
        assert code_blk1 == 409
        assert code_blk2 == 409

        # 8. Disconnect cleanly
        code_d, d_d = _req("POST", "/api/ros2/hardware/disconnect", {})
        assert code_d == 200 and d_d["connected"] is False
    finally:
        srv_app.ROS2_HW_CLIENT.disconnect(send_stop=False)
        srv_app.GLOBAL_ROBOT_ARBITER.release_emergency_stop()
        srv_app.CONVERSATION_ENGINE.flight_recorder = orig_fr
        srv_app.CONVERSATION_ENGINE._isolated_signature_db = orig_iso
        httpd.shutdown()
        httpd.server_close()
        ros_srv.stop()


def test_ros2_hardware_ui_contract_and_artifacts():
    html_path = os.path.join(ROOT, "web", "dialogue_1on1.html")
    with open(html_path, "r", encoding="utf-8") as fh:
        html = fh.read()
    for token in (
        'data-subtab="hardware"',
        'data-subpane="hardware" hidden',
        'id="hwRosConnBadge"',
        'id="hwRosHostInput"',
        'id="hwRosPortInput"',
        'id="hwRosConnectBtn"',
        'id="hwRosDisconnectBtn"',
        'id="hwRosOdomVal"',
        'id="hwRosLidarVal"',
        'id="hwRosBatteryVal"',
        'data-hw-vel="forward"',
        'id="hwNavSendBtn"',
        'id="hwServoPanRange"',
        'id="hwServoTiltRange"',
    ):
        assert token in html, f"Thieu thanh phan UI ROS 2 that: {token}"

    assert os.path.isfile(_HAL_PATH)
    assert os.path.isfile(os.path.join(ROOT, "robot", "src", "lumi_core", "launch", "real_hardware_bringup.launch.py"))
    assert os.path.isfile(os.path.join(ROOT, "scripts", "start_real_ros2_robot.sh"))
    with open(os.path.join(ROOT, "robot", "src", "lumi_core", "setup.py"), "r", encoding="utf-8") as sf:
        assert "hardware_hal_node = lumi_core.nodes.hardware_hal_node:main" in sf.read()
