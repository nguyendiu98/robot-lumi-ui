#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Speech Synthesis (Multi-Engine TTS) & Speech Recognition (STT + Music Isolation) for LUMI OS v10.0."""
import asyncio
import base64
import importlib.util
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# Lazy-load edge_tts on first TTS call (saves ~2.4s on server cold startup!)
HAS_EDGE_TTS = importlib.util.find_spec("edge_tts") is not None
edge_tts = None


def _get_edge_tts():
    global edge_tts, HAS_EDGE_TTS
    if edge_tts is not None:
        return edge_tts
    if not HAS_EDGE_TTS:
        return None
    try:
        import edge_tts as _mod
        edge_tts = _mod
        return edge_tts
    except Exception:
        HAS_EDGE_TTS = False
        return None

from lumi_os.paths import REPO_ROOT as ROOT
from lumi_os.ai.pedagogy import PhoneticAssessmentEngine
from lumi_os.runtime.security import scrub_secrets
from lumi_os.runtime.tts_normalizer import (
    normalize_for_speech,
    segment_multilingual_speech,
    split_sentences_for_streaming,
    get_voice_style_preset,
)

AUDIO_CACHE_LOCK = threading.Lock()
_WHISPER_MODEL_LOCK = threading.Lock()
MAX_STT_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB safety cap against DoS OOM

class AsyncTTSWorker:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def run(self, coro, timeout=15.0):
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result(timeout=timeout)

TTS_WORKER = None
_TTS_WORKER_LOCK = threading.Lock()

def _get_tts_worker():
    global TTS_WORKER
    if not HAS_EDGE_TTS:
        return None
    if TTS_WORKER is None:
        with _TTS_WORKER_LOCK:
            if TTS_WORKER is None:
                TTS_WORKER = AsyncTTSWorker()
    return TTS_WORKER


