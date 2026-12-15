"""Giao diện chung cho mọi nhà cung cấp tổng hợp giọng nói (TTS) (luật R4)."""


class TtsError(Exception):
    """Ném khi lỗi mạng/khóa/tổng hợp. Phía gọi phải xử lý, KHÔNG trả về âm thanh hỏng."""
    pass


class TtsClient:
    def synthesize(self, text: str, lang: str, out_wav_path: str, voice_override: str = '') -> str:
        """Tổng hợp text thành tệp WAV và lưu vào out_wav_path. Trả về đường dẫn tệp WAV."""
        raise NotImplementedError
