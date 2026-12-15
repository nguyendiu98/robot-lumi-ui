"""audio_capture_node: thu âm từ microphone, cắt câu bằng VAD (Segmenter), ghi .wav và phát utterance (tài liệu 07)."""
import os
import time
import wave
import queue
import tempfile
import threading
from typing import Optional

from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String, Bool

from lumi_core.common import protocol
from lumi_core.common.segmenter import Segmenter
from lumi_core.common.audio_utils import cleanup_audio_files
from lumi_core.common.runner import run_node

QOS_LATCHED = QoSProfile(
    history=HistoryPolicy.KEEP_LAST,
    depth=1,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)


def _normalize_segmenter_event(ev):
    """Chuẩn hóa sự kiện từ Segmenter.feed() (tuple hoặc dict) thành dạng dict đồng nhất."""
    if isinstance(ev, dict):
        return ev
    if isinstance(ev, (tuple, list)) and ev:
        kind = ev[0]
        now = time.time()
        if kind == 'start':
            return {'event': 'start', 't0': now}
        if kind == 'utterance':
            pcm = ev[1] if len(ev) > 1 else b''
            dur_s = float(ev[2]) if len(ev) > 2 else 0.0
            return {'event': 'utterance', 'pcm': pcm, 'dur_s': dur_s, 't0': now - dur_s, 't1': now}
        if kind == 'discard':
            return {'event': 'discard', 'ts': now}
    return None