VOICE_PROFILES = {
    # --- TIẾNG VIỆT (VI) - CÁC DÒNG GIỌNG ĐẶC TRƯNG ÂM HỌC VÀ ĐỘNG CƠ KHÁC NHAU ---
    # 1. Adam Việt (Nam trầm ấm, uy lực, phong cách podcast/review)
    ("vi", "nam", "adam"): {
        "engine": "edge", "voice": "vi-VN-NamMinhNeural", "rate": "-2%", "pitch": "-1Hz",
        "tiktok_code": "vi_vn_002", "name": "Adam Việt (Trầm ấm, nội lực)"
    },
    # 2. Nam Trẻ Trung (Năng động, tươi vui, hoạt bát - tốc độ nhanh hơn, cao độ cao hơn)
    ("vi", "nam", "tre_trung"): {
        "engine": "edge", "voice": "vi-VN-NamMinhNeural", "rate": "+6%", "pitch": "+2Hz",
        "tiktok_code": "vi_vn_002", "name": "Nam Trẻ Trung (Năng động, tươi vui)"
    },
    # 3. Minh Quân (Đĩnh đạc, chuẩn xác, phát âm mô phạm)
    ("vi", "nam", "minh_quan"): {
        "engine": "edge", "voice": "vi-VN-NamMinhNeural", "rate": "-2%", "pitch": "+0Hz",
        "tiktok_code": "vi_vn_002", "name": "Minh Quân (Giao tiếp người thật, đĩnh đạc)"
    },
    # 4. Nam Review Phim (Dẫn chuyện điện ảnh, kịch tính, nhấn nhá)
    ("vi", "nam", "nam_review"): {
        "engine": "edge", "voice": "vi-VN-NamMinhNeural", "rate": "-3%", "pitch": "-1Hz",
        "tiktok_code": "vi_vn_002", "name": "Nam Review Phim (Dẫn chuyện điện ảnh, kịch tính)"
    },
    # 5. Lê Minh FPT.AI (Khi có FPT Token)
    ("vi", "nam", "le_minh"): {
        "engine": "fpt", "voice": "vi-VN-NamMinhNeural", "rate": "-3%", "pitch": "-1Hz",
        "fpt_voice": "leminh", "name": "Lê Minh (FPT.AI Nam Bắc Review)"
    },

    # --- CÁC DÒNG GIỌNG NỮ TIẾNG VIỆT ĐA DẠNG ĐỘNG CƠ VÀ SẮC THÁI ---
    # 0. Thanh Huyền (Bản thu Studio người dùng vừa thêm)
    ("vi", "nu", "thanh_huyen"): {
        "engine": "custom_sample", "voice": "vi-VN-HoaiMyNeural", "rate": "-3%", "pitch": "+0Hz",
        "sample_file": "thanh-huyen.mp3",
        "name": "Thanh Huyền (Bản Thu Studio Người Dùng Vừa Thêm)"
    },
    # 1. Lumi Sweetheart (Độc quyền Lumi Robot - Ngọt ngào, rõ nét, tự nhiên)
    ("vi", "nu", "lumi_sweet"): {
        "engine": "edge", "voice": "vi-VN-HoaiMyNeural", "rate": "-2%", "pitch": "+0Hz",
        "tiktok_code": "vi_vn_001",
        "name": "Lumi Sweetheart (Giọng Nữ Ngọt Ngào Rõ Nét Độc Quyền Lumi Robot)"
    },
    # 2. Chị Google Quốc Dân (Động cơ Google TTS thuần - Âm sắc và bộ tổng hợp hoàn toàn khác biệt)
    ("vi", "nu", "chi_google"): {
        "engine": "google", "voice": "google_vi", "rate": "+0%", "pitch": "+0Hz",
        "name": "Chị Google (Quốc Dân - Âm sắc độc lập 100%)"
    },
    # 3. Ngọc Huyền (Tươi vui, hoạt bát, nhanh nhẹn, cao giọng)
    ("vi", "nu", "ngoc_huyen"): {
        "engine": "edge", "voice": "vi-VN-HoaiMyNeural", "rate": "+6%", "pitch": "+2Hz",
        "tiktok_code": "vi_vn_001", "name": "Ngọc Huyền (Tươi vui, hoạt bát, nhanh nhẹn)"
    },
    # 4. Tú Vy (Trầm ấm, truyền cảm, sâu lắng, chậm rãi)
    ("vi", "nu", "tu_vy"): {
        "engine": "edge", "voice": "vi-VN-HoaiMyNeural", "rate": "-6%", "pitch": "-2Hz",
        "tiktok_code": "vi_vn_001", "name": "Tú Vy (Truyền cảm, trầm ấm, sâu lắng)"
    },
    # 5. Thanh Hà (Phát thanh viên thời sự, đĩnh đạc, rõ ràng)
    ("vi", "nu", "thanh_ha"): {
        "engine": "edge", "voice": "vi-VN-HoaiMyNeural", "rate": "-2%", "pitch": "+0Hz",
        "tiktok_code": "vi_vn_001", "name": "Thanh Hà (Phát thanh viên, đĩnh đạc)"
    },
    # 6. Thu Hà Vbee Sweet (Bắc Bộ Studio khi có Vbee Token, hoặc giọng ngọt khi ngoại tuyến)
    ("vi", "nu", "thu_ha_sweet"): {
        "engine": "vbee", "voice": "vi-VN-HoaiMyNeural", "rate": "-4%", "pitch": "+1Hz",
        "vbee_voice": "hn_female_thuha_news_48k", "tiktok_code": "vi_vn_001",
        "name": "Thu Hà Vbee Sweet (Bắc Bộ - Dịu dàng, chuẩn Studio)"
    },
    # 7. Thảo Chi Vbee Sweet (Nam Bộ Hot Trend khi có Vbee Token)
    ("vi", "nu", "thao_chi_sweet"): {
        "engine": "vbee", "voice": "vi-VN-HoaiMyNeural", "rate": "-3%", "pitch": "-1Hz",
        "vbee_voice": "sg_female_thaochi_news_48k", "tiktok_code": "vi_vn_001",
        "name": "Thảo Chi Vbee Sweet (Nam Bộ - Ngọt lịm, dễ thương)"
    },
    # 8. Ban Mai FPT.AI (Review phim quốc dân khi có FPT Token)
    ("vi", "nu", "ban_mai"): {
        "engine": "fpt", "voice": "vi-VN-HoaiMyNeural", "rate": "-4%", "pitch": "+0Hz",
        "fpt_voice": "banmai", "name": "Ban Mai (FPT.AI Review Phim Quốc Dân)"
    },

    # --- TIẾNG ANH (EN) ---
    # Giọng Adam US: en-US-GuyNeural / rate -3%, pitch -1Hz
    ("en", "nam", "adam"): {
        "engine": "edge", "voice": "en-US-GuyNeural", "rate": "-3%", "pitch": "-1Hz",
        "tiktok_code": "en_us_006", "name": "Adam Guy (Mỹ - Trầm ấm TikTok)"
    },
    ("en", "nam", "chris"): {
        "engine": "edge", "voice": "en-US-ChristopherNeural", "rate": "-4%", "pitch": "-2Hz",
        "tiktok_code": "en_uk_001", "name": "Christopher (Mỹ - Trang trọng, Radio)"
    },
    ("en", "nam", "brian"): {
        "engine": "edge", "voice": "en-US-BrianNeural", "rate": "-3%", "pitch": "+0Hz",
        "tiktok_code": "en_male_narration", "name": "Brian (Mỹ - Đàm thoại tự nhiên)"
    },
    ("en", "nu", "jessie"): {
        "engine": "edge", "voice": "en-US-JennyNeural", "rate": "-3%", "pitch": "+0Hz",
        "tiktok_code": "en_us_001", "name": "Jessie Jenny (Mỹ - Truyền cảm, kể chuyện)"
    },
    ("en", "nu", "ava"): {
        "engine": "edge", "voice": "en-US-AvaNeural", "rate": "-2%", "pitch": "+1Hz",
        "tiktok_code": "en_us_002", "name": "Ava (Mỹ - Trẻ trung, trong sáng)"
    },

    # --- TIẾNG TRUNG (ZH) - TỐC ĐỘ CHUẨN ĐỂ RÕ 4 THANH ĐIỆU ---
    ("zh", "nam", "yunxi"): {
        "engine": "edge", "voice": "zh-CN-YunxiNeural", "rate": "-5%", "pitch": "+0Hz",
        "tiktok_code": "zh_002", "name": "Yunxi (Bắc Kinh - Nam trẻ tự nhiên)"
    },
    ("zh", "nam", "yunjian"): {
        "engine": "edge", "voice": "zh-CN-YunjianNeural", "rate": "-5%", "pitch": "-3Hz",
        "tiktok_code": "zh_004", "name": "Yunjian (Bắc Kinh - Nam trầm điện ảnh)"
    },
    ("zh", "nam", "narrator"): {
        "engine": "edge", "voice": "zh-CN-YunyangNeural", "rate": "-4%", "pitch": "+0Hz",
        "tiktok_code": "zh_004", "name": "Yunyang (Phát thanh viên thời sự)"
    },
    ("zh", "nu", "xiaoxiao"): {
        "engine": "edge", "voice": "zh-CN-XiaoxiaoNeural", "rate": "-5%", "pitch": "+0Hz",
        "tiktok_code": "zh_001", "name": "Xiaoxiao (Dịu dàng, biểu cảm)"
    },
    ("zh", "nu", "xiaoyi"): {
        "engine": "edge", "voice": "zh-CN-XiaoyiNeural", "rate": "-4%", "pitch": "+1Hz",
        "tiktok_code": "zh_001", "name": "Xiaoyi (Tự nhiên, trong trẻo)"
    },

    # --- TIẾNG HÀN (KO) - TỐC ĐỘ CHUẨN ĐỂ RÕ PHỤ ÂM BẬT HƠI/CĂNG ---
    ("ko", "nam", "injoon"): {
        "engine": "edge", "voice": "ko-KR-InJoonNeural", "rate": "-4%", "pitch": "-1Hz",
        "tiktok_code": "kr_004", "name": "InJoon (Seoul - Nam trầm ấm)"
    },
    ("ko", "nam", "hyunsu"): {
        "engine": "edge", "voice": "ko-KR-HyunsuMultilingualNeural", "rate": "-3%", "pitch": "+1Hz",
        "tiktok_code": "kr_002", "name": "Hyunsu (Seoul - Nam oppa tự nhiên)"
    },
    ("ko", "nu", "sun_hi"): {
        "engine": "edge", "voice": "ko-KR-SunHiNeural", "rate": "-4%", "pitch": "+0Hz",
        "tiktok_code": "kr_003", "name": "SunHi (Seoul - Nữ thanh lịch)"
    },

    # --- TIẾNG NHẬT (JA) - TỐC ĐỘ CHUẨN ĐỂ RÕ ÂM NGẮT VÀ TRƯỜNG ÂM ---
    ("ja", "nam", "keita"): {
        "engine": "edge", "voice": "ja-JP-KeitaNeural", "rate": "-4%", "pitch": "-1Hz",
        "tiktok_code": "jp_006", "name": "Keita (Tokyo - Nam trầm đĩnh đạc)"
    },
    ("ja", "nu", "nanami"): {
        "engine": "edge", "voice": "ja-JP-NanamiNeural", "rate": "-4%", "pitch": "+0Hz",
        "tiktok_code": "jp_001", "name": "Nanami (Tokyo - Nữ trong trẻo anime)"
    },
}

AUDIO_CACHE = {}
MAX_AUDIO_CACHE = 150
IN_FLIGHT_TTS = {}
IN_FLIGHT_LOCK = threading.Lock()

def _cache_audio(key, data):
    with AUDIO_CACHE_LOCK:
        if len(AUDIO_CACHE) >= MAX_AUDIO_CACHE:
            try:
                oldest_key = next(iter(AUDIO_CACHE))
                AUDIO_CACHE.pop(oldest_key, None)
            except Exception:
                pass
        AUDIO_CACHE[key] = data


