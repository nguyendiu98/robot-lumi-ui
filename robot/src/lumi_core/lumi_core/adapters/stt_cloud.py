"""Adapter gọi dịch vụ STT đám mây chính thức (Groq / OpenAI Whisper API)."""
import math
import os
import re
import json
import urllib.error
import urllib.request
import urllib.parse
from typing import List
from lumi_core.adapters.stt_base import SttClient, SttResult, SttError
from lumi_core.common.phrases import normalize_lang


class CloudStt(SttClient):
    """Adapter STT qua API HTTP chính thức (chuẩn Whisper multipart/form-data)."""

    def __init__(self, api_key: str = None, endpoint: str = None, model: str = None):
        self.api_key = (
            api_key
            or os.getenv('STT_API_KEY')
            or os.getenv('GROQ_API_KEY')
            or os.getenv('OPENAI_API_KEY')
            or ''
        ).strip()
        self.endpoint = (
            endpoint
            or os.getenv('STT_ENDPOINT')
            or 'https://api.groq.com/openai/v1/audio/transcriptions'
        ).strip()
        self.model = (
            model
            or os.getenv('STT_MODEL')
            or 'whisper-large-v3-turbo'
        ).strip()

    def transcribe(self, wav_path: str, lang_hints: List[str] = None) -> SttResult:
        if not self.api_key:
            raise SttError('Thiếu STT_API_KEY trong .env. Vui lòng cấu hình khóa trước khi gọi STT.')
        if not os.path.isfile(wav_path):
            raise SttError('Không tìm thấy tệp âm thanh: %s' % wav_path)

        try:
            with open(wav_path, 'rb') as f:
                audio_bytes = f.read()
        except Exception as e:
            raise SttError('Không thể đọc tệp âm thanh: %s' % e)

        boundary = '----LumiBoundary7MA4YWxkTrZu0gW'
        body = bytearray()

        def add_field(name, value):
            body.extend(
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode('utf-8')
            )

        add_field('model', self.model)
        add_field('response_format', 'verbose_json')
        if lang_hints and len(lang_hints) == 1:
            add_field('language', normalize_lang(lang_hints[0]))

        raw_name = os.path.basename(wav_path)
        filename = re.sub(r'[^A-Za-z0-9._-]', '_', raw_name) or 'audio.wav'
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f'Content-Type: audio/wav\r\n\r\n'.encode('utf-8')
        )
        body.extend(audio_bytes)
        body.extend(f'\r\n--{boundary}--\r\n'.encode('utf-8'))

        req = urllib.request.Request(self.endpoint, data=bytes(body), method='POST')
        req.add_header('Authorization', f'Bearer {self.api_key}')
        req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')

        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                raw = resp.read().decode('utf-8')
                data = json.loads(raw)
                text = (data.get('text') or '').strip()
                lang = normalize_lang(data.get('language'), default='vi')
                conf = 0.90
                segments = data.get('segments')
                if isinstance(segments, list) and segments:
                    logprobs = [
                        float(s['avg_logprob'])
                        for s in segments
                        if isinstance(s, dict) and isinstance(s.get('avg_logprob'), (int, float))
                    ]
                    if logprobs:
                        avg_lp = sum(logprobs) / len(logprobs)
                        conf = round(max(0.0, min(1.0, math.exp(avg_lp))), 3)
                return SttResult(text=text, lang=lang, conf=conf)
        except urllib.error.HTTPError as he:
            err_msg = he.read().decode('utf-8', errors='ignore')
            raise SttError('STT Cloud HTTP %s: %s' % (he.code, err_msg))
        except Exception as e:
            raise SttError('Lỗi kết nối STT Cloud: %s' % e)
