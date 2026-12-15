"""Giao diện chung cho mọi nhà cung cấp nhận dạng giọng nói (STT) (luật R4)."""
from dataclasses import dataclass
from typing import List


@dataclass
class SttResult:
    text: str
    lang: str          # 'vi' | 'en' | 'ja' | 'ko' | 'zh'
    conf: float        # 0.0 .. 1.0


class SttError(Exception):
    """Ném khi lỗi mạng/khóa/quá hạn/tệp âm thanh hỏng. Phía gọi phải xử lý, KHÔNG trả về văn bản bịa."""
    pass


class SttClient:
    def transcribe(self, wav_path: str, lang_hints: List[str] = None) -> SttResult:
        """Nhận diện tệp WAV và trả về SttResult. Ném SttError khi thất bại."""
        raise NotImplementedError