def resolve_voice_profile(lang: str = "vi", gender: str = "", style: str = ""):
    """Giải mã hồ sơ giọng đọc ưu tiên khớp style + lang trước để tránh nhầm giới tính."""
    lang = (lang or "vi").strip().lower()
    gender = (gender or "").strip().lower()
    style = (style or "").strip().lower()

    if gender and style and (lang, gender, style) in VOICE_PROFILES:
        return (lang, gender, style), VOICE_PROFILES[(lang, gender, style)]
    if style:
        for k, v in VOICE_PROFILES.items():
            if k[0] == lang and k[2] == style:
                return k, v
    if gender:
        for k, v in VOICE_PROFILES.items():
            if k[0] == lang and k[1] == gender:
                return k, v
    for k, v in VOICE_PROFILES.items():
        if k[0] == lang:
            return k, v
    return ("vi", "nam", "adam"), VOICE_PROFILES[("vi", "nam", "adam")]


def list_voice_profiles_by_lang():
    grouped = {}
    for (lang, gender, style), prof in VOICE_PROFILES.items():
        display_name = prof.get("name", style)
        grouped.setdefault(lang, []).append({
            "id": style,
            "lang": lang,
            "gender": gender,
            "style": style,
            "label": display_name,
            "name": display_name,
            "engine": prof.get("engine", "edge"),
            "voice": prof.get("voice", ""),
        })
    return grouped


def analyze_phonetics(text, lang):
    """Ủy thác chẩn đoán lỗi âm vị chuẩn về PhoneticAssessmentEngine."""
    return PhoneticAssessmentEngine.quick_evaluate(text, lang)

# THUẬT TOÁN TỔNG HỢP ÂM THANH NATIVE (TIKTOK PYTHON CODE + NEURAL PROSODY)
def fetch_tiktok_tts(text: str, voice_code: str, session_id: str = None) -> bytes:
    """
    Gọi trực tiếp speech engine của TikTok bằng code Python thuần (không thông qua API trả phí của bên thứ 3).
    Hỗ trợ session_id (từ biến môi trường TIKTOK_SESSION_ID hoặc truyền vào) để vượt kiểm duyệt xác thực của ByteDance.
    """
    if not text or not voice_code or not HAS_REQUESTS:
        return None

    sess_id = session_id or os.environ.get("TIKTOK_SESSION_ID", "").strip()

    endpoints = [
        "https://api16-normal-v6.tiktokv.com/media/api/text/speech/invoke/",
        "https://api16-normal-c-useast1a.tiktokv.com/media/api/text/speech/invoke/",
        "https://api22-normal-c-useast1a.tiktokv.com/media/api/text/speech/invoke/"
    ]

    headers = {
        "User-Agent": "com.zhiliaoapp.musically/2022600030 (Linux; U; Android 7.1.2; en_US; SM-G965N Build/QP1A.190711.020; Cronet/TTNetVersion:5f9540e5 2021-11-27 QuicVersion:47946d2a)",
        "Accept": "application/json"
    }
    if sess_id:
        headers["Cookie"] = f"sessionid={sess_id}"

    for ep in endpoints:
        try:
            resp = requests.post(
                ep,
                params={
                    "text_speaker": voice_code,
                    "req_text": text,
                    "speaker_map_type": "0",
                    "aid": "1233"
                },
                headers=headers,
                timeout=3.5
            )
            if resp.status_code == 200:
                res_json = resp.json()
                if res_json.get("message") == "success" and "data" in res_json:
                    vdata = res_json["data"].get("vdata")
                    if vdata:
                        audio_b = base64.b64decode(vdata)
                        if len(audio_b) > 0:
                            return audio_b
        except Exception:
            pass
    return None

def fetch_google_tts(text: str, lang: str = "vi") -> bytes:
    """
    Gọi trực tiếp Google Text-to-Speech Engine cho giọng đọc Chị Google quốc dân hoàn toàn khác biệt.
    Không yêu cầu API Key, hoạt động độc lập và ổn định, hỗ trợ nối câu cho văn bản dài.
    """
    if not text or not HAS_REQUESTS:
        return None
    # Google TTS giới hạn độ dài mỗi lượt gọi ~180 ký tự. Tự động chia tách câu và nối audio.
    chunks = []
    if len(text) <= 150:
        chunks = [text]
    else:
        raw_parts = re.split(r'(?<=[,\.\?!;:])\s+', text)
        cur = ""
        for p in raw_parts:
            if len(p) > 140:
                words = p.split()
                for w in words:
                    if len(cur) + len(w) + 1 < 140:
                        cur = (cur + " " + w).strip()
                    else:
                        if cur:
                            chunks.append(cur)
                        cur = w
            elif len(cur) + len(p) < 140:
                cur = (cur + " " + p).strip()
            else:
                if cur:
                    chunks.append(cur)
                cur = p
        if cur:
            chunks.append(cur)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    result_bytes = bytearray()
    for chunk in chunks:
        c_text = chunk.strip()
        if not c_text:
            continue
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={urllib.parse.quote(c_text)}&tl={lang}&client=tw-ob"
        try:
            resp = requests.get(url, headers=headers, timeout=5.0)
            if resp.status_code == 200 and len(resp.content) > 200:
                result_bytes.extend(resp.content)
        except Exception as e:
            print(f"[Google TTS Error] {e}")
            break

    if len(result_bytes) > 0:
        return bytes(result_bytes)
    return None

def fetch_fpt_tts(text: str, voice: str = "banmai", speed: str = "1", api_key: str = None) -> bytes:
    """
    Kết nối API chính thức của FPT.AI (Giọng Ban Mai, Lê Minh review phim quốc dân).
    Tự động đọc biến môi trường FPT_API_KEY.
    """
    if not text or not HAS_REQUESTS:
        return None

    key = api_key or os.environ.get("FPT_API_KEY", "").strip()
    if not key:
        return None

    url = "https://api.fpt.ai/hmi/tts/v5"
    headers = {
        "api-key": key,
        "voice": voice,
        "speed": str(speed),
        "format": "mp3"
    }

    try:
        resp = requests.post(url, data=text.encode("utf-8"), headers=headers, timeout=6)
        if resp.status_code == 200:
            res_data = resp.json()
            if res_data.get("error") == 0:
                async_url = res_data.get("async")
                if async_url:
                    for _ in range(8):
                        time.sleep(1.0)
                        check = requests.get(async_url, timeout=4)
                        if check.status_code == 200 and len(check.content) > 1000:
                            return check.content
                        elif check.status_code == 404:
                            continue
                        else:
                            break
    except Exception as e:
        print(f"[FPT TTS Error] {e}")
    return None

