"""mqtt_bridge_node: cầu nối ROS 2 <-> Mosquitto MQTT, gửi lượt hội thoại, telemetry và nhận lệnh (tài liệu 09)."""
import os
import json
import time
import threading
from typing import Dict, Any

from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String, Bool

from lumi_core.common import protocol
from lumi_core.common.runner import run_node

QOS_LATCHED = QoSProfile(
    history=HistoryPolicy.KEEP_LAST,
    depth=1,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)


def normalize_status_payload(raw_json: str, robot_id: str) -> str:
    """Đảm bảo mọi bản tin /lumi/state chuyển lên MQTT luôn có online=True và robot_id (khắc phục lỗi C3)."""
    try:
        obj = json.loads(raw_json)
        if not isinstance(obj, dict):
            obj = {'state': str(raw_json)}
    except Exception:
        obj = {'state': str(raw_json)}
    obj.setdefault('online', True)
    obj['robot_id'] = robot_id
    return json.dumps(obj, ensure_ascii=False)


def parse_estop_payload(payload_str: str) -> bool:
    """Phân tích lệnh /cmd/estop từ MQTT: hỗ trợ {"stop": false} để mở khóa E-Stop (khắc phục lỗi C4)."""
    text = (payload_str or '').strip()
    if not text:
        return True
    low = text.lower()
    if low in ('0', 'false', 'off', 'unlock', 'release'):
        return False
    if low in ('1', 'true', 'on', 'stop', 'lock'):
        return True
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and 'stop' in obj:
            return bool(obj['stop'])
        if isinstance(obj, bool):
            return obj
    except Exception:
        pass
    return True


def is_mqtt_connect_success(rc) -> bool:
    """Kiểm tra mã kết nối MQTT thành công cho cả paho-mqtt 1.x (int) và 2.x (ReasonCode)."""
    if hasattr(rc, 'is_failure'):
        return not bool(rc.is_failure)
    try:
        return int(rc) == 0
    except (TypeError, ValueError):
        return False


