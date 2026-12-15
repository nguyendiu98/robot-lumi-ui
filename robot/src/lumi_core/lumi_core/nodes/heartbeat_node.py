"""heartbeat_node: báo còn sống mỗi giây (dùng time.monotonic và thu thập CPU/RAM thực)."""
import time

from rclpy.node import Node
from std_msgs.msg import String

from lumi_core.common import protocol
from lumi_core.common.runner import run_node

try:
    import psutil
except ImportError:
    psutil = None


def read_cpu_temp_c():
    try:
        with open('/sys/class/thermal/thermal_zone0/temp') as f:
            return round(int(f.read().strip()) / 1000.0, 1)
    except (OSError, ValueError):
        return None


def read_system_usage():
    if psutil is None:
        return None, None
    try:
        return round(float(psutil.cpu_percent(interval=None)), 1), round(float(psutil.virtual_memory().percent), 1)
    except Exception:
        return None, None


class HeartbeatNode(Node):
    def __init__(self):
        super().__init__('heartbeat_node')
        self.declare_parameter('period_s', 1.0)
        self.declare_parameter('label', 'core')
        period = float(self.get_parameter('period_s').value)
        self._label = str(self.get_parameter('label').value)
        self._start = time.monotonic()
        self._pub = self.create_publisher(String, '/lumi/heartbeat', 10)
        self.create_timer(period, self._tick)
        self.get_logger().info('heartbeat chạy, chu kỳ %.1fs' % period)

    def _tick(self):
        payload = protocol.make_heartbeat(
            self._label,
            cpu_temp_c=read_cpu_temp_c(),
            uptime_s=max(0, int(time.monotonic() - self._start)),
        )
        cpu_pct, ram_pct = read_system_usage()
        if cpu_pct is not None:
            payload['cpu_pct'] = cpu_pct
        if ram_pct is not None:
            payload['ram_pct'] = ram_pct
        msg = String()
        msg.data = protocol.dumps(payload)
        self._pub.publish(msg)


def main(args=None):
    run_node(HeartbeatNode, args)
