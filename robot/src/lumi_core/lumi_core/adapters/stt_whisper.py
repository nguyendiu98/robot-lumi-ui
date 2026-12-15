"""Adapter Whisper cục bộ (thư viện faster-whisper) dành cho chế độ chạy offline (luật R4)."""
from lumi_core.adapters.stt_base import SttClient, SttResult, SttError
from lumi_core.common.phrases import normalize_lang


class WhisperStt(SttClient):
    """Adapter Whisper cục bộ. Tự nạp mô hình vào CPU/GPU."""

    def __init__(self, size='small', device='cpu', compute_type='int8'):
        self._load_error = None
        try:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(size, device=device, compute_type=compute_type)
        except Exception as exc:
            self._model = None
            self._load_error = str(exc)

    def transcribe(self, wav_path, lang_hints=None):
        if self._model is None:
            detail = f' ({self._load_error})' if self._load_error else ''
            raise SttError(
                'Không thể nạp mô hình faster-whisper cục bộ%s. Vui lòng cài đặt: pip install faster-whisper' % detail
            )
        try:
            kwargs = {'vad_filter': True, 'beam_size': 1}
            if lang_hints and len(lang_hints) == 1:
                kwargs['language'] = normalize_lang(lang_hints[0])
            segs, info = self._model.transcribe(wav_path, **kwargs)
            text = ' '.join(s.text.strip() for s in segs).strip()
            lang = normalize_lang(getattr(info, 'language', 'vi'))
            prob = float(getattr(info, 'language_probability', 0.0) or 0.0)
            return SttResult(text=text, lang=lang, conf=prob)
        except Exception as e:
            raise SttError('Lỗi phiên âm Whisper cục bộ: %s' % e)
