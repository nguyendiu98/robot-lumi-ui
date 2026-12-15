"""tts_node: nhận reply hoặc cmd/say, gọi adapter TTS bất đồng bộ, phát tts/audio (tài liệu 07, mục 7.7)."""
import os
import re
import time
import queue
import tempfile
import threading
from rclpy.node import Node
from std_msgs.msg import Bool, String

from lumi_core.adapters.factory import build_tts
from lumi_core.adapters.tts_base import TtsError
from lumi_core.common import protocol
from lumi_core.common.phrases import normalize_lang
from lumi_core.common.audio_utils import cleanup_audio_files
from lumi_core.common.runner import run_node

_SAFE_ID_RE = re.compile(r'[^A-Za-z0-9_-]+')


def sanitize_turn_id(turn_id: str) -> str:
    """Chặn lỗ hổng Path Traversal (C5) khi tạo tên tệp WAV từ turn_id."""
    cleaned = _SAFE_ID_RE.sub('_', str(turn_id or '').strip()).strip('._-')
    return cleaned[:80] or f'say-{int(time.time() * 1000)}'


def safe_audio_out_path(audio_dir: str, turn_id: str) -> str:
    safe_id = sanitize_turn_id(turn_id)
    base_dir = os.path.realpath(audio_dir)
    out_path = os.path.realpath(os.path.join(base_dir, f'{safe_id}_out.wav'))
    if not (out_path == base_dir or out_path.startswith(base_dir + os.sep)):
        raise ValueError('Đường dẫn tệp âm thanh không hợp lệ (ngoài thư mục cho phép).')
    return out_path