class AudioCaptureNode(Node):
    def __init__(self):
        super().__init__('audio_capture_node')
        self.declare_parameter('sample_rate', 16000)
        self.declare_parameter('frame_ms', 30)
        self.declare_parameter('vad_mode', 2)
        self.declare_parameter('device_name', '')
        self.declare_parameter('device_id', -1)
        self.declare_parameter('audio_dir', '/dev/shm/lumi' if os.path.exists('/dev/shm') else os.path.join(tempfile.gettempdir(), 'lumi'))
        self.declare_parameter('max_audio_files', 50)
        self.declare_parameter('max_audio_age_s', 1800.0)

        self._rate = int(self.get_parameter('sample_rate').value)
        self._frame_ms = int(self.get_parameter('frame_ms').value)
        self._device_name = str(self.get_parameter('device_name').value).strip() or os.getenv('AUDIO_DEVICE', '').strip()
        self._device_id = int(self.get_parameter('device_id').value)
        self._audio_dir = str(self.get_parameter('audio_dir').value)
        self._max_audio_files = int(self.get_parameter('max_audio_files').value)
        self._max_audio_age_s = float(self.get_parameter('max_audio_age_s').value)
        os.makedirs(self._audio_dir, exist_ok=True)

        self._mic_enabled = True
        self._seg_lock = threading.Lock()
        self._queue = queue.Queue(maxsize=100)
        self._stream = None

        # Khởi tạo VAD và Segmenter thuần (tài liệu 07 mục 2)
        try:
            import webrtcvad
            vad = webrtcvad.Vad(int(self.get_parameter('vad_mode').value))

            def is_speech(frame_bytes):
                return vad.is_speech(frame_bytes, self._rate)
        except ImportError:
            self.get_logger().warn('Chưa cài đặt webrtcvad, dùng phát hiện mức năng lượng đơn giản.')

            def is_speech(frame_bytes):
                if len(frame_bytes) < 2:
                    return False
                peak = max(
                    (abs(int.from_bytes(frame_bytes[i:i + 2], 'little', signed=True))
                     for i in range(0, len(frame_bytes) - 1, 2)),
                    default=0,
                )
                return peak > 1200

        self._segmenter = Segmenter(is_speech=is_speech, frame_ms=self._frame_ms)

        # Publishers & Subscriptions
        self._pub_vad = self.create_publisher(String, '/lumi/audio/vad', 10)
        self._pub_utterance = self.create_publisher(String, '/lumi/audio/utterance', 10)
        self.create_subscription(Bool, '/lumi/audio/mic_enable', self._on_mic_enable, QOS_LATCHED)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)

        self._seq = 0
        # Timer lấy dữ liệu từ queue audio và xử lý
        self._timer = self.create_timer(0.01, self._process_events)
        self._cleanup_audio_dir()
        self._start_audio_stream()
        self.get_logger().info('audio_capture_node khởi động, audio_dir: %s' % self._audio_dir)

    def _drain_queue(self):
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def _on_mic_enable(self, msg: Bool):
        enabled = bool(msg.data)
        with self._seg_lock:
            self._mic_enabled = enabled
            if not enabled:
                self._segmenter.reset()
        if not enabled:
            self._drain_queue()

    def _on_estop(self, msg: Bool):
        if msg.data:
            with self._seg_lock:
                self._segmenter.reset()
            self._drain_queue()

    def _resolve_input_device(self, sd) -> Optional[int]:
        """Xác định và kiểm tra tính hợp lệ của thiết bị micro (theo ID hoặc tên thiết bị)."""
        try:
            devices = sd.query_devices()
        except Exception as e:
            self.get_logger().warn('Không thể truy vấn danh sách thiết bị âm thanh: %s' % e)
            return None

        # 1. Nếu chỉ định device_id cụ thể (>= 0)
        if self._device_id >= 0:
            if self._device_id < len(devices):
                dev = devices[self._device_id]
                if dev.get('max_input_channels', 0) > 0:
                    self.get_logger().info('Đã chọn micro theo Device ID [%d]: %s' % (self._device_id, dev.get('name', '')))
                    return self._device_id
                else:
                    self.get_logger().error('Thiết bị ID [%d] không hỗ trợ ghi âm (max_input_channels == 0)' % self._device_id)
            else:
                self.get_logger().error('Thiết bị ID [%d] vượt quá số lượng thiết bị khả dụng (%d)' % (self._device_id, len(devices)))

        # 2. Nếu chỉ định device_name (tìm chuỗi con không phân biệt hoa thường)
        if self._device_name:
            target = self._device_name.lower()
            for idx, dev in enumerate(devices):
                if dev.get('max_input_channels', 0) > 0 and target in dev.get('name', '').lower():
                    self.get_logger().info('Đã tìm thấy micro khớp tên "%s" tại Device ID [%d]: %s' % (self._device_name, idx, dev.get('name', '')))
                    return idx
            self.get_logger().warn('Không tìm thấy micro nào khớp với tên: "%s"' % self._device_name)

        # 3. Mặc định: Tìm thiết bị đầu vào mặc định của hệ thống
        try:
            default_in = sd.default.device[0]
            if default_in is not None and default_in >= 0:
                dev = devices[default_in]
                self.get_logger().info('Sử dụng micro mặc định của hệ thống [%d]: %s' % (default_in, dev.get('name', '')))
                return default_in
        except Exception:
            pass

        return None

    def _start_audio_stream(self):
        try:
            import sounddevice as sd
            blocksize = int(self._rate * self._frame_ms / 1000)
            selected_device = self._resolve_input_device(sd)

            def audio_cb(indata, frames, time_info, status):
                with self._seg_lock:
                    if not self._mic_enabled:
                        return
                    events = self._segmenter.feed(bytes(indata))
                for raw_ev in events:
                    ev = _normalize_segmenter_event(raw_ev)
                    if ev is None:
                        continue
                    try:
                        self._queue.put_nowait(ev)
                    except queue.Full:
                        pass

            self._stream = sd.RawInputStream(
                samplerate=self._rate,
                channels=1,
                dtype='int16',
                blocksize=blocksize,
                device=selected_device,
                callback=audio_cb
            )
            self._stream.start()
            self.get_logger().info('Đã khởi động RawInputStream thành công trên thiết bị: %s' % (selected_device if selected_device is not None else 'Default'))
        except Exception as e:
            self.get_logger().warn('Không thể mở thiết bị micro qua sounddevice: %s' % e)

    def _process_events(self):
        while not self._queue.empty():
            try:
                raw_ev = self._queue.get_nowait()
            except queue.Empty:
                break
            ev = _normalize_segmenter_event(raw_ev)
            if not ev:
                continue
            kind = ev.get('event')
            if kind == 'start':
                out = String()
                out.data = protocol.dumps(protocol.make_vad(True, ts=ev.get('t0', time.time())))
                self._pub_vad.publish(out)
            elif kind == 'discard':
                out = String()
                out.data = protocol.dumps(protocol.make_vad(False, ts=ev.get('ts', time.time()), discard=True))
                self._pub_vad.publish(out)
            elif kind == 'utterance':
                pcm_data = ev.get('pcm', b'')
                dur_s = ev.get('dur_s') or (len(pcm_data) / (2 * self._rate))
                self._seq += 1
                turn_id = protocol.new_turn_id(self._seq)
                wav_path = os.path.join(self._audio_dir, f'{turn_id}_in.wav')

                try:
                    with wave.open(wav_path, 'wb') as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(self._rate)
                        wf.writeframes(pcm_data)
                    self._cleanup_audio_dir()
                except Exception as e:
                    self.get_logger().error('Lỗi lưu file wav: %s' % e)
                    continue

                now_t = time.time()
                msg = protocol.make_utterance(
                    turn_id,
                    wav_path,
                    t0=ev.get('t0', now_t - dur_s),
                    t1=ev.get('t1', now_t),
                    rate=self._rate,
                    dur_s=round(dur_s, 3)
                )
                out = String()
                out.data = protocol.dumps(msg)
                self._pub_utterance.publish(out)
                self.get_logger().info('Đã ghi âm câu: id=%s, dur=%.2fs' % (turn_id, dur_s))

    def _cleanup_audio_dir(self):
        """Dọn dẹp các tệp âm thanh đầu vào cũ để tránh tràn bộ nhớ đệm /dev/shm hoặc đĩa."""
        try:
            cleanup_audio_files(
                self._audio_dir,
                pattern='*_in.wav',
                max_files=self._max_audio_files,
                max_age_s=self._max_audio_age_s
            )
        except Exception as e:
            self.get_logger().warn('Lỗi dọn dẹp thư mục âm thanh đầu vào: %s' % e)

    def destroy_node(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        return super().destroy_node()


def main(args=None):
    run_node(AudioCaptureNode, args)
