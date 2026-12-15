"""stt_node: nhận thông điệp utterance, gọi adapter STT bất đồng bộ, phát stt/result (tài liệu 07, mục 7.6)."""
import os
import queue
import threading
import time
from rclpy.node import Node
from std_msgs.msg import Bool, String

from lumi_core.adapters.factory import build_stt
from lumi_core.adapters.stt_base import SttError
from lumi_core.common import protocol
from lumi_core.common.phrases import normalize_lang
from lumi_core.common.runner import run_node


class SttNode(Node):
    def __init__(self):
        super().__init__('stt_node')
        default_provider = (os.getenv('STT_PROVIDER') or 'cloud').strip()
        self.declare_parameter('stt_provider', default_provider)
        self._provider = str(self.get_parameter('stt_provider').value).strip() or default_provider

        try:
            self._stt = build_stt(self._provider)
        except Exception as e:
            self.get_logger().error('Lỗi khởi tạo STT (%s): %s' % (self._provider, e))
            self._stt = None

        self._pub = self.create_publisher(String, '/lumi/stt/result', 10)
        self._task_queue = queue.Queue(maxsize=10)
        self._epoch_lock = threading.Lock()
        self._cancel_epoch = 0
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        self.create_subscription(String, '/lumi/audio/utterance', self._on_utterance, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)
        self.get_logger().info('stt_node khởi động (async worker), nhà cung cấp: %s' % self._provider)

    def _on_estop(self, msg: Bool):
        if msg.data:
            with self._epoch_lock:
                self._cancel_epoch += 1
            while not self._task_queue.empty():
                try:
                    self._task_queue.get_nowait()
                except queue.Empty:
                    break
            self.get_logger().warn('Lệnh dừng khẩn E-Stop: đã hủy hàng đợi STT.')

    def _on_utterance(self, msg: String):
        try:
            d = protocol.validate('utterance', protocol.loads(msg.data))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('Bỏ thông điệp utterance sai khuôn dạng: %s' % exc)
            return

        with self._epoch_lock:
            epoch = self._cancel_epoch
        try:
            self._task_queue.put_nowait((epoch, d))
        except queue.Full:
            self.get_logger().error('Hàng đợi STT bị đầy, bỏ qua lượt: %s' % d.get('id'))

    def _worker_loop(self):
        while not self._stop_event.is_set():
            try:
                epoch, d = self._task_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            with self._epoch_lock:
                if epoch != self._cancel_epoch:
                    continue

            turn_id = d['id']
            wav_path = d['path']
            t0 = d.get('t0')
            t1 = d.get('t1')

            if not self._stt:
                err = f'Chưa cấu hình nhà cung cấp STT {self._provider}'
                self.get_logger().error(err)
                self._publish_result(turn_id, '', 'vi', 0.0, t0, t1, time.time(), error=err)
                continue

            self.get_logger().info('Đang phiên âm: id=%s, path=%s' % (turn_id, wav_path))
            try:
                res = self._stt.transcribe(wav_path, lang_hints=['vi', 'en', 'ja', 'ko', 'zh'])
                with self._epoch_lock:
                    if epoch != self._cancel_epoch:
                        continue
                t2 = time.time()
                norm_lang = normalize_lang(res.lang)
                self.get_logger().info('Phiên âm xong: "%s" (%s, conf=%.2f)' % (res.text, norm_lang, res.conf))
                self._publish_result(turn_id, res.text, norm_lang, res.conf, t0, t1, t2)
            except SttError as e:
                with self._epoch_lock:
                    if epoch != self._cancel_epoch:
                        continue
                self.get_logger().error('Lỗi phiên âm STT: %s' % e)
                self._publish_result(turn_id, '', 'vi', 0.0, t0, t1, time.time(), error=str(e))
            except Exception as e:
                with self._epoch_lock:
                    if epoch != self._cancel_epoch:
                        continue
                self.get_logger().error('Ngoại lệ khi gọi STT: %s' % e)
                self._publish_result(turn_id, '', 'vi', 0.0, t0, t1, time.time(), error=str(e))

    def _publish_result(self, turn_id, text, lang, conf, t0, t1, t2, error=None):
        payload = protocol.make_stt_result(
            turn_id=turn_id,
            text=text,
            lang=lang,
            conf=conf,
            provider=self._provider,
            t0=t0,
            t1=t1,
            t2=t2,
            error=error
        )
        out = String()
        out.data = protocol.dumps(payload)
        self._pub.publish(out)

    def destroy_node(self):
        self._stop_event.set()
        return super().destroy_node()


def main(args=None):
    run_node(SttNode, args)