class TtsNode(Node):
    def __init__(self):
        super().__init__('tts_node')
        default_provider = (os.getenv('TTS_PROVIDER') or 'cloud').strip()
        self.declare_parameter('tts_provider', default_provider)
        self.declare_parameter('audio_dir', '/dev/shm/lumi' if os.path.exists('/dev/shm') else os.path.join(tempfile.gettempdir(), 'lumi'))
        self.declare_parameter('max_audio_files', 50)
        self.declare_parameter('max_audio_age_s', 1800.0)

        self._provider = str(self.get_parameter('tts_provider').value).strip() or default_provider
        self._audio_dir = str(self.get_parameter('audio_dir').value)
        self._max_audio_files = int(self.get_parameter('max_audio_files').value)
        self._max_audio_age_s = float(self.get_parameter('max_audio_age_s').value)
        os.makedirs(self._audio_dir, exist_ok=True)
        self._cleanup_audio_dir()

        try:
            self._tts = build_tts(self._provider)
        except Exception as e:
            self.get_logger().error('Lỗi khởi tạo TTS (%s): %s' % (self._provider, e))
            self._tts = None

        self._pub = self.create_publisher(String, '/lumi/tts/audio', 10)
        self._pub_player_err = self.create_publisher(String, '/lumi/player/status', 10)

        self._task_queue = queue.Queue(maxsize=16)
        self._lock = threading.Lock()
        self._cancel_epoch = 0
        self._say_seq = 0
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        self.create_subscription(String, '/lumi/dialogue/reply', self._on_reply, 10)
        self.create_subscription(String, '/lumi/cmd/say', self._on_cmd_say, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)
        self.get_logger().info('tts_node khởi động (async worker), nhà cung cấp: %s, audio_dir: %s' % (self._provider, self._audio_dir))

    def _on_estop(self, msg: Bool):
        if msg.data:
            with self._lock:
                self._cancel_epoch += 1
            while not self._task_queue.empty():
                try:
                    self._task_queue.get_nowait()
                except queue.Empty:
                    break
            self.get_logger().warn('Lệnh dừng khẩn E-Stop: đã hủy hàng đợi TTS.')

    def _enqueue(self, turn_id: str, text: str, lang: str):
        with self._lock:
            epoch = self._cancel_epoch
        try:
            self._task_queue.put_nowait((epoch, sanitize_turn_id(turn_id), text, normalize_lang(lang)))
        except queue.Full:
            self.get_logger().error('Hàng đợi TTS bị đầy, bỏ qua lượt: %s' % turn_id)

    def _on_reply(self, msg: String):
        try:
            d = protocol.validate('reply', protocol.loads(msg.data))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('Bỏ thông điệp reply sai: %s' % exc)
            return

        text = (d.get('text') or '').strip()
        if d.get('error') or not text:
            return  # Không tổng hợp câu rỗng hoặc câu lỗi

        self._enqueue(d['id'], text, d.get('lang', 'vi'))

    def _on_cmd_say(self, msg: String):
        try:
            d = protocol.loads(msg.data)
            with self._lock:
                self._say_seq += 1
                default_id = f"say-{int(time.time())}-{self._say_seq:04d}"
            turn_id = d.get('id') or default_id
            text = str(d.get('text') or '').strip()
            lang = normalize_lang(d.get('lang', 'vi'))
            if text:
                self._enqueue(turn_id, text, lang)
        except Exception as e:
            self.get_logger().warn('Lỗi xử lý cmd/say: %s' % e)

    def _worker_loop(self):
        while not self._stop_event.is_set():
            try:
                epoch, turn_id, text, lang = self._task_queue.get(timeout=0.2)
            except queue.Empty:
                continue
            with self._lock:
                if epoch != self._cancel_epoch:
                    continue
            self._synthesize_and_publish(epoch, turn_id, text, lang)

    def _publish_error_status(self, turn_id: str):
        out = String()
        out.data = protocol.dumps(protocol.make_player_status(turn_id, 'error', t5=time.time()))
        self._pub_player_err.publish(out)

    def _synthesize_and_publish(self, epoch: int, turn_id: str, text: str, lang: str):
        safe_id = sanitize_turn_id(turn_id)
        safe_lang = normalize_lang(lang)

        if not self._tts:
            self.get_logger().error('Chưa có TTS client.')
            self._publish_fallback_or_error(epoch, safe_id, safe_lang)
            return

        out_path = safe_audio_out_path(self._audio_dir, safe_id)
        self.get_logger().info('Đang tổng hợp TTS: "%s" (%s)' % (text[:30], safe_lang))

        try:
            self._tts.synthesize(text, safe_lang, out_path)
            with self._lock:
                if epoch != self._cancel_epoch:
                    return
            self._cleanup_audio_dir()
            t4 = time.time()
            msg = protocol.make_tts_audio(safe_id, out_path, safe_lang, t4=t4)
            out = String()
            out.data = protocol.dumps(msg)
            self._pub.publish(out)
            self.get_logger().info('Tổng hợp TTS xong: id=%s, path=%s' % (safe_id, out_path))
        except (TtsError, Exception) as e:
            with self._lock:
                if epoch != self._cancel_epoch:
                    return
            self.get_logger().warn('Lỗi TTS đám mây: %s -> Dùng âm thanh cố định dự phòng' % e)
            self._publish_fallback_or_error(epoch, safe_id, safe_lang)

    def _publish_fallback_or_error(self, epoch: int, turn_id: str, lang: str):
        # Đường dẫn tệp âm thanh cố định dự phòng (tài liệu 07 mục 4)
        candidate_dirs = [
            os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'audio_fixed')),
            os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'audio_fixed')),
            os.path.abspath(os.path.join(os.getcwd(), 'robot', 'audio_fixed')),
            os.path.abspath(os.path.join(os.getcwd(), 'audio_fixed')),
        ]
        fixed_dir = next((d for d in candidate_dirs if os.path.isdir(d)), candidate_dirs[0])
        safe_lang = re.sub(r'[^a-z]', '', normalize_lang(lang)) or 'vi'
        fallback_wav = os.path.join(fixed_dir, f'generic_{safe_lang}.wav')
        if not os.path.isfile(fallback_wav):
            fallback_wav = os.path.join(fixed_dir, 'generic_vi.wav')

        with self._lock:
            if epoch != self._cancel_epoch:
                return

        if os.path.isfile(fallback_wav):
            out = String()
            out.data = protocol.dumps(protocol.make_tts_audio(turn_id, fallback_wav, safe_lang, t4=time.time()))
            self._pub.publish(out)
            self.get_logger().info('Đã phát âm thanh cố định dự phòng: %s' % fallback_wav)
        else:
            self.get_logger().error('Không tìm thấy tệp âm thanh dự phòng: %s' % fallback_wav)
            self._publish_error_status(turn_id)

    def _cleanup_audio_dir(self):
        """Dọn dẹp các tệp âm thanh đầu ra cũ để tránh tràn bộ nhớ đệm /dev/shm hoặc đĩa."""
        try:
            cleanup_audio_files(
                self._audio_dir,
                pattern='*_out.wav',
                max_files=self._max_audio_files,
                max_age_s=self._max_audio_age_s
            )
        except Exception as e:
            self.get_logger().warn('Lỗi dọn dẹp thư mục âm thanh đầu ra: %s' % e)

    def destroy_node(self):
        self._stop_event.set()
        return super().destroy_node()


def main(args=None):
    run_node(TtsNode, args)