def fetch_vbee_tts(text: str, voice: str = "hn_female_thuha_news_48k", speed: str = "1.0", api_key: str = None) -> bytes:
    """
    Kết nối API chính thức của Vbee TTS (Giọng Thu Hà Bắc Bộ ngọt ngào, Thảo Chi Nam Bộ ngọt lịm).
    Tự động đọc biến môi trường VBEE_API_KEY hoặc VBEE_TOKEN.
    """
    if not text or not HAS_REQUESTS:
        return None

    key = api_key or os.environ.get("VBEE_API_KEY", "").strip() or os.environ.get("VBEE_TOKEN", "").strip()
    if not key:
        return None

    endpoints = [
        "https://vbee.vn/api/v1/tts",
        "https://api.vbee.ai/api/v1/tts",
    ]
    headers = {
        "Content-Type": "application/json",
        "User-Token": key
    }
    payload = {
        "text": text,
        "voice": voice,
        "input_type": "text",
        "audio_format": "mp3",
        "bit_rate": "128",
        "speed": str(speed),
        "effect": "none"
    }

    for ep in endpoints:
        try:
            resp = requests.post(ep, json=payload, headers=headers, timeout=5.0)
            if resp.status_code == 200:
                res_data = resp.json()
                if res_data.get("status") == "success" or res_data.get("code") == 200:
                    audio_url = res_data.get("audio_url") or res_data.get("audio_link") or (res_data.get("result") or {}).get("audio_link")
                    if audio_url:
                        audio_res = requests.get(audio_url, timeout=5.0)
                        if audio_res.status_code == 200 and len(audio_res.content) > 1000:
                            return audio_res.content
        except Exception as e:
            print(f"[Vbee TTS Error] {e}")
    return None

def _post_whisper_multipart(url: str, api_key: str, model: str, audio_bytes: bytes, lang: str, ext: str = "webm") -> str:
    """Gửi multipart/form-data tới OpenAI/Groq Whisper Transcription API (chỉ khi có API key)."""
    if not api_key or not audio_bytes:
        return ""
    boundary = f"----LumiSTTBoundary{int(time.time() * 1000)}"
    mime_map = {"wav": "audio/wav", "ogg": "audio/ogg", "webm": "audio/webm", "mp3": "audio/mpeg"}
    mime = mime_map.get(ext, "audio/webm")
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\n{model}\r\n".encode("utf-8"),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\n{lang[:2]}\r\n".encode("utf-8"),
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"speech.{ext}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n"
        ).encode("utf-8") + audio_bytes + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "RobotLumi/9.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return str(data.get("text") or "").strip()


_STT_MUSIC_HALLUCINATION_RE = re.compile(
    r"^\s*(?:"
    r"[\u266a\u266b\u266c\u2669\s.,!?~\-*]+"
    r"|\[(?:am nhac|âm nhạc|music|nhac nen|nhạc nền|applause|tieng vo tay|tiếng vỗ tay|silence|laughter|blank_audio)\]"
    r"|\((?:am nhac|âm nhạc|music|nhac nen|nhạc nền|tiếng nhạc|tieng nhac)\)"
    r"|(?:hãy\s+)?(?:đăng\s*ký|subscribe|like\s*(?:và|and)\s*subscribe)(?:\s+(?:cho\s+)?(?:kênh|channel).*)?[.\s!]*"
    r"|cảm\s*ơn\s*(?:các\s*bạn\s*)?đã\s*(?:theo\s*dõi|xem\s*video|lắng\s*nghe)[.\s!]*"
    r"|(?:thank\s+you|thanks?)\s+for\s+watching[.\s!]*"
    r"|subtitles?\s+by\s+.*$"
    r"|amara\.org.*$"
    r"|(?:mbc|kbs|sbs)\s*뉴스.*$"
    r"|시청해\s*주셔서\s*감사합니다[.\s!]*"
    r"|구독과\s*좋아요.*$"
    r"|ご視聴ありがとうございました[。\s!！]*"
    r"|チャンネル登録.*$"
    r"|字幕由.*$"
    r"|请不吝点赞.*$"
    r"|感谢观看[。\s!！]*"
    r")\s*$",
    re.IGNORECASE,
)


def _clean_stt_music_hallucinations(text: str) -> str:
    """Loại bỏ chú thích nhạc nền / hallucination phổ biến khi loa laptop phát nhạc."""
    clean = re.sub(r"[\u266a\u266b\u266c\u2669]", " ", str(text or "")).strip()
    clean = re.sub(r"\s+", " ", clean).strip()
    if not clean:
        return ""
    if _STT_MUSIC_HALLUCINATION_RE.match(clean):
        return ""
    return clean


def _is_probable_music_wav(wav_bytes: bytes) -> bool:
    """Phân tích phổ nhanh (Goertzel bass 70-190Hz vs formant 400-2600Hz + độ liên tục) phát hiện nhạc nền."""
    if not wav_bytes or not wav_bytes.startswith(b"RIFF") or len(wav_bytes) < 6400:
        return False
    try:
        import io
        import math
        import wave

        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            sr = wf.getframerate()
            sw = wf.getsampwidth()
            ch = wf.getnchannels()
            nframes = wf.getnframes()
            if sw != 2 or sr < 8000 or nframes < int(sr * 0.6):
                return False
            raw = wf.readframes(min(nframes, int(sr * 4.0)))
        samples = struct.unpack(f"<{len(raw) // 2}h", raw)
        if ch > 1:
            samples = samples[::ch]
        n = len(samples)
        if n < int(sr * 0.6):
            return False

        # 1) Frame RMS continuity (nhạc nền có năng lượng đều liên tục, giọng nói có khoảng ngắt âm tiết)
        win = max(160, int(sr * 0.03))
        frame_rms = []
        for i in range(0, n - win + 1, win):
            seg = samples[i:i + win]
            rms = math.sqrt(sum(s * s for s in seg) / float(win)) / 32768.0
            frame_rms.append(rms)
        if not frame_rms:
            return False
        peak_rms = max(frame_rms)
        if peak_rms < 0.015:
            return False
        active_ratio = sum(1 for r in frame_rms if r >= peak_rms * 0.35) / float(len(frame_rms))

        # 2) Goertzel band-energy ratio: Bass (90, 140, 180 Hz) vs Human Speech Formants (500, 1000, 1800, 2500 Hz)
        probe = [s / 32768.0 for s in samples[:min(n, int(sr * 1.5))]]

        def _goertzel(freq_hz: float) -> float:
            w = 2.0 * math.pi * freq_hz / float(sr)
            coeff = 2.0 * math.cos(w)
            s_prev = 0.0
            s_prev2 = 0.0
            for x in probe:
                s_cur = x + coeff * s_prev - s_prev2
                s_prev2 = s_prev
                s_prev = s_cur
            return max(0.0, s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2)

        bass_e = _goertzel(90.0) + _goertzel(140.0) + _goertzel(185.0)
        voice_e = _goertzel(500.0) + _goertzel(1000.0) + _goertzel(1800.0) + _goertzel(2500.0)
        bass_to_voice = bass_e / (voice_e + 1e-9)

        # Nhạc nền rõ rệt: năng lượng bass áp đảo vùng formant giọng nói VÀ phát liên tục không có khoảng nghỉ
        return bool(bass_to_voice >= 1.85 and active_ratio >= 0.78)
    except Exception:
        return False


