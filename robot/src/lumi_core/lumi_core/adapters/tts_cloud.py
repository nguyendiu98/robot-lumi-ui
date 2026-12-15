"""Adapter gọi dịch vụ TTS đám mây (Google Cloud TTS / OpenAI TTS / Edge-TTS fallback)."""
import os
import json
import base64
import urllib.error
import urllib.request
import urllib.parse
from lumi_core.adapters.tts_base import TtsClient, TtsError
from lumi_core.common.phrases import normalize_lang


class CloudTts(TtsClient):
    """Adapter tổng hợp giọng nói qua REST API đám mây hoặc Edge-TTS."""

    def __init__(self, api_key: str = None, provider: str = 'cloud'):
        self.provider = (provider or 'cloud').strip().lower()
        # Chỉ dùng TTS_API_KEY / OPENAI_API_KEY (không tự ý tái sử dụng GEMINI_API_KEY cho Google Cloud TTS
        # vì Gemini API key mặc định không kích hoạt Cloud Text-to-Speech API).
        self.api_key = (
            api_key
            or os.getenv('TTS_API_KEY')
            or os.getenv('OPENAI_API_KEY')
            or ''
        ).strip()

    def synthesize(self, text: str, lang: str, out_wav_path: str, voice_override: str = '') -> str:
        if not text or not text.strip():
            raise TtsError('Nội dung văn bản để tổng hợp rỗng.')

        lang = normalize_lang(lang)
        os.makedirs(os.path.dirname(os.path.abspath(out_wav_path)), exist_ok=True)

        if self.provider == 'edge':
            return self._synthesize_fallback(text, lang, out_wav_path, voice_override)

        if self.provider == 'openai' or (self.provider == 'cloud' and self.api_key.startswith('sk-')):
            if not self.api_key:
                return self._synthesize_fallback(text, lang, out_wav_path, voice_override)
            try:
                return self._synthesize_openai(text, lang, out_wav_path, voice_override)
            except TtsError:
                return self._synthesize_fallback(text, lang, out_wav_path, voice_override)

        if self.provider == 'google' or (self.provider == 'cloud' and self.api_key.startswith('AIza')):
            if not self.api_key:
                return self._synthesize_fallback(text, lang, out_wav_path, voice_override)
            try:
                return self._synthesize_google(text, lang, out_wav_path, voice_override)
            except TtsError:
                return self._synthesize_fallback(text, lang, out_wav_path, voice_override)

        return self._synthesize_fallback(text, lang, out_wav_path, voice_override)

    def _synthesize_openai(self, text: str, lang: str, out_wav_path: str, voice_override: str = '') -> str:
        url = 'https://api.openai.com/v1/audio/speech'
        valid_openai_voices = {'alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer', 'coral', 'sage'}
        voice = voice_override if voice_override in valid_openai_voices else ('nova' if lang in ['vi', 'ja', 'ko', 'zh'] else 'alloy')
        payload = {
            'model': 'tts-1',
            'input': text,
            'voice': voice,
            'response_format': 'wav'
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Authorization': f'Bearer {self.api_key}', 'Content-Type': 'application/json'},
            method='POST'
        )
        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                with open(out_wav_path, 'wb') as f:
                    f.write(resp.read())
            return out_wav_path
        except Exception as e:
            raise TtsError(f'Lỗi OpenAI TTS: {e}')

    def _synthesize_google(self, text: str, lang: str, out_wav_path: str, voice_name: str) -> str:
        url = 'https://texttospeech.googleapis.com/v1/text:synthesize'
        lang_codes = {'vi': 'vi-VN', 'en': 'en-US', 'ja': 'ja-JP', 'ko': 'ko-KR', 'zh': 'cmn-CN'}
        code = lang_codes.get(lang, 'vi-VN')

        payload = {
            'input': {'text': text},
            'voice': {'languageCode': code, 'name': voice_name or f'{code}-Standard-A'},
            'audioConfig': {'audioEncoding': 'LINEAR16', 'sampleRateHertz': 16000}
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'x-goog-api-key': self.api_key,
            },
            method='POST'
        )
        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                audio_content = base64.b64decode(data['audioContent'])
                with open(out_wav_path, 'wb') as f:
                    f.write(audio_content)
            return out_wav_path
        except Exception as e:
            raise TtsError(f'Lỗi Google Cloud TTS: {e}')

    def _synthesize_fallback(self, text: str, lang: str, out_wav_path: str, voice_override: str) -> str:
        """Thử dùng thư viện edge-tts và chuyển đổi đầu ra MP3 sang WAV chuẩn 16kHz Mono 16-bit PCM."""
        temp_mp3 = out_wav_path + '.tmp.mp3'
        try:
            import asyncio
            import edge_tts

            voice_map = {
                'vi': 'vi-VN-HoaiMyNeural',
                'en': 'en-US-JennyNeural',
                'ja': 'ja-JP-NanamiNeural',
                'ko': 'ko-KR-SunHiNeural',
                'zh': 'zh-CN-XiaoxiaoNeural',
            }
            voice = voice_override if (voice_override and 'Neural' in voice_override) else voice_map.get(lang, 'vi-VN-HoaiMyNeural')

            async def _run():
                import socket as _socket
                try:
                    import aiohttp as _aiohttp
                except Exception:
                    _aiohttp = None
                last_err = None
                for attempt in range(3):
                    connector = _aiohttp.TCPConnector(family=_socket.AF_INET) if _aiohttp else None
                    try:
                        kwargs = {
                            'rate': '-2%',
                            'volume': '+15%',
                            'boundary': 'SentenceBoundary',
                        }
                        if connector is not None:
                            kwargs['connector'] = connector
                        comm = edge_tts.Communicate(text, voice, **kwargs)
                        await asyncio.wait_for(comm.save(temp_mp3), timeout=15.0)
                        if os.path.isfile(temp_mp3) and os.path.getsize(temp_mp3) > 300:
                            return
                    except Exception as exc:
                        last_err = exc
                        if attempt < 2:
                            await asyncio.sleep(0.25 * (attempt + 1))
                    finally:
                        if connector is not None and not connector.closed:
                            await connector.close()
                if last_err is not None:
                    raise last_err

            asyncio.run(_run())

            # Chuyển đổi MP3 sang file WAV thực sự (16kHz Mono 16-bit PCM) có cân bằng độ rõ giọng nói
            converted = False
            # Cách 1: Dùng ffmpeg (hệ thống hoặc imageio_ffmpeg) kèm lọc giọng rõ nét
            try:
                import shutil
                import subprocess
                ffmpeg_bin = shutil.which('ffmpeg')
                if not ffmpeg_bin:
                    try:
                        import imageio_ffmpeg
                        ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
                    except Exception:
                        ffmpeg_bin = None
                if ffmpeg_bin:
                    af_chain = (
                        'highpass=f=90,'
                        'equalizer=f=2800:t=q:w=1.2:g=2.5,'
                        'acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60:makeup=2,'
                        'loudnorm=I=-15.0:TP=-1.2:LRA=9'
                    )
                    cmd = [
                        ffmpeg_bin, '-y', '-loglevel', 'error', '-i', temp_mp3,
                        '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le',
                        '-af', af_chain, out_wav_path,
                    ]
                    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15.0)
                    if res.returncode == 0 and os.path.isfile(out_wav_path) and os.path.getsize(out_wav_path) > 200:
                        converted = True
            except Exception:
                pass

            # Cách 2: Dùng miniaudio (nhanh, nhẹ, không phụ thuộc ngoại vi)
            if not converted:
                try:
                    import miniaudio
                    import wave
                    decoded = miniaudio.decode_file(temp_mp3, nchannels=1, sample_rate=16000)
                    with wave.open(out_wav_path, 'wb') as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)
                        wf.writeframes(decoded.samples)
                    converted = True
                except Exception:
                    pass

            # Cách 3: Dùng pydub nếu có
            if not converted:
                try:
                    from pydub import AudioSegment
                    sound = AudioSegment.from_file(temp_mp3)
                    sound = sound.set_frame_rate(16000).set_channels(1).set_sample_width(2)
                    sound.export(out_wav_path, format="wav")
                    converted = True
                except Exception:
                    pass

            # Fallback cuối cùng nếu không có bộ giải mã: giữ định dạng MP3 dưới tên tệp đầu ra
            if not converted:
                os.replace(temp_mp3, out_wav_path)

            return out_wav_path
        except ImportError:
            raise TtsError('Không có khóa TTS và chưa cài đặt thư viện edge-tts để chạy thử.')
        except Exception as e:
            raise TtsError(f'Lỗi TTS fallback: {e}')
        finally:
            if os.path.exists(temp_mp3):
                try:
                    os.remove(temp_mp3)
                except OSError:
                    pass
