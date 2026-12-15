"""Cắt câu nói từ dòng khung âm thanh (VAD). Logic thuần: nhận hàm is_speech(frame) -> bool.

Sự kiện trả về từ feed():
  ('start',)                      bắt đầu một câu
  ('utterance', pcm_bytes, dur_s) kết thúc câu hợp lệ
  ('discard',)                    câu quá ngắn / nhiễu
"""
from collections import deque


class Segmenter:
    def __init__(self, is_speech, frame_ms=30, start_frames=3, preroll_ms=300,
                 end_silence_ms=800, min_ms=600, max_ms=15000):
        self._is_speech = is_speech
        self._frame_ms = frame_ms
        self._start_frames = start_frames
        self._end_silence_frames = max(1, end_silence_ms // frame_ms)
        self._min_frames = max(1, min_ms // frame_ms)
        self._max_frames = max(1, max_ms // frame_ms)
        self._preroll = deque(maxlen=max(start_frames, preroll_ms // frame_ms))
        self._reset()

    def _reset(self):
        self._active = False
        self._buf = []
        self._voiced_run = 0
        self._voiced_total = 0
        self._silence = 0
        self._preroll.clear()

    def reset(self):
        """Đặt lại bộ đệm phân đoạn về trạng thái chờ (gọi khi tắt mic hoặc E-Stop)."""
        self._reset()

    def feed(self, frame: bytes):
        events = []
        voiced = bool(self._is_speech(frame))
        if not self._active:
            self._preroll.append(frame)
            self._voiced_run = self._voiced_run + 1 if voiced else 0
            if self._voiced_run >= self._start_frames:
                self._active = True
                self._buf = list(self._preroll)
                self._voiced_total = self._voiced_run
                self._silence = 0
                events.append(('start',))
            return events

        self._buf.append(frame)
        if voiced:
            self._voiced_total += 1
            self._silence = 0
        else:
            self._silence += 1
        if self._silence >= self._end_silence_frames or len(self._buf) >= self._max_frames:
            if self._voiced_total >= self._min_frames:
                dur_s = len(self._buf) * self._frame_ms / 1000.0
                events.append(('utterance', b''.join(self._buf), dur_s))
            else:
                events.append(('discard',))
            self._reset()
        return events