def _isolate_voice_wav_for_stt(audio_bytes: bytes, ext: str = "webm") -> bytes:
    """Lọc thông dải giọng người (200Hz-3600Hz) bằng ffmpeg để loại bỏ tiếng bass/treble nhạc laptop trước khi STT."""
    ffmpeg_bin = _find_tts_ffmpeg()
    if not ffmpeg_bin or not audio_bytes:
        return b""
    in_path = None
    out_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tf_in:
            tf_in.write(audio_bytes)
            in_path = tf_in.name
        out_path = in_path + ".voice16k.wav"
        cmd = [
            ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error",
            "-i", in_path,
            "-ac", "1", "-ar", "16000",
            "-af", "highpass=f=200,lowpass=f=3600,afftdn=nf=-22",
            out_path,
        ]
        res = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=4.5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if res.returncode == 0 and os.path.isfile(out_path) and os.path.getsize(out_path) >= 800:
            with open(out_path, "rb") as f:
                return f.read()
    except Exception:
        pass
    finally:
        for p in (in_path, out_path):
            if p and os.path.exists(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass
    return b""


def recognize_speech_audio(audio_bytes: bytes, lang: str = "vi") -> str:
    """
    Backend STT đa tầng kèm Lọc tách nhạc Laptop / Giọng ngoài:
    0) Lọc thông dải giọng nói 200-3600Hz + kiểm tra nhạc nền liên tục
    1) faster-whisper cục bộ (nếu đã cài trên Linux/Raspberry Pi/Jetson)
    2) Groq Whisper (GROQ_API_KEY)
    3) OpenAI Whisper (OPENAI_API_KEY)
    4) Google Speech API v2 (GOOGLE_SPEECH_API_KEY)
    Trả về "" trung thực nếu không có engine khả dụng hoặc clip chỉ chứa nhạc nền.
    """
    if not audio_bytes or len(audio_bytes) < 400 or len(audio_bytes) > MAX_STT_AUDIO_BYTES:
        return ""

    lang_code = (lang or "vi").lower()[:2]
    ext = "webm"
    content_type = "audio/l16; rate=16000"
    if audio_bytes.startswith(b"RIFF"):
        ext = "wav"
        content_type = "audio/wav"
    elif audio_bytes.startswith(b"\x1aE\xdf\xa3") or b"webm" in audio_bytes[:32].lower():
        ext = "webm"
        content_type = "audio/webm; codecs=opus"
    elif audio_bytes.startswith(b"OggS"):
        ext = "ogg"
        content_type = "audio/ogg; codecs=opus"

    # Kiểm tra & tách giọng nói khỏi nhạc loa laptop nếu music_guard_enabled đang bật
    music_guard_on = True
    try:
        from lumi_os.server.app import RUNTIME_SUPERVISOR
        tuning_now = RUNTIME_SUPERVISOR.get_tuning()
        music_guard_on = bool(tuning_now.get("music_guard_enabled", True))
    except Exception:
        pass

    if music_guard_on:
        if ext == "wav" and _is_probable_music_wav(audio_bytes):
            return ""
        isolated_wav = _isolate_voice_wav_for_stt(audio_bytes, ext=ext)
        if isolated_wav:
            if _is_probable_music_wav(isolated_wav):
                return ""
            audio_bytes = isolated_wav
            ext = "wav"
            content_type = "audio/wav"

    # 1. Local faster-whisper (100% offline fallback nếu đã cài)
    try:
        from faster_whisper import WhisperModel  # type: ignore
        model_size = os.environ.get("STT_WHISPER_MODEL", "base")
        if not hasattr(recognize_speech_audio, "_whisper_model"):
            with _WHISPER_MODEL_LOCK:
                if not hasattr(recognize_speech_audio, "_whisper_model"):
                    recognize_speech_audio._whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tf:
            tf.write(audio_bytes)
            tmp_audio = tf.name
        try:
            segs, _ = recognize_speech_audio._whisper_model.transcribe(tmp_audio, language=lang_code, vad_filter=True)
            txt = " ".join(s.text.strip() for s in segs if getattr(s, "text", "").strip() and getattr(s, "no_speech_prob", 0.0) < 0.72).strip()
            txt = _clean_stt_music_hallucinations(txt)
            if txt:
                return txt
        finally:
            try:
                os.unlink(tmp_audio)
            except OSError:
                pass
    except ImportError:
        pass
    except Exception as e:
        print(f"[STT faster-whisper log] {scrub_secrets(str(e))}")

    # 2. Groq Whisper (siêu tốc)
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            txt = _post_whisper_multipart(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                groq_key,
                os.environ.get("GROQ_STT_MODEL", "whisper-large-v3-turbo"),
                audio_bytes,
                lang_code,
                ext=ext,
            )
            txt = _clean_stt_music_hallucinations(txt)
            if txt:
                return txt
        except Exception as e:
            print(f"[STT Groq Whisper log] {scrub_secrets(str(e))}")

    # 3. OpenAI Whisper
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if openai_key:
        try:
            txt = _post_whisper_multipart(
                "https://api.openai.com/v1/audio/transcriptions",
                openai_key,
                os.environ.get("OPENAI_STT_MODEL", "whisper-1"),
                audio_bytes,
                lang_code,
                ext=ext,
            )
            txt = _clean_stt_music_hallucinations(txt)
            if txt:
                return txt
        except Exception as e:
            print(f"[STT OpenAI Whisper log] {scrub_secrets(str(e))}")

    # 3b. Gemini Multimodal Audio STT (chạy trực tiếp audio/webm hoặc audio/wav không cần ffmpeg)
    gemini_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY")
        or ""
    ).strip()
    if gemini_key and len(gemini_key) >= 15 and "local_mock" not in gemini_key.lower() and "your_" not in gemini_key.lower():
        try:
            lang_names = {"vi": "Vietnamese", "en": "English", "zh": "Chinese", "ko": "Korean", "ja": "Japanese"}
            lang_label = lang_names.get(lang_code, "Vietnamese")
            mime_map = {"wav": "audio/wav", "webm": "audio/webm", "ogg": "audio/ogg"}
            mime_type = mime_map.get(ext, "audio/webm")
            b64_audio = base64.b64encode(audio_bytes).decode("ascii")
            candidate_models = []
            for m_raw in (
                os.environ.get("GEMINI_STT_MODEL", "").strip(),
                "gemini-2.5-flash",
                os.environ.get("GEMINI_MODEL", "").strip(),
            ):
                m_clean = m_raw.replace("models/", "").strip()
                if m_clean and m_clean not in candidate_models:
                    candidate_models.append(m_clean)
            payload_obj = {
                "contents": [{
                    "parts": [
                        {
                            "text": (
                                f"Transcribe the spoken human speech verbatim in {lang_label}. "
                                "Return ONLY the plain spoken transcript without quotes, markdown, or explanation. "
                                "If there is only silence, ambient noise, or background music with no clear spoken command, return an empty string."
                            )
                        },
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": b64_audio,
                            }
                        },
                    ]
                }],
                "generationConfig": {"temperature": 0.0, "maxOutputTokens": 120},
            }
            req_body = json.dumps(payload_obj).encode("utf-8")
            for g_model in candidate_models:
                try:
                    g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{g_model}:generateContent"
                    req = urllib.request.Request(
                        g_url,
                        data=req_body,
                        headers={
                            "Content-Type": "application/json",
                            "x-goog-api-key": gemini_key,
                            "User-Agent": "RobotLumi/9.0",
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=8.0) as resp:
                        res_data = json.loads(resp.read().decode("utf-8", errors="replace"))
                    cands = res_data.get("candidates") or []
                    parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
                    txt = " ".join(str(p.get("text", "")).strip() for p in parts if isinstance(p, dict)).strip()
                    txt = _clean_stt_music_hallucinations(txt)
                    if txt:
                        return txt
                except Exception:
                    continue
        except Exception as e:
            print(f"[STT Gemini Audio log] {scrub_secrets(str(e))}")

    # 4. Google Speech API v2 (chỉ gọi khi có GOOGLE_SPEECH_API_KEY)
    loc_map = {
        "vi": "vi-VN",
        "en": "en-US",
        "zh": "zh-CN",
        "ko": "ko-KR",
        "ja": "ja-JP",
    }
    target_locale = loc_map.get(lang_code, "vi-VN")
    google_speech_key = os.environ.get("GOOGLE_SPEECH_API_KEY", "").strip()
    if not google_speech_key:
        return ""
    try:
        url = f"https://www.google.com/speech-api/v2/recognize?output=json&lang={target_locale}&key={google_speech_key}"
        headers = {
            "Content-Type": content_type,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)",
        }
        req = urllib.request.Request(url, data=audio_bytes, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            raw_resp = resp.read().decode("utf-8", errors="replace")
            for line in raw_resp.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    result_list = data.get("result", [])
                    if result_list and isinstance(result_list, list):
                        alt = result_list[0].get("alternative", [])
                        if alt and isinstance(alt, list):
                            transcript = _clean_stt_music_hallucinations(alt[0].get("transcript", "").strip())
                            if transcript:
                                return transcript
                except Exception:
                    continue
    except Exception as e:
        print(f"[STT Backend Processing Log] {scrub_secrets(str(e))}")

    return ""

_FFMPEG_BIN_CACHE = {"checked": False, "path": None}


def _find_tts_ffmpeg() -> str:
    if _FFMPEG_BIN_CACHE["checked"]:
        return _FFMPEG_BIN_CACHE["path"]
    exe = shutil.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            cand = imageio_ffmpeg.get_ffmpeg_exe()
            if cand and os.path.isfile(cand):
                exe = cand
        except Exception:
            exe = None
    _FFMPEG_BIN_CACHE["checked"] = True
    _FFMPEG_BIN_CACHE["path"] = exe
    return exe


def _enhance_tts_clarity_mp3(raw_audio: bytes) -> bytes:
    """Tối ưu hóa độ rõ âm giọng nói (Vocal Presence EQ + Broadcast Compressor + Limiter) không gây méo tiếng."""
    if not raw_audio or len(raw_audio) < 400:
        return raw_audio
    ffmpeg = _find_tts_ffmpeg()
    if not ffmpeg:
        return raw_audio
    af_chain = (
        "highpass=f=90,"
        "equalizer=f=2800:t=q:w=1.2:g=2.5,"
        "acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60:makeup=2.2,"
        "alimiter=limit=0.92"
    )
    try:
        proc = subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error",
                "-i", "pipe:0",
                "-ac", "1", "-ar", "24000",
                "-af", af_chain,
                "-c:a", "libmp3lame", "-b:a", "96k",
                "-f", "mp3", "pipe:1",
            ],
            input=raw_audio,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=3.5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode == 0 and proc.stdout and len(proc.stdout) > 400:
            return proc.stdout
    except Exception:
        pass
    return raw_audio


