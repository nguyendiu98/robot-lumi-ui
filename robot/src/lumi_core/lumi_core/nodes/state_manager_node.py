"""state_manager_node: giữ trạng thái, bật/tắt thu âm theo trạng thái."""
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import Bool, String

from lumi_core.common import protocol
from lumi_core.common.runner import run_node
from lumi_core.common.state_logic import StateMachine

QOS_LATCHED = QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=1,
                         reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)


class StateManagerNode(Node):
    def __init__(self):
        super().__init__('state_manager_node')
        self.declare_parameter('thinking_timeout_s', 20.0)
        self.declare_parameter('listening_timeout_s', 20.0)
        self.declare_parameter('error_hold_s', 6.0)
        self.declare_parameter('speaking_timeout_s', 65.0)
        self._sm = StateMachine(
            thinking_timeout_s=float(self.get_parameter('thinking_timeout_s').value),
            listening_timeout_s=float(self.get_parameter('listening_timeout_s').value),
            error_hold_s=float(self.get_parameter('error_hold_s').value),
            speaking_timeout_s=float(self.get_parameter('speaking_timeout_s').value))
        self._mode = 'qa'

        self._pub_state = self.create_publisher(String, '/lumi/state', QOS_LATCHED)
        self._pub_mic = self.create_publisher(Bool, '/lumi/audio/mic_enable', QOS_LATCHED)

        self.create_subscription(String, '/lumi/audio/vad', self._on_vad, 10)
        self.create_subscription(String, '/lumi/audio/utterance', self._on_utterance, 10)
        self.create_subscription(String, '/lumi/stt/result', self._on_stt, 10)
        self.create_subscription(String, '/lumi/dialogue/reply', self._on_reply, 10)
        self.create_subscription(String, '/lumi/player/status', self._on_player, 10)
        self.create_subscription(String, '/lumi/cmd/mode', self._on_mode, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)
        self.create_timer(1.0, self._on_timer)

        self._publish()
        self.get_logger().info('state_manager sẵn sàng, trạng thái %s' % self._sm.state)

    # ---- tiện ích ----
    def _publish(self):
        s = String()
        s.data = protocol.dumps(protocol.make_state(self._sm.state, mode=self._mode))
        self._pub_state.publish(s)
        m = Bool()
        m.data = self._sm.mic_enabled
        self._pub_mic.publish(m)

    def _apply(self, event):
        before = self._sm.state
        if self._sm.handle(event):
            self.get_logger().info('%s -> %s (sự kiện %s)' % (before, self._sm.state, event))
            self._publish()

    def _parse(self, kind, text):
        try:
            return protocol.validate(kind, protocol.loads(text))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('bỏ thông điệp %s: %s' % (kind, exc))
            return None

    # ---- callback ----
    def _on_vad(self, msg):
        d = self._parse('vad', msg.data)
        if d is None:
            return
        if d['speech']:
            self._apply('vad_start')
        elif d.get('discard'):
            self._apply('vad_discard')

    def _on_utterance(self, msg):
        if self._parse('utterance', msg.data) is not None:
            self._apply('utterance')

    def _on_stt(self, msg):
        d = self._parse('stt_result', msg.data)
        if d is not None and (d.get('error') or not str(d.get('text') or '').strip()):
            self._apply('error')

    def _on_reply(self, msg):
        d = self._parse('reply', msg.data)
        if d is not None and d.get('error'):
            self._apply('error')

    def _on_player(self, msg):
        d = self._parse('player_status', msg.data)
        if d is not None:
            self._apply('player_' + d['status'])

    def _on_mode(self, msg):
        d = self._parse('cmd_mode', msg.data)
        if d is not None:
            self._mode = d['mode']
            self._publish()

    def _on_estop(self, msg):
        if msg.data:
            self.get_logger().warn('DỪNG KHẨN')
            self._apply('estop')

    def _on_timer(self):
        before = self._sm.state
        if self._sm.check_timeout():
            self.get_logger().warn('quá hạn: %s -> %s' % (before, self._sm.state))
            self._publish()


def main(args=None):
    run_node(StateManagerNode, args)