class MqttBridgeNode(Node):
    TURN_TTL_S = 120.0

    def __init__(self):
        super().__init__('mqtt_bridge_node')
        self.declare_parameter('robot_id', os.getenv('ROBOT_ID', 'lumi-01'))
        self.declare_parameter('mqtt_host', os.getenv('MQTT_HOST', 'localhost'))
        self.declare_parameter('mqtt_port', int(os.getenv('MQTT_PORT', '1883') or '1883'))
        self.declare_parameter('mqtt_user', os.getenv('MQTT_USER', 'lumi-01'))
        self.declare_parameter('mqtt_password', os.getenv('MQTT_PASSWORD', ''))
        self.declare_parameter('outbox_path', os.path.expanduser('~/.lumi/outbox.jsonl'))

        self._robot_id = str(self.get_parameter('robot_id').value).strip() or os.getenv('ROBOT_ID', 'lumi-01')
        self._host = str(self.get_parameter('mqtt_host').value).strip() or os.getenv('MQTT_HOST', 'localhost')
        self._port = int(self.get_parameter('mqtt_port').value)
        self._user = str(self.get_parameter('mqtt_user').value).strip() or os.getenv('MQTT_USER', 'lumi-01')
        # Ưu tiên biến môi trường nếu YAML để trống (tránh ghi cứng mật khẩu trong lumi.yaml)
        self._pw = str(self.get_parameter('mqtt_password').value) or os.getenv('MQTT_PASSWORD', '')
        self._outbox_path = str(self.get_parameter('outbox_path').value)
        outbox_dir = os.path.dirname(os.path.abspath(self._outbox_path))
        if outbox_dir:
            os.makedirs(outbox_dir, exist_ok=True)

        self._active_turns: Dict[str, Dict[str, Any]] = {}
        self._turns_lock = threading.Lock()
        self._outbox_lock = threading.Lock()
        self._mqtt = None
        self._connected = False
        self._last_telemetry_ts = 0.0

        # ROS 2 Publishers & Subscriptions
        self._pub_cmd_mode = self.create_publisher(String, '/lumi/cmd/mode', 10)
        self._pub_cmd_say = self.create_publisher(String, '/lumi/cmd/say', 10)
        self._pub_cmd_estop = self.create_publisher(Bool, '/lumi/cmd/estop', 10)
        self._pub_cmd_nav = self.create_publisher(String, '/lumi/cmd/nav_goal', 10)
        self._pub_cmd_gesture = self.create_publisher(String, '/lumi/cmd/gesture', 10)

        self.create_subscription(String, '/lumi/state', self._on_ros_state, QOS_LATCHED)
        self.create_subscription(String, '/lumi/heartbeat', self._on_ros_heartbeat, 10)
        self.create_subscription(String, '/lumi/stt/result', self._on_stt_result, 10)
        self.create_subscription(String, '/lumi/dialogue/reply', self._on_dialogue_reply, 10)
        self.create_subscription(String, '/lumi/tts/audio', self._on_tts_audio, 10)
        self.create_subscription(String, '/lumi/player/status', self._on_player_status, 10)

        self._init_mqtt()
        self.create_timer(1.0, self._check_connection_and_flush_outbox)
        self.get_logger().info('mqtt_bridge_node khởi động cho robot_id: %s, broker: %s:%s' % (self._robot_id, self._host, self._port))

    def _init_mqtt(self):
        try:
            import paho.mqtt.client as mqtt
            try:
                # paho-mqtt 2.x
                self._mqtt = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self._robot_id)
            except AttributeError:
                # paho-mqtt 1.x
                self._mqtt = mqtt.Client(client_id=self._robot_id)

            if self._user:
                self._mqtt.username_pw_set(self._user, self._pw)

            # Last Will: khi robot mất mạng đột ngột, broker tự phát online=False
            will_payload = json.dumps({'online': False, 'robot_id': self._robot_id})
            self._mqtt.will_set(f'lumi/{self._robot_id}/status', will_payload, qos=1, retain=True)

            self._mqtt.on_connect = self._on_mqtt_connect
            self._mqtt.on_disconnect = self._on_mqtt_disconnect
            self._mqtt.on_message = self._on_mqtt_message

            self._mqtt.connect_async(self._host, self._port, keepalive=30)
            self._mqtt.loop_start()
        except Exception as e:
            self.get_logger().warn('Chưa thể kết nối tới Mosquitto MQTT: %s' % e)

    def _on_mqtt_connect(self, client, userdata, flags, rc, *args):
        if not is_mqtt_connect_success(rc):
            self._connected = False
            self.get_logger().error('Kết nối MQTT broker bị từ chối (rc=%s). Kiểm tra thông tin đăng nhập/ACL.' % rc)
            return
        self._connected = True
        self.get_logger().info('Đã kết nối thành công tới MQTT broker.')
        # Báo online retain
        status_payload = json.dumps({'online': True, 'state': 'IDLE', 'robot_id': self._robot_id})
        self._mqtt.publish(f'lumi/{self._robot_id}/status', status_payload, qos=1, retain=True)
        # Đăng ký nhận lệnh từ dashboard
        self._mqtt.subscribe(f'lumi/{self._robot_id}/cmd/#', qos=1)
        self._flush_outbox()

    def _on_mqtt_disconnect(self, client, userdata, *args):
        self._connected = False
        reason = args[1] if len(args) >= 2 else (args[0] if args else 'unknown')
        self.get_logger().warn('Mất kết nối MQTT broker (reason=%s).' % reason)

    def _on_mqtt_message(self, client, userdata, msg):
        topic = msg.topic
        payload_str = msg.payload.decode('utf-8', errors='ignore')
        self.get_logger().info('Nhận lệnh MQTT [%s]: %s' % (topic, payload_str))

        if topic.endswith('/cmd/mode'):
            out = String()
            out.data = payload_str
            self._pub_cmd_mode.publish(out)
        elif topic.endswith('/cmd/say'):
            out = String()
            out.data = payload_str
            self._pub_cmd_say.publish(out)
        elif topic.endswith('/cmd/estop'):
            out = Bool()
            out.data = parse_estop_payload(payload_str)
            self._pub_cmd_estop.publish(out)
        elif topic.endswith('/cmd/nav_goal'):
            out = String()
            out.data = payload_str
            self._pub_cmd_nav.publish(out)
        elif topic.endswith('/cmd/gesture'):
            out = String()
            out.data = payload_str
            self._pub_cmd_gesture.publish(out)

    def _on_ros_state(self, msg: String):
        if self._connected and self._mqtt:
            enriched = normalize_status_payload(msg.data, self._robot_id)
            self._mqtt.publish(f'lumi/{self._robot_id}/status', enriched, qos=1, retain=True)

    def _on_ros_heartbeat(self, msg: String):
        now = time.monotonic()
        if now - self._last_telemetry_ts >= 10.0 and self._connected and self._mqtt:
            self._last_telemetry_ts = now
            self._mqtt.publish(f'lumi/{self._robot_id}/telemetry', msg.data, qos=0)

    def _prune_stale_turns(self):
        cutoff = time.monotonic() - self.TURN_TTL_S
        stale = [k for k, v in self._active_turns.items() if v.get('_created_mono', 0.0) < cutoff]
        for k in stale:
            self._active_turns.pop(k, None)

    def _on_stt_result(self, msg: String):
        try:
            d = protocol.loads(msg.data)
        except protocol.ProtocolError:
            return
        tid = d.get('id')
        if tid:
            with self._turns_lock:
                self._prune_stale_turns()
                slot = self._active_turns.setdefault(tid, {'_created_mono': time.monotonic()})
                slot['stt'] = d

    def _on_dialogue_reply(self, msg: String):
        try:
            d = protocol.loads(msg.data)
        except protocol.ProtocolError:
            return
        tid = d.get('id')
        if tid:
            with self._turns_lock:
                self._prune_stale_turns()
                slot = self._active_turns.setdefault(tid, {'_created_mono': time.monotonic()})
                slot['reply'] = d

    def _on_tts_audio(self, msg: String):
        try:
            d = protocol.loads(msg.data)
        except protocol.ProtocolError:
            return
        tid = d.get('id')
        if tid:
            with self._turns_lock:
                slot = self._active_turns.get(tid)
                if slot is not None:
                    slot['t4'] = d.get('t4')

    def _on_player_status(self, msg: String):
        try:
            d = protocol.loads(msg.data)
        except protocol.ProtocolError:
            return
        tid = d.get('id')
        status = d.get('status')
        if not tid:
            return

        if status == 'started':
            with self._turns_lock:
                slot = self._active_turns.get(tid)
                if slot is not None:
                    slot['t5_start'] = d.get('t5') or time.time()
            return

        if status != 'finished':
            if status == 'error':
                with self._turns_lock:
                    self._active_turns.pop(tid, None)
            return

        with self._turns_lock:
            turn_info = self._active_turns.pop(tid, None)

        # Bỏ qua các lệnh cmd/say không có STT/Reply (tránh ghi bản ghi hội thoại rỗng lên DB)
        if not turn_info or (not turn_info.get('stt') and not turn_info.get('reply')):
            return

        stt = turn_info.get('stt') or {}
        reply = turn_info.get('reply') or {}

        t1 = stt.get('t1') or 0.0
        t2 = stt.get('t2') or 0.0
        t3 = reply.get('t3') or 0.0
        t4 = turn_info.get('t4') or 0.0
        t5_start = turn_info.get('t5_start') or d.get('t5') or time.time()
        t5_end = d.get('t5') or time.time()

        turn_msg = {
            'v': 1,
            'turn_uid': tid,
            'robot_id': self._robot_id,
            'ts': t5_end,
            'mode': reply.get('mode', 'qa'),
            'lang_in': stt.get('lang', 'vi'),
            'text_in': stt.get('text', ''),
            'lang_out': reply.get('lang', 'vi'),
            'text_out': reply.get('text', ''),
            'intent': reply.get('intent', 'campus_info'),
            'kb_ids': reply.get('kb_ids', []),
            'providers': {'stt': stt.get('provider'), 'llm': reply.get('provider')},
            'latency_ms': {
                'stt': max(0, round((t2 - t1) * 1000)) if t2 and t1 else 0,
                'llm': max(0, round((t3 - t2) * 1000)) if t3 and t2 else 0,
                'tts': max(0, round((t4 - t3) * 1000)) if t4 and t3 else 0,
                'total': max(0, round((t5_start - t1) * 1000)) if t5_start and t1 else 0,
            }
        }
        self._send_turn(turn_msg)

    def _send_turn(self, turn_msg: Dict[str, Any]):
        payload = json.dumps(turn_msg, ensure_ascii=False)
        if self._connected and self._mqtt:
            try:
                res = self._mqtt.publish(f'lumi/{self._robot_id}/turn', payload, qos=1)
                if res.rc == 0:
                    self.get_logger().info('Đã gửi bản tin turn qua MQTT: %s' % turn_msg['turn_uid'])
                    return
            except Exception as e:
                self.get_logger().warn('Lỗi publish MQTT: %s' % e)

        # Mất mạng -> đệm vào outbox (tài liệu 09 mục 3)
        self._buffer_outbox(payload)

    def _buffer_outbox(self, line: str):
        with self._outbox_lock:
            try:
                with open(self._outbox_path, 'a', encoding='utf-8') as f:
                    f.write(line + '\n')
                self.get_logger().info('Đã đệm bản tin turn vào outbox: %s' % self._outbox_path)
            except Exception as e:
                self.get_logger().error('Lỗi ghi outbox: %s' % e)

    def _flush_outbox(self):
        if not self._connected or not self._mqtt:
            return
        with self._outbox_lock:
            if not os.path.isfile(self._outbox_path):
                return
            try:
                with open(self._outbox_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                if not lines:
                    return

                remaining = []
                sent_count = 0
                for line in lines:
                    line_str = line.strip()
                    if not line_str:
                        continue
                    res = self._mqtt.publish(f'lumi/{self._robot_id}/turn', line_str, qos=1)
                    if res.rc != 0:
                        remaining.append(line)
                    else:
                        sent_count += 1

                tmp_path = self._outbox_path + '.tmp'
                with open(tmp_path, 'w', encoding='utf-8') as f:
                    f.writelines(remaining)
                os.replace(tmp_path, self._outbox_path)
                if sent_count > 0:
                    self.get_logger().info('Đã gửi bù outbox (%d gửi thành công, %d còn lại).' % (sent_count, len(remaining)))
            except Exception as e:
                self.get_logger().warn('Lỗi gửi bù outbox: %s' % e)

    def _check_connection_and_flush_outbox(self):
        if self._connected:
            self._flush_outbox()

    def destroy_node(self):
        if self._mqtt is not None:
            try:
                self._mqtt.loop_stop()
                self._mqtt.disconnect()
            except Exception:
                pass
            self._mqtt = None
        return super().destroy_node()


def main(args=None):
    run_node(MqttBridgeNode, args)