async def generate_edge_tts(text, voice_name, rate="-2%", pitch="+0Hz", volume="+15%"):
    """Sinh giọng Microsoft Neural HD với IPv4 + SentenceBoundary (nhanh <1s, tránh treo IPv6/NoAudioReceived)."""
    last_err = None
    try:
        import aiohttp as _aiohttp
    except Exception:
        _aiohttp = None
    etts = _get_edge_tts()
    if etts is None:
        raise RuntimeError("edge_tts chưa được cài đặt")
    for attempt in range(3):
        connector = _aiohttp.TCPConnector(family=socket.AF_INET) if _aiohttp else None
        try:
            kwargs = {
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
                "boundary": "SentenceBoundary",
            }
            if connector is not None:
                kwargs["connector"] = connector
            comm = etts.Communicate(text, voice_name, **kwargs)
            audio_data = bytearray()

            async def _drain():
                async for chunk in comm.stream():
                    if chunk['type'] == 'audio':
                        audio_data.extend(chunk['data'])

            await asyncio.wait_for(_drain(), timeout=3.8)
            if len(audio_data) > 200:
                return bytes(audio_data)
        except Exception as exc:
            last_err = exc
            if attempt < 2:
                await asyncio.sleep(0.2 * (attempt + 1))
        finally:
            if connector is not None and not connector.closed:
                await connector.close()
    if last_err is not None:
        raise last_err
    return b""


def convert_to_natural_ssml(text, lang="vi"):
    if not text:
        return ""
    processed = " ".join(text.split())

    if lang == "vi":
        # 1. Gỡ ký tự Markdown nhấn mạnh nhưng giữ nguyên chữ hoa/thường để tránh TTS đánh vần chữ IN HOA
        processed = re.sub(r'\*{1,2}([^\*]+)\*{1,2}', lambda m: m.group(1), processed)

        # 1b. Thêm nhịp thở lấy hơi tự nhiên cho đại từ xưng hô ngọt ngào, thân mật
        vocatives = [
            "cậu ơi", "bạn ơi", "anh ơi", "chị ơi", "em ơi", "dạ vâng", "vâng ạ", "dạ thưa"
        ]
        for voc in vocatives:
            pattern = re.compile(rf'\b({voc})\b(?!\s*[,—\.\?!])', re.IGNORECASE)
            processed = pattern.sub(r'\1,', processed)

        # 2. Xử lý từ nối, trạng từ diễn thuyết: thêm dấu phẩy ngắt ý
        connectors = [
            "tuy nhiên", "nhưng mà", "đặc biệt là", "thật ra", "chính vì vậy",
            "hơn nữa", "thậm chí", "chắc chắn", "ví dụ như", "bởi vì", "do đó"
        ]
        for conn in connectors:
            pattern = re.compile(rf'\b({conn})\b(?!\s*[,—\.\?!])', re.IGNORECASE)
            processed = pattern.sub(r'\1,', processed)

        # 3. Bảo toàn dấu câu và đảm bảo có khoảng trắng sau dấu câu cho bộ phân tách âm vị
        processed = re.sub(r'([,\.\?!;:])([^\s])', r'\1 \2', processed)
        processed = re.sub(r'\s*—\s*', ', ', processed)

    elif lang == "zh":
        processed = re.sub(r'([，、。！？])([^\s])', r'\1 \2', processed)

    elif lang == "ja":
        processed = re.sub(r'([、。！？])([^\s])', r'\1 \2', processed)

    elif lang == "ko":
        processed = re.sub(r'([,\.\?!])([^\s])', r'\1 \2', processed)

    else:
        connectors = ["however", "furthermore", "for example", "therefore", "in addition"]
        for conn in connectors:
            pattern = re.compile(rf'\b({conn})\b(?!\s*[,—\.\?!])', re.IGNORECASE)
            processed = pattern.sub(r'\1,', processed)
        processed = re.sub(r'([,\.\?!;:])([^\s])', r'\1 \2', processed)

    return " ".join(processed.split())

