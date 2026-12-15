"""player_node: nhận tts/audio, phát ra loa bất đồng bộ (ngắt tức thì khi E-Stop), báo started / finished / error (tài liệu 07, mục 4)."""
import os
import queue
import threading
import time
import subprocess
from rclpy.node import Node
from std_msgs.msg import String, Bool

from lumi_core.common import protocol
from lumi_core.common.runner import run_node


class PlayerNode(Node):
    def __init__(self):
        super().__init__('player_node')
        self.declare_parameter('device', 'default')
        self.declare_parameter('timeout_s', 60.0)
        self._device = str(self.get_parameter('device').value)
        self._timeout_s = float(self.get_parameter('timeout_s').value)

        self._proc_lock = threading.Lock()
        self._current_proc = None
        self._estop_event = threading.Event()
        self._stop_event = threading.Event()
        self._play_queue = queue.Queue(maxsize=16)

        self._pub = self.create_publisher(String, '/lumi/player/status', 10)
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        self.create_subscription(String, '/lumi/tts/audio', self._on_tts_audio, 10)
        self.create_subscription(Bool, '/lumi/cmd/estop', self._on_estop, 10)
        self.get_logger().info('player_node khởi động (async worker), thiết bị: %s' % self._device)

    def _terminate_current_proc(self):
        with self._proc_lock:
            proc = self._current_proc
            self._current_proc = None
        if proc is not None:
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=1.5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=1.0)
            except Exception:
                pass

    def _on_estop(self, msg: Bool):
        if msg.data:
            self._estop_event.set()
            while not self._play_queue.empty():
                try:
                    self._play_queue.get_nowait()
                except queue.Empty:
                    break
            self._terminate_current_proc()
            self.get_logger().warn('Lệnh dừng khẩn: đã ngắt phát âm thanh tức thì.')

    def _publish_status(self, turn_id: str, status: str, t5: float):
        payload = protocol.make_player_status(turn_id, status, t5=t5)
        out = String()
        out.data = protocol.dumps(payload)
        self._pub.publish(out)

    def _on_tts_audio(self, msg: String):
        try:
            d = protocol.validate('tts_audio', protocol.loads(msg.data))
        except protocol.ProtocolError as exc:
            self.get_logger().warn('Bỏ thông điệp tts_audio sai: %s' % exc)
            return

        try:
            self._play_queue.put_nowait(d)
        except queue.Full:
            self.get_logger().error('Hàng đợi phát loa đầy, bỏ qua lượt: %s' % d.get('id'))

    def _worker_loop(self):
        while not self._stop_event.is_set():
            try:
                d = self._play_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            self._estop_event.clear()
            turn_id = d['id']
            path = d['path']

            if not os.path.isfile(path):
                self.get_logger().error('Tệp âm thanh không tồn tại: %s' % path)
                self._publish_status(turn_id, 'error', time.time())
                continue

            # Báo started
            t5_start = time.time()
            self._publish_status(turn_id, 'started', t5_start)
            self.get_logger().info('Bắt đầu phát loa: id=%s, path=%s' % (turn_id, path))

            success = self._play_audio(path)
            t5_end = time.time()

            if self._estop_event.is_set():
                # Bị ngắt chủ động bởi E-Stop: state_manager đã chuyển về IDLE, không đẩy trạng thái ERROR
                self.get_logger().info('Đã dừng phát loa theo lệnh E-Stop: id=%s' % turn_id)
                continue

            if success:
                self._publish_status(turn_id, 'finished', t5_end)
                self.get_logger().info('Phát loa xong: id=%s' % turn_id)
            else:
                self._publish_status(turn_id, 'error', t5_end)
                self.get_logger().error('Lỗi khi phát loa: id=%s' % turn_id)

    def _run_player_cmd(self, cmd) -> bool:
        if self._estop_event.is_set():
            return False
        proc = None
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with self._proc_lock:
                self._current_proc = proc
            ret = proc.wait(timeout=self._timeout_s)
            return ret == 0 and not self._estop_event.is_set()
        except subprocess.TimeoutExpired:
            if proc is not None:
                try:
                    proc.terminate()
                    proc.wait(timeout=1.5)
                except Exception:
                    try:
                        proc.kill()
                        proc.wait(timeout=1.0)
                    except Exception:
                        pass
            self.get_logger().warn('Trình phát âm thanh quá thời gian (%ss): %s' % (self._timeout_s, cmd[0]))
            return False
        except Exception:
            return False
        finally:
            with self._proc_lock:
                if self._current_proc is proc:
                    self._current_proc = None

    def _play_audio(self, path: str) -> bool:
        # Kiểm tra phần đầu tệp để nhận diện tệp là MP3 hay WAV
        is_mp3 = False
        try:
            with open(path, 'rb') as f:
                header = f.read(4)
                if (header.startswith(b'ID3')
                        or header.startswith(b'\xff\xfb')
                        or header.startswith(b'\xff\xf3')
                        or header.startswith(b'\xff\xf2')):
                    is_mp3 = True
        except Exception:
            pass

        # 1. Phát trên Linux
        if os.name != 'nt':
            # 1.1 Nếu là MP3, dùng trình phát hỗ trợ MP3 (KHÔNG rơi xuống aplay gây rè loa)
            if is_mp3:
                for player in ['mpg123', 'ffplay', 'cvlc']:
                    if self._estop_event.is_set():
                        return False
                    cmd = [player]
                    if player == 'mpg123':
                        cmd.extend(['-q'])
                        if self._device and self._device != 'default':
                            cmd.extend(['-a', self._device])
                        cmd.extend(['--', path])
                    elif player == 'ffplay':
                        cmd.extend(['-nodisp', '-autoexit', '-loglevel', 'quiet', '--', path])
                    elif player == 'cvlc':
                        cmd.extend(['--play-and-exit', '--quiet', '--', path])
                    if self._run_player_cmd(cmd):
                        return True
            else:
                # 1.2 Phát WAV bằng aplay
                cmd = ['aplay', '-q']
                if self._device and self._device != 'default':
                    cmd.extend(['-D', self._device])
                cmd.extend(['--', path])
                if self._run_player_cmd(cmd):
                    return True

                # 1.3 Thử các trình phát phụ trợ trên Linux (paplay, ffplay)
                for player in ['paplay', 'ffplay']:
                    if self._estop_event.is_set():
                        return False
                    cmd = [player]
                    if player == 'ffplay':
                        cmd.extend(['-nodisp', '-autoexit', '-loglevel', 'quiet', '--', path])
                    else:
                        cmd.extend(['--', path])
                    if self._run_player_cmd(cmd):
                        return True

        # 2. Thử winsound trên Windows (chỉ hỗ trợ WAV chuẩn)
        if os.name == 'nt' and not is_mp3 and not self._estop_event.is_set():
            try:
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME)
                return True
            except Exception as e:
                self.get_logger().warn('winsound thất bại: %s' % e)

        # 3. Thử miniaudio phát trực tiếp (hỗ trợ cả WAV và MP3 trên mọi OS)
        if not self._estop_event.is_set():
            try:
                import miniaudio
                stream = miniaudio.stream_file(path)
                device = miniaudio.PlaybackDevice()
                device.start(stream)
                deadline = time.monotonic() + self._timeout_s
                try:
                    while getattr(device, 'running', False) and time.monotonic() < deadline:
                        if self._estop_event.is_set():
                            break
                        time.sleep(0.05)
                finally:
                    device.close()
                return not self._estop_event.is_set()
            except Exception:
                pass

        # 4. Thử sounddevice fallback
        if not self._estop_event.is_set():
            try:
                import sounddevice as sd
                import soundfile as sf
                data, fs = sf.read(path)
                sd.play(data, fs)
                sd.wait()
                return not self._estop_event.is_set()
            except Exception as e:
                self.get_logger().error('sounddevice playback thất bại: %s' % e)
                return False
        return False

    def destroy_node(self):
        self._stop_event.set()
        self._estop_event.set()
        self._terminate_current_proc()
        return super().destroy_node()


def main(args=None):
    run_node(PlayerNode, args)
