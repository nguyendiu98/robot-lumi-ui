"""Khung chạy chung cho mọi node (cần rclpy; KHÔNG import từ test đơn vị)."""
import rclpy

try:
    from rclpy.executors import ExternalShutdownException
except ImportError:  # bản ROS 2 cũ hơn
    class ExternalShutdownException(Exception):
        pass


def run_node(node_cls, args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = node_cls()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