def _synthesize_audio_internal(cache_key, text, lang="vi", gender="nam", style="adam", prefer_tiktok=False, custom_rate=None, custom_pitch=None, vbee_token=None, fpt_token=None, prefer_fast=False):
    # Chế độ siêu tốc <350ms để phát âm thanh tức thì đồng bộ cùng văn bản
    if prefer_fast:
        g_bytes = fetch_google_tts(text, lang=lang)
        if g_bytes:
            _cache_audio(cache_key, g_bytes)
            return g_bytes

    # Tìm cấu hình giọng chuẩn xác (ưu tiên lang+style trước khi fallback sang gender)
    _, profile = resolve_voice_profile(lang=lang, gender=gender, style=style)

    voice_name = profile.get("voice", "vi-VN-NamMinhNeural")
    
    # Tinh chỉnh tốc độ tương đối (Delta Speed Scaling) - Bảo toàn nhịp điệu riêng của từng giọng
    default_rate = profile.get("rate", "+0%")
    rate = default_rate
    if custom_rate:
        digits = re.findall(r'[-+]?\d*\.?\d+', str(custom_rate))
        if digits:
            try:
                val = float(digits[0])
                if 'x' in str(custom_rate).lower() or (0.4 <= val <= 2.5 and '%' not in str(custom_rate)):
                    pct = int(round((val - 1.0) * 100))
                    if pct != 0:
                        base_r = int(re.findall(r'[-+]?\d+', default_rate)[0]) if re.findall(r'[-+]?\d+', default_rate) else 0
                        final_r = max(-50, min(100, base_r + pct))
                        rate = f"{'+' if final_r >= 0 else ''}{final_r}%"
                    else:
                        rate = default_rate
                else:
                    val_int = max(-50, min(100, int(round(val))))
                    rate = f"{'+' if val_int >= 0 else ''}{val_int}%"
            except Exception:
                rate = default_rate

    # Tinh chỉnh cao độ tương đối (Delta Pitch Offset) - Bảo toàn cao độ đặc trưng của từng hồ sơ
    default_pitch = profile.get("pitch", "+0Hz")
    pitch = default_pitch
    if custom_pitch:
        digits = re.findall(r'[-+]?\d+', str(custom_pitch))
        if digits:
            try:
                val_p = int(digits[0])
                if val_p != 0:
                    base_p = int(re.findall(r'[-+]?\d+', default_pitch)[0]) if re.findall(r'[-+]?\d+', default_pitch) else 0
                    final_p = max(-20, min(20, base_p + val_p))
                    pitch = f"{'+' if final_p >= 0 else ''}{final_p}Hz"
                else:
                    pitch = default_pitch
            except Exception:
                pitch = default_pitch

    tiktok_code = profile.get("tiktok_code")

    # 0. Nếu là giọng Thanh Huyền: Chỉ phát bản thu tĩnh khi nghe thử hoặc yêu cầu mẫu phát biểu mẫu, đối với các câu nói đối thoại khác sẽ tổng hợp Neural chuẩn
    is_sample_preview = any(k in text.lower() for k in ["bản thu studio", "khám phá một tính năng", "thử giọng", "mẫu giọng", "preview"]) or len(text.strip()) < 10
    if (profile.get("engine") == "custom_sample" or style in ["thanh_huyen", "thanh-huyen"]) and is_sample_preview:
        sample_path = os.path.join(ROOT, profile.get("sample_file", "thanh-huyen.mp3"))
        if not os.path.isfile(sample_path):
            sample_path = os.path.join(ROOT, "data", "assets", "audio_samples", "thanh-huyen.mp3")
        if not os.path.isfile(sample_path):
            sample_path = os.path.join(ROOT, "web", "assets", "thanh-huyen.mp3")
        if not os.path.isfile(sample_path):
            sample_path = os.path.join(ROOT, "web", "thanh-huyen.mp3")
        if os.path.isfile(sample_path):
            with open(sample_path, "rb") as f:
                sample_bytes = f.read()
            if len(sample_bytes) > 0:
                _cache_audio(cache_key, sample_bytes)
                return sample_bytes

    # 0a. Nếu là cấu hình Google TTS (Chị Google Quốc Dân)
    if profile.get("engine") == "google" or style in ["chi_google", "google"]:
        g_bytes = fetch_google_tts(text, lang=lang)
        if g_bytes:
            _cache_audio(cache_key, g_bytes)
            return g_bytes

    # 0b. Nếu là cấu hình Vbee (Thu Hà Sweet / Thảo Chi Sweet) và có VBEE_API_KEY hoặc vbee_token
    if profile.get("engine") == "vbee" or "vbee" in style or profile.get("vbee_voice"):
        vbee_voice = profile.get("vbee_voice", "hn_female_thuha_news_48k")
        vbee_bytes = fetch_vbee_tts(text, voice=vbee_voice, speed="1.0", api_key=vbee_token)
        if vbee_bytes:
            _cache_audio(cache_key, vbee_bytes)
            return vbee_bytes

    # 1. Nếu là cấu hình FPT.AI (Ban Mai / Lê Minh) và có FPT_API_KEY hoặc fpt_token
    if profile.get("engine") == "fpt" or style in ["ban_mai", "le_minh"]:
        fpt_voice = profile.get("fpt_voice", "banmai")
        fpt_bytes = fetch_fpt_tts(text, voice=fpt_voice, speed="1", api_key=fpt_token)
        if fpt_bytes:
            _cache_audio(cache_key, fpt_bytes)
            return fpt_bytes

    # 2. Nếu ưu tiên TikTok Engine (hoặc style là adam_tiktok), thử gọi TikTok trước bằng Python code
    if prefer_tiktok and tiktok_code:
        tt_bytes = fetch_tiktok_tts(text, tiktok_code)
        if tt_bytes:
            _cache_audio(cache_key, tt_bytes)
            return tt_bytes

    # 3. Sinh âm thanh bằng Microsoft Neural Prosody (SentenceBoundary + volume +15% + retry + tăng độ rõ)
    if HAS_EDGE_TTS:
        try:
            ssml_text = convert_to_natural_ssml(text, lang)
            worker = _get_tts_worker()
            if worker:
                data = worker.run(generate_edge_tts(ssml_text, voice_name, rate=rate, pitch=pitch), timeout=8.5)
            else:
                loop = asyncio.new_event_loop()
                try:
                    asyncio.set_event_loop(loop)
                    data = loop.run_until_complete(asyncio.wait_for(generate_edge_tts(ssml_text, voice_name, rate=rate, pitch=pitch), timeout=8.5))
                finally:
                    loop.close()
            if data and len(data) > 0:
                data = _enhance_tts_clarity_mp3(data)
                _cache_audio(cache_key, data)
                return data
        except Exception as e:
            print(f"[TTS Edge-TTS Error/Fallback to Google] {e}")

    # 4. Fallback trực tiếp sang Google TTS (có tăng cường độ rõ & âm lượng) nếu Edge-TTS lỗi
    g_bytes = fetch_google_tts(text, lang=lang)
    if g_bytes:
        g_bytes = _enhance_tts_clarity_mp3(g_bytes)
        _cache_audio(cache_key, g_bytes)
        return g_bytes

    # 5. Fallback cuối cùng nếu có lỗi mạng: thử TikTok nếu chưa thử
    if tiktok_code:
        tt_bytes = fetch_tiktok_tts(text, tiktok_code)
        if tt_bytes:
            tt_bytes = _enhance_tts_clarity_mp3(tt_bytes)
            _cache_audio(cache_key, tt_bytes)
            return tt_bytes

    return None


