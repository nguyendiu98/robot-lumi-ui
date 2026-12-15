"""Giao diện chung cho mọi nhà cung cấp LLM (luật R4)."""


class LlmError(Exception):
    """Lỗi mạng/khóa/quá hạn. Phía gọi phải xử lý, KHÔNG được thay bằng câu trả lời bịa."""


class LlmClient:
    def reply(self, system: str, history: list, user: str, max_tokens: int = 200, lang: str = '') -> str:
        """Trả về chuỗi (kỳ vọng là JSON theo khung ở tài liệu 08). Ném LlmError khi lỗi."""
        raise NotImplementedError
