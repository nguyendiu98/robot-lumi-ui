"""Chọn nhà cung cấp theo tên trong cấu hình. Tên chưa hỗ trợ -> báo lỗi rõ ràng, không giả lập."""
from lumi_core.adapters.llm_base import LlmClient, LlmError
from lumi_core.adapters.llm_echo import EchoLlm
from lumi_core.adapters.llm_cloud import CloudLlm
from lumi_core.adapters.stt_base import SttClient, SttError
from lumi_core.adapters.stt_cloud import CloudStt
from lumi_core.adapters.stt_whisper import WhisperStt
from lumi_core.adapters.tts_base import TtsClient, TtsError
from lumi_core.adapters.tts_cloud import CloudTts
from lumi_core.adapters.kb_client import KbClient


def build_llm(name: str) -> LlmClient:
    """Khởi tạo LLM Client theo tên trong cấu hình."""
    key = (name or '').strip().lower()
    if key == 'echo':
        return EchoLlm()
    if key in ('cloud', 'gemini', 'openai'):
        return CloudLlm(provider=key)
    raise LlmError('Nhà cung cấp LLM chưa được hỗ trợ: %r' % (name,))


def build_stt(name: str) -> SttClient:
    """Khởi tạo STT Client theo tên trong cấu hình."""
    key = (name or '').strip().lower()
    if key in ('cloud', 'groq', 'whisper_api', 'openai'):
        return CloudStt()
    if key in ('whisper', 'faster_whisper', 'local'):
        return WhisperStt()
    raise SttError('Nhà cung cấp STT chưa được hỗ trợ: %r' % (name,))


def build_tts(name: str) -> TtsClient:
    """Khởi tạo TTS Client theo tên trong cấu hình."""
    key = (name or '').strip().lower()
    if key in ('cloud', 'google', 'openai', 'edge'):
        return CloudTts(provider=key)
    raise TtsError('Nhà cung cấp TTS chưa được hỗ trợ: %r' % (name,))


def build_kb(api_url: str = None, token: str = None, seed_csv_path: str = None) -> KbClient:
    """Khởi tạo Knowledge Base Client."""
    return KbClient(api_url=api_url, token=token, local_csv_path=seed_csv_path)