def _normalize_tts_rate_key(custom_rate):
    if not custom_rate:
        return None
    raw = str(custom_rate).strip().lower()
    if raw in ("1", "1.0", "1.00", "1x", "1.0x", "1.00x", "+0%", "0%", "0"):
        return None
    return raw


def _normalize_tts_pitch_key(custom_pitch):
    if not custom_pitch:
        return None
    raw = str(custom_pitch).strip().lower()
    if raw in ("0", "0hz", "+0hz", "-0hz"):
        return None
    return raw


def get_audio_bytes(text, lang="vi", gender="nam", style="adam", prefer_tiktok=False, custom_rate=None, custom_pitch=None, vbee_token=None, fpt_token=None, prefer_fast=False):
    resolved_key, _ = resolve_voice_profile(lang=lang, gender=gender, style=style)
    eff_lang, eff_gender, eff_style = resolved_key
    norm_rate = _normalize_tts_rate_key(custom_rate)
    norm_pitch = _normalize_tts_pitch_key(custom_pitch)
    cache_key = (eff_lang, eff_gender, eff_style, text, prefer_tiktok, norm_rate, norm_pitch, vbee_token, fpt_token, bool(prefer_fast))
    with AUDIO_CACHE_LOCK:
        cached = AUDIO_CACHE.get(cache_key)
    if cached is not None:
        return cached

    with IN_FLIGHT_LOCK:
        with AUDIO_CACHE_LOCK:
            cached = AUDIO_CACHE.get(cache_key)
        if cached is not None:
            return cached
        if cache_key in IN_FLIGHT_TTS:
            ev = IN_FLIGHT_TTS[cache_key]
            is_waiter = True
        else:
            ev = threading.Event()
            IN_FLIGHT_TTS[cache_key] = ev
            is_waiter = False

    if is_waiter:
        ev.wait(timeout=10.0)
        with AUDIO_CACHE_LOCK:
            return AUDIO_CACHE.get(cache_key)

    try:
        return _synthesize_audio_internal(cache_key, text, eff_lang, eff_gender, eff_style, prefer_tiktok, norm_rate, norm_pitch, vbee_token, fpt_token, prefer_fast)
    finally:
        with IN_FLIGHT_LOCK:
            IN_FLIGHT_TTS.pop(cache_key, None)
        ev.set()

def prewarm_tts_cache():
    time.sleep(0.5)
    prewarm_phrases = [
        ("Xin chào bạn! Mình là Robot Lumi, gia sư đồng hành cùng bạn.", "vi", "nam", "adam"),
        ("Xin chào bạn! Mình là Robot Lumi, gia sư đồng hành cùng bạn.", "vi", "nu", "thanh_huyen"),
        ("Xin chào bạn! Mình là Robot Lumi, gia sư đồng hành cùng bạn.", "vi", "nu", "lumi_sweet"),
        ("Xin chào bạn! Mình là Robot Lumi, gia sư đồng hành cùng bạn.", "vi", "nu", "chi_google"),
        ("Xin chào bạn! Mình là Robot Lumi, gia sư đồng hành cùng bạn.", "vi", "nam", "minh_quan"),
        ("Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành và luyện tập giao tiếp cùng bạn hôm nay. Bạn muốn chúng ta cùng trao đổi về chủ đề gì nào?", "vi", "nam", "adam"),
        ("Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành và luyện tập giao tiếp cùng bạn hôm nay. Bạn muốn chúng ta cùng trao đổi về chủ đề gì nào?", "vi", "nu", "thanh_huyen"),
        ("Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành và luyện tập giao tiếp cùng bạn hôm nay. Bạn muốn chúng ta cùng trao đổi về chủ đề gì nào?", "vi", "nu", "lumi_sweet"),
        ("Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành và luyện tập giao tiếp cùng bạn hôm nay. Bạn muốn chúng ta cùng trao đổi về chủ đề gì nào?", "vi", "nu", "chi_google"),
        ("Mình là Robot Lumi, robot trợ giảng ngoại ngữ thông minh 5 thứ tiếng trên nền tảng ROS 2. Bạn có thể trò chuyện hoặc cùng mình luyện phát âm nhé!", "vi", "nam", "adam"),
        ("Mình là Robot Lumi, robot trợ giảng ngoại ngữ thông minh 5 thứ tiếng trên nền tảng ROS 2. Bạn có thể trò chuyện hoặc cùng mình luyện phát âm nhé!", "vi", "nu", "thanh_huyen"),
        ("Mình rất khỏe và tràn đầy năng lượng để cùng bạn luyện tập mỗi ngày!", "vi", "nam", "adam"),
        ("Mình rất khỏe và tràn đầy năng lượng để cùng bạn luyện tập mỗi ngày!", "vi", "nu", "thanh_huyen"),
        ("Tôi rất khỏe và tràn đầy năng lượng để cùng bạn luyện tập mỗi ngày!", "vi", "nam", "adam"),
        ("Không có gì đâu! Hãy kiên trì luyện tập phát âm đều đặn nhé!", "vi", "nam", "adam"),
        ("Tạm biệt bạn! Chúc bạn một ngày học tập thật hiệu quả và hẹn gặp lại!", "vi", "nam", "adam"),
        ("Tôi đã mở YouTube cho bạn.", "vi", "nam", "adam"),
        ("Tôi đã mở trình duyệt web cho bạn.", "vi", "nam", "adam"),
        ("Tôi đã mở máy tính tính toán cho bạn.", "vi", "nam", "adam"),
        ("Xin chào bạn! Tôi là Robot Lumi, rất vui được luyện tập cùng bạn hôm nay.", "vi", "nam", "adam"),
        ("Hôm nay... chúng ta sẽ cùng khám phá một tính năng - VÔ CÙNG đặc biệt - của Robot Lumi!", "vi", "nam", "adam"),
        ("Hôm nay... chúng ta sẽ cùng khám phá một tính năng - VÔ CÙNG đặc biệt - của Robot Lumi!", "vi", "nu", "thanh_huyen"),
        ("Hôm nay... chúng ta sẽ cùng khám phá một tính năng - VÔ CÙNG đặc biệt - của Robot Lumi!", "vi", "nu", "lumi_sweet"),
        ("Hôm nay... chúng ta sẽ cùng khám phá một tính năng - VÔ CÙNG đặc biệt - của Robot Lumi!", "vi", "nu", "chi_google"),
        ("Hello! I am ready to practice English with you.", "en", "nam", "adam"),
        ("你好！准备好开始今天的中文发音练习了吗？", "zh", "nam", "yunxi")
    ]
    for p_text, p_lang, p_gender, p_style in prewarm_phrases:
        try:
            get_audio_bytes(p_text, lang=p_lang, gender=p_gender, style=p_style)
        except Exception:
            pass
