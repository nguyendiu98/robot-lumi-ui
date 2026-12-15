"""Máy trạng thái của robot (tài liệu 03, mục 4). Logic thuần, KHÔNG phụ thuộc ROS."""
import time

IDLE, LISTENING, THINKING, SPEAKING, ERROR = 'IDLE', 'LISTENING', 'THINKING', 'SPEAKING', 'ERROR'
STATES = (IDLE, LISTENING, THINKING, SPEAKING, ERROR)

# (trạng thái hiện tại, sự kiện) -> trạng thái mới
TRANSITIONS = {
    (IDLE, 'vad_start'): LISTENING,
    (IDLE, 'utterance'): THINKING,          # lỡ mất vad_start vẫn không bị kẹt
    (IDLE, 'player_started'): SPEAKING,     # phát câu chủ động từ cmd/say -> tự ngắt mic tránh tự nghe
    (LISTENING, 'utterance'): THINKING,
    (LISTENING, 'vad_discard'): IDLE,
    (LISTENING, 'player_started'): SPEAKING,
    (LISTENING, 'error'): ERROR,
    (THINKING, 'error'): ERROR,
    (THINKING, 'player_started'): SPEAKING,
    (THINKING, 'player_error'): ERROR,
    (SPEAKING, 'player_finished'): IDLE,
    (SPEAKING, 'player_error'): ERROR,
    (ERROR, 'player_started'): SPEAKING,    # đang đọc câu báo lỗi
    (ERROR, 'error_done'): IDLE,
}
MIC_ON_STATES = (IDLE, LISTENING)


class StateMachine:
    def __init__(self, thinking_timeout_s=20.0, listening_timeout_s=20.0, error_hold_s=6.0,
                 speaking_timeout_s=65.0, clock=time.monotonic):
        self._clock = clock
        self.thinking_timeout_s = thinking_timeout_s
        self.listening_timeout_s = listening_timeout_s
        self.error_hold_s = error_hold_s
        self.speaking_timeout_s = speaking_timeout_s
        self.state = IDLE
        self._entered = clock()

    @property
    def mic_enabled(self) -> bool:
        return self.state in MIC_ON_STATES

    def _set(self, new_state) -> bool:
        if new_state == self.state:
            return False
        self.state = new_state
        self._entered = self._clock()
        return True

    def handle(self, event: str) -> bool:
        """Xử lý một sự kiện. Trả True nếu trạng thái đổi. Sự kiện không hợp lệ bị bỏ qua."""
        if event == 'estop':
            return self._set(IDLE)
        new_state = TRANSITIONS.get((self.state, event))
        if new_state is None:
            return False
        return self._set(new_state)

    def check_timeout(self) -> bool:
        """Gọi định kỳ. Trả True nếu trạng thái đổi do quá hạn."""
        waited = self._clock() - self._entered
        if self.state == THINKING and waited >= self.thinking_timeout_s:
            return self._set(ERROR)
        if self.state == LISTENING and waited >= self.listening_timeout_s:
            return self._set(IDLE)
        if self.state == ERROR and waited >= self.error_hold_s:
            return self._set(IDLE)
        if self.state == SPEAKING and waited >= self.speaking_timeout_s:
            return self._set(IDLE)
        return False
