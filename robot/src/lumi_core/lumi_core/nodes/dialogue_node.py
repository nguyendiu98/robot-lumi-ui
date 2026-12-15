"""dialogue_node: nhận kết quả STT, gọi LLM bất đồng bộ qua worker thread, phát câu trả lời có quản lý timeout và hủy lượt khi E-Stop (tài liệu 08)."""
import os
import time
import threading
import queue
from collections import deque

from rclpy.node import Node
from std_msgs.msg import String, Bool

from lumi_core.adapters.factory import build_llm, build_kb
from lumi_core.adapters.llm_base import LlmError
from lumi_core.common import protocol
from lumi_core.common.phrases import normalize_lang
from lumi_core.common.prompts import build_system
from lumi_core.common.reply_parser import ReplyParseError, parse_reply, shorten
from lumi_core.common.runner import run_node


class DialogueNode(Node):
    def __init__(self):
        super().__init__('dialogue_node')
        default_provider = (os.getenv('LLM_PROVIDER') or 'echo').strip()
        self.declare_parameter('llm_provider', default_provider)
        self.declare_parameter('history_turns', 4)
        self.declare_parameter('session_idle_s', 60.0)
        self.declare_parameter('llm_timeout_s', 15.0)

        self._provider = str(self.get_parameter('llm_provider').value).strip() or default_provider
        self._session_idle_s = float(self.get_parameter('session_idle_s').value)
        self._timeout_s = float(self.get_parameter('llm_timeout_s').value)
        self._state_lock = threading.Lock()
        self._history = deque(maxlen=2 * int(self.get_parameter('history_turns').value))
        self._last_ts = 0.0
        self._mode = {
            'mode': 'qa',
            'src': 'vi',
            'dst': 'en',
            'level': 'cơ bản',
            'scenario': 'trò chuyện làm quen',
        }

        # Khởi tạo LLM & KB an toàn
        try:
            self._llm = build_llm(self._provider)
        except Exception as exc:
            self.get_logger().error('Lỗi khởi tạo LLM (%s): %s' % (self._provider, exc))
            self._llm = None
        self._kb = build_kb()
        self._pub = self.create_publisher(String, '/lumi/dialogue/reply', 10)

        # Quản lý Worker Thread bất đồng bộ để tránh chặn executor ROS 2
        self._task_queue = queue.Queue(maxsize=10)
        self._current_turn_id = None
        self._cancel_epoch = 0
        self._stop_event = threading.Event()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

        self.create_subscription(String, '/lumi/stt/result', self._on_stt, 10)
        self.create_subscription(String, '/lumi/cmd/mode', self._on_mode, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)
        self.create_subscription(String, '/lumi/kb/reload', self._on_kb_reload, 10)

        self.get_logger().info('dialogue_node chạy bất đồng bộ (Worker Thread), nhà cung cấp LLM: %s' % self._provider)
        if self._provider == 'echo':
            self.get_logger().warn("Nhà cung cấp 'echo' chỉ để thử đường ống — KHÔNG phải AI.")

    def _on_kb_reload(self, msg: String):
        """Nạp nóng kho tri thức kb_seed.csv khi nhận tín hiệu /lumi/kb/reload (AUD-12)."""
        try:
            count = self._kb.reload() if hasattr(self._kb, 'reload') else 0
            self.get_logger().info('Đã nạp nóng kho tri thức cục bộ (%d mục) từ /lumi/kb/reload.' % count)
        except Exception as exc:
            self.get_logger().warn('Lỗi nạp nóng KB: %s' % exc)

    def _on_estop(self, msg: Bool):
        """Hủy ngay lập tức lượt hội thoại đang chờ LLM nếu có tín hiệu dừng khẩn cấp E-Stop."""
        if msg.data:
            with self._state_lock:
                self._cancel_epoch += 1
            while not self._task_queue.empty():
                try:
                    self._task_queue.get_nowait()
                except queue.Empty:
                    break
            self.get_logger().warn('Lệnh dừng khẩn E-Stop: Đã hủy các tác vụ suy luận LLM đang chờ.')

    def _on_mode(self, msg):
        try:
            d = protocol.validate('cmd_mode', protocol.loads(msg.data))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('bỏ lệnh mode: %s' % exc)
            return
        with self._state_lock:
            self._mode = {
                'mode': d['mode'],
                'src': normalize_lang(d.get('src'), default='vi'),
                'dst': normalize_lang(d.get('dst'), default='en'),
                'level': str(d.get('level') or 'cơ bản'),
                'scenario': str(d.get('scenario') or 'trò chuyện làm quen'),
            }
            self._history.clear()
        self.get_logger().info('đổi chế độ: %s' % self._mode)

    def _publish(self, payload):
        out = String()
        out.data = protocol.dumps(payload)
        self._pub.publish(out)

    def _on_stt(self, msg):
        try:
            d = protocol.validate('stt_result', protocol.loads(msg.data))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('bỏ kết quả STT: %s' % exc)
            return

        text = str(d.get('text') or '').strip()
        if d.get('error') or not text:
            return  # state_manager xử lý lỗi/rỗng; không trả lời bịa

        # Đẩy công việc kèm epoch hiện tại vào Worker Queue
        with self._state_lock:
            epoch = self._cancel_epoch
        try:
            self._task_queue.put_nowait((epoch, d))
        except queue.Full:
            self.get_logger().error('Hàng đợi hội thoại bị đầy, bỏ qua lượt: %s' % d.get('id'))

    def _is_cancelled(self, epoch: int) -> bool:
        with self._state_lock:
            return epoch != self._cancel_epoch

    def _worker_loop(self):
        """Luồng công nhân xử lý suy luận LLM & RAG kiến thức chạy nền."""
        while not self._stop_event.is_set():
            try:
                epoch, d = self._task_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            turn_id = d['id']
            text = str(d.get('text') or '').strip()
            if self._is_cancelled(epoch):
                continue

            self._current_turn_id = turn_id

            now_mono = time.monotonic()
            with self._state_lock:
                if self._last_ts and (now_mono - self._last_ts) > self._session_idle_s:
                    self._history.clear()
                self._last_ts = now_mono
                mode_cfg = dict(self._mode)
                history = [] if mode_cfg['mode'] == 'translate' else list(self._history)

            lang = normalize_lang(d.get('lang'))
            mode = mode_cfg['mode']

            if not self._llm:
                err = f'Chưa khởi tạo được LLM provider: {self._provider}'
                self._publish(protocol.make_reply(turn_id, '', lang, mode, provider=self._provider,
                                                  t3=time.time(), error=err))
                self._current_turn_id = None
                continue

            # 1. RAG Tri thức
            kb_items = self._kb.search(text, lang=lang, limit=3) if mode == 'qa' else None
            system = build_system(
                mode,
                lang=lang,
                kb_items=kb_items,
                src=mode_cfg['src'],
                dst=mode_cfg['dst'],
                level=mode_cfg['level'],
                scenario=mode_cfg['scenario'],
            )

            if self._is_cancelled(epoch):
                self.get_logger().info('Đã bỏ qua phản hồi LLM cho lượt bị hủy: %s' % turn_id)
                self._current_turn_id = None
                continue

            # 2. Gọi LLM
            try:
                raw = self._llm.reply(system, history, text, lang=lang)
                if self._is_cancelled(epoch):
                    self.get_logger().info('Hủy kết quả LLM sau khi tính toán cho lượt: %s' % turn_id)
                    self._current_turn_id = None
                    continue
                parsed = parse_reply(raw, default_lang=lang)
            except (LlmError, ReplyParseError, Exception) as exc:
                if self._is_cancelled(epoch):
                    self._current_turn_id = None
                    continue
                self.get_logger().error('LLM lỗi cho lượt %s: %s' % (turn_id, exc))
                self._publish(protocol.make_reply(turn_id, '', lang, mode, provider=self._provider,
                                                  t3=time.time(), error=str(exc)))
                self._current_turn_id = None
                continue

            # 3. Xuất kết quả
            reply_text = shorten(parsed['reply_text'], 2)
            if mode != 'translate':
                with self._state_lock:
                    self._history.append({'role': 'user', 'content': text})
                    self._history.append({'role': 'assistant', 'content': reply_text})

            self._publish(protocol.make_reply(turn_id, reply_text, parsed['reply_lang'], mode,
                                              intent=parsed['intent'], kb_ids=parsed['kb_ids'],
                                              provider=self._provider, t3=time.time()))
            self.get_logger().info('Phản hồi hội thoại xong: turn_id=%s, reply="%s"' % (turn_id, reply_text[:30]))
            self._current_turn_id = None

    def destroy_node(self):
        self._stop_event.set()
        return super().destroy_node()


def main(args=None):
    run_node(DialogueNode, args)
