#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
legacy_standalone/tts_normalizer.py
Chuan hoa van ban doc TTS hoc thuat, Tach giong song ngu (Dual-Voice Code-Switching),
Cuon chieu tung cau (Sentence-Chunked Streaming) va 4 phong cach bieu dat giong noi (v9.0).
"""
import json
import math
import os
import re
import struct
import wave


from lumi_os.paths import REPO_ROOT as ROOT_DIR
LEXICON_PATH = os.path.join(ROOT_DIR, "data", "tts_lexicon.json")
AUDIO_CONFIG_PATH = os.path.join(ROOT_DIR, "config", "audio_params.json")

_VI_DIGIT_WORDS = {
    "0": "không", "1": "một", "2": "hai", "3": "ba", "4": "bốn",
    "5": "năm", "6": "sáu", "7": "bảy", "8": "tám", "9": "chín",
}

STYLE_PRESETS = {
    "qa": {"preset": "STYLE_CONCIERGE", "rate": 1.00, "pitch_hz": 0, "sentence_pause_ms": 320, "target_lufs": -16.0},
    "free_talk": {"preset": "STYLE_CONCIERGE", "rate": 1.00, "pitch_hz": 0, "sentence_pause_ms": 320, "target_lufs": -16.0},
    "pronounce": {"preset": "STYLE_TUTOR_CLEAR", "rate": 0.85, "pitch_hz": 0, "sentence_pause_ms": 380, "target_lufs": -16.0},
    "pronunciation_drill": {"preset": "STYLE_TUTOR_CLEAR", "rate": 0.85, "pitch_hz": 0, "sentence_pause_ms": 380, "target_lufs": -16.0},
    "roleplay": {"preset": "STYLE_ROLEPLAY_DYNAMIC", "rate": 1.03, "pitch_hz": 0, "sentence_pause_ms": 280, "target_lufs": -16.0},
    "roleplay_scenario": {"preset": "STYLE_ROLEPLAY_DYNAMIC", "rate": 1.03, "pitch_hz": 0, "sentence_pause_ms": 280, "target_lufs": -16.0},
    "translate": {"preset": "STYLE_TUTOR_CLEAR", "rate": 0.94, "pitch_hz": 0, "sentence_pause_ms": 340, "target_lufs": -16.0},
    "alert": {"preset": "STYLE_ALERT_AUTHORITY", "rate": 0.95, "pitch_hz": 0, "sentence_pause_ms": 250, "target_lufs": -14.0},
}

_LEXICON_CACHE = {"mtime": 0.0, "data": {}}


def load_tts_lexicon(path: str = LEXICON_PATH) -> dict:
    try:
        st = os.stat(path)
        if st.st_mtime != _LEXICON_CACHE["mtime"]:
            with open(path, "r", encoding="utf-8") as f:
                _LEXICON_CACHE["data"] = json.load(f)
            _LEXICON_CACHE["mtime"] = st.st_mtime
    except Exception:
        pass
    return _LEXICON_CACHE["data"]


def _expand_vi_room_code(match) -> str:
    bldg = match.group(1).upper()
    bldg_num = match.group(2) or ""
    room = match.group(3)
    bldg_spoken = bldg + (" " + _VI_DIGIT_WORDS.get(bldg_num, bldg_num) if bldg_num else "")
    room_spoken = " ".join(_VI_DIGIT_WORDS.get(ch, ch) for ch in room)
    return f"phòng {bldg_spoken} {room_spoken}"


def _expand_vi_time_range(match) -> str:
    h1, m1, h2, m2 = match.group(1), match.group(2), match.group(3), match.group(4)
    p1 = f"{int(h1)} giờ" + (f" {int(m1)} phút" if int(m1) > 0 else "")
    p2 = f"{int(h2)} giờ" + (f" {int(m2)} phút" if int(m2) > 0 else "")
    return f"từ {p1} đến {p2}"


def _expand_vi_metric_distance(match) -> str:
    whole = match.group(1)
    frac = match.group(2)
    if frac:
        return f"{whole} phẩy {frac} mét"
    return f"{whole} mét"


def _expand_vi_decimal_unit(match) -> str:
    return f"{match.group(1)} phẩy {match.group(2)} {match.group(3)}"


_PRIMARY_KEEP_PHRASES = {
    "robot lumi",
    "lumi robot",
    "gazebo fortress",
    "foxglove studio",
    "smart explore",
    "guided tour",
    "concierge greet",
    "obstacle shield",
    "security patrol",
    "eco standby",
    "showcase demo",
    "follow person",
}


def normalize_for_speech(text: str, lang: str = "vi", max_sentences: int = 0) -> str:
    """Chuyển display_text sang spoken_text tự nhiên: bỏ Markdown/URL, mở rộng viết tắt HPC."""
    if not text:
        return ""
    lang = (lang or "vi").strip().lower()[:2]
    s = str(text)

    # 1. Replace raw URLs and local file paths with natural reference (#31)
    url_repl = {
        "vi": "chi tiết hiển thị trên màn hình",
        "en": "see details on screen",
        "zh": "详情请看屏幕显示",
        "ko": "자세한 내용은 화면을 확인해 주세요",
        "ja": "詳細は画面をご覧ください",
    }.get(lang, "see details on screen")
    s = re.sub(r"https?://\S+", url_repl, s)
    path_repl = "đường dẫn tệp" if lang == "vi" else "file path"
    s = re.sub(r"\b[A-Za-z]:\\(?:[^\s\\\"<>|]+\\)*[^\s\\\"<>|]+", path_repl, s)
    s = re.sub(r"(?<!\w)/(?:usr|var|etc|home|opt|tmp|mnt|Users)/(?:[^\s\"<>|]+)", path_repl, s)

    # 2. Strip Markdown formatting, code ticks, table pipes, emojis & decorative glyphs
    s = re.sub(r"```[\s\S]*?```", " ", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    # Bảo toàn phép tính toán học tiếng Việt trước khi gỡ dấu '*' Markdown (vd: 15 * 24 -> 15 nhân 24, 2 ^ 10 -> 2 mũ 10)
    if lang == "vi":
        s = re.sub(r"(?<=[\d\)])\s*[\*×]\s*(?=[\d\(])", " nhân ", s)
        s = re.sub(r"(?<=[\d\)])\s*\^\s*(?=[\d\(])", " mũ ", s)
        s = re.sub(r"(?<=[\d\)])\s*÷\s*(?=[\d\(])", " chia ", s)
        s = re.sub(r"\bngày\s+(\d{1,2})/(\d{1,2})/(\d{4})\b", r"ngày \1 tháng \2 năm \3", s, flags=re.I)
    s = re.sub(r"[`*_#~|]", " ", s)
    s = re.sub(r"^\s*[-+•]\s+", "", s, flags=re.M)
    s = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF]", "", s)

    # 2b. Remove raw socket port numbers and coordinate tuples so TTS never reads technical noise
    s = re.sub(r"\s*\(\s*:\d{2,5}\s*\)", "", s)
    s = re.sub(r"(?<!\d):\d{4,5}\b", "", s)
    s = re.sub(r"\(\s*0\s*,\s*0\s*\)", "", s)

    # 3. Expand Vietnamese room codes (A2-102, C2-302), time ranges (07:30 - 17:00), distances, currency & math (#32)
    if lang == "vi":
        s = re.sub(r"\b(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})\b", _expand_vi_time_range, s)
        s = re.sub(r"(?:phòng\s+)?\b([A-D])(\d)?-(\d{3})\b", _expand_vi_room_code, s, flags=re.I)
        s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*k\b(?![A-Za-z/])", r"\1 nghìn", s, flags=re.I)
        s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*km/h\b", r"\1 ki lô mét trên giờ", s, flags=re.I)
        s = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*m/s\b", r"\1 mét trên giây", s, flags=re.I)
        s = re.sub(r"\bkcal/ngày\b", "ki lô ca lo mỗi ngày", s, flags=re.I)
        s = re.sub(r"\b0x([0-9A-Fa-f]+)\b", r"hệ mười sáu \1", s)
        s = re.sub(r"\b(\d+)(?:\.(\d+))?\s*m\b(?![A-Za-z/])", _expand_vi_metric_distance, s)
        s = re.sub(r"\b(\d+)\.(\d+)\s*(mét|giây|độ|phần trăm)\b", _expand_vi_decimal_unit, s, flags=re.I)
        s = re.sub(r"(\d+(?:[.,]\d+)?)\s*°\s*C\b", r"\1 độ C", s)
        s = re.sub(r"(\d+(?:[.,]\d+)?)\s*°\s*F\b", r"\1 độ F", s)
        s = re.sub(r"(\d+)\s*°", r"\1 độ", s)
        s = s.replace("±", " cộng trừ ").replace("≤", " nhỏ hơn hoặc bằng ").replace("≥", " lớn hơn hoặc bằng ")
        s = s.replace("≠", " khác ").replace("√", " căn bậc hai ").replace("π", " pi ")
        s = s.replace("Ω", " ôm ").replace("Δ", " đenta ").replace("½", " một phần hai ")
        s = s.replace("x₁", "x 1").replace("x₂", "x 2")
        s = re.sub(r"([A-Za-z0-9\)]+)\s*²", r"\1 bình phương", s)
        s = re.sub(r"([A-Za-z0-9\)]+)\s*³", r"\1 lập phương", s)
        s = re.sub(r"\s*[—–]\s*", ", ", s)

    # Collapse excessive repeated punctuation noise (!!!, ???, ---, ===) (#40)
    s = re.sub(r"([!?])\1{2,}", r"\1", s)
    s = re.sub(r"[-_=]{3,}", " ", s)

    # 4. Expand lexicon acronyms for target language
    lexicon = load_tts_lexicon().get(lang, {})
    for abbr in sorted(lexicon.keys(), key=len, reverse=True):
        spoken = lexicon[abbr]
        if re.match(r"^[A-Za-z0-9\.\-\s/]+$", abbr):
            s = re.sub(r"(?<!\w)" + re.escape(abbr) + r"(?!\w)", spoken, s)
        else:
            s = s.replace(abbr, spoken)

    # 5. Collapse whitespace cleanly
    s = re.sub(r"\s+", " ", s).strip()

    if max_sentences and max_sentences > 0:
        sents = split_sentences_for_streaming(s)
        if len(sents) > max_sentences:
            s = " ".join(sents[:max_sentences])
    return s


def _detect_segment_lang(snippet: str, default_lang: str = "vi") -> str:
    txt = (snippet or "").strip()
    if not txt:
        return default_lang
    # Japanese Hiragana/Katakana
    if re.search(r"[\u3040-\u30FF]", txt):
        return "ja"
    # Korean Hangul
    if re.search(r"[\uAC00-\uD7AF\u1100-\u11FF]", txt):
        return "ko"
    # Chinese CJK Ideographs
    if re.search(r"[\u4E00-\u9FFF]", txt):
        return "zh"
    # Vietnamese diacritics
    if re.search(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", txt, re.I):
        return "vi"
    # English multi-word ASCII heuristic (expanded so quoted English phrases always speak in native EN voice)
    ascii_words = re.findall(r"[A-Za-z']+", txt)
    if len(ascii_words) >= 2:
        en_markers = {
            "the", "is", "are", "am", "was", "were", "where", "what", "how", "when", "why", "who",
            "office", "library", "please", "hello", "hi", "welcome", "student", "campus", "school",
            "yesterday", "today", "tomorrow", "went", "good", "morning", "evening", "night", "thank",
            "thanks", "you", "your", "can", "could", "would", "help", "me", "my", "to", "for", "with",
            "nice", "meet", "have", "great", "day", "doing", "going", "very", "much", "excuse",
            "sorry", "see", "soon", "let", "practice", "keep", "up", "work", "awesome", "wonderful",
            "this", "that", "it", "a", "an", "of", "in", "on", "at", "and", "or", "but", "not",
        }
        lower_w = {w.lower() for w in ascii_words}
        if lower_w & en_markers or default_lang != "vi":
            return "en"
    return default_lang


def segment_multilingual_speech(text: str, primary_lang: str = "vi", dual_voice_enabled: bool = True) -> list:
    """
    Dual-Voice Code-Switching Multi-Voice Segmenter (5 ngôn ngữ độc lập VI/EN/ZH/KO/JA):
    Tách câu trộn lẫn ngôn ngữ (vd: giải thích tiếng Việt chứa cụm tiếng Hàn/Nhật/Trung/Anh,
    hoặc giải thích tiếng Hàn chứa câu tiếng Việt) thành các phân đoạn thuần ngôn ngữ kèm pause_ms = 140ms
    để mỗi cụm ngoại ngữ được đọc bằng giọng bản xứ tương ứng.
    """
    cleaned = normalize_for_speech(text, lang=primary_lang)
    if not cleaned:
        return []
    primary = (primary_lang or "vi").strip().lower()[:2]
    if not dual_voice_enabled:
        return [{"text": cleaned, "lang": primary, "pause_after_ms": 0}]

    # Soften parenthetical hyphenated romanization immediately following native Hangul/Kana/Hanzi (#06)
    # e.g. '안녕하세요 (An-nyeong-ha-se-yo)' -> '안녕하세요' when dual-voice already speaks native Hangul cleanly!
    cleaned = re.sub(
        r"([\uAC00-\uD7AF\u3040-\u30FF\u4E00-\u9FFF][\"'”’」』]?)\s*\(\s*(?:đọc\s+gần\s+đúng:\s*|pronounced:\s*|phát\s+âm:\s*)?[A-Za-z][A-Za-z\s'\-]{3,80}\)",
        r"\1",
        cleaned,
    )

    # Split on:
    # 1. Quoted phrases across straight/curly/CJK quotes ('...', "...", “...”, ‘...’, 「...」, 『...』, 《...》)
    # 2. Full contiguous Korean Hangul sentences/phrases (including internal spaces/commas/!/?)
    # 3. Full contiguous Japanese Kana+Kanji or Chinese Hanzi phrases
    # 4. Multi-word Title-Case English phrases inside non-English text
    token_re = re.compile(
        r"("
        r"'[^']{2,160}'|"
        r"\"[^\"]{2,160}\"|"
        r"“[^”]{2,160}”|"
        r"‘[^’]{2,160}’|"
        r"「[^」]{2,160}」|"
        r"『[^』]{2,160}』|"
        r"《[^》]{2,160}》|"
        r"[\uAC00-\uD7AF](?:[\uAC00-\uD7AF\s,!?~·]*[\uAC00-\uD7AF])?|"
        r"[\u3040-\u30FF\u4E00-\u9FFF](?:[\u3040-\u30FF\u4E00-\u9FFF\s、。！？ー〜]*[\u3040-\u30FF\u4E00-\u9FFF])?|"
        r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})+\b"
        r")"
    )
    raw_parts = token_re.split(cleaned)
    segments = []
    for part in raw_parts:
        chunk = part.strip(" '\"“”‘’「」『』《》")
        if not chunk or not re.search(r"[\w\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]", chunk):
            continue
        if chunk.lower() in _PRIMARY_KEEP_PHRASES:
            seg_lang = primary
        else:
            seg_lang = _detect_segment_lang(chunk, default_lang=primary)
            if seg_lang == primary and primary != "en" and re.fullmatch(r"[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})+", chunk):
                seg_lang = "en"
        if segments and segments[-1]["lang"] == seg_lang:
            segments[-1]["text"] = f"{segments[-1]['text']} {chunk}".strip()
        else:
            segments.append({"text": chunk, "lang": seg_lang, "pause_after_ms": 140})
    if segments:
        segments[-1]["pause_after_ms"] = 0
    return segments


def split_sentences_for_streaming(text: str, min_first_chars: int = 25) -> list:
    """
    Tách văn bản theo câu hoàn chỉnh để phát cuốn chiếu câu đầu (First-Sentence Pipelining),
    tránh cắt nhầm số thập phân (3.5) hay viết tắt (P.QLĐT, Mr., Dr.).
    """
    s = re.sub(r"\s+", " ", (text or "").strip())
    if not s:
        return []
    # Split on sentence-ending punctuation followed by space or CJK punctuation
    raw = re.split(r"(?<=[.!?。！？])\s+|(?<=[。！？])", s)
    merged = []
    buf = ""
    for piece in raw:
        piece = piece.strip()
        if not piece:
            continue
        if buf:
            buf = f"{buf} {piece}"
        else:
            buf = piece
        # Avoid flushing tiny fragments or abbreviations on first sentence
        if len(buf) >= min_first_chars and not re.search(r"\b(?:Mr|Mrs|Ms|Dr|Prof|ThS|TS|P)\.$", buf):
            merged.append(buf)
            buf = ""
    if buf:
        if merged and len(buf) < 12:
            merged[-1] = f"{merged[-1]} {buf}"
        else:
            merged.append(buf)
    return merged


def get_voice_style_preset(mode: str = "qa") -> dict:
    key = (mode or "qa").strip().lower()
    return dict(STYLE_PRESETS.get(key, STYLE_PRESETS["qa"]))


def normalize_pcm16_wav_bytes(wav_bytes: bytes, target_lufs: float = -16.0, fade_in_ms: int = 15, fade_out_ms: int = 25) -> bytes:
    """Chuẩn hóa âm lượng WAV PCM16 về -16.0 LUFS + Anti-Pop fade-in/out."""
    import io
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
        if sw != 2 or not frames:
            return wav_bytes
        count = len(frames) // 2
        ints = struct.unpack(f"<{count}h", frames)
        floats = [v / 32768.0 for v in ints]
        rms = math.sqrt(sum(x * x for x in floats) / len(floats)) or 1e-9
        peak = max(abs(x) for x in floats) or 1e-9
        gain = (10.0 ** (target_lufs / 20.0)) / rms
        max_peak = 10.0 ** (-1.5 / 20.0)
        if peak * gain > max_peak:
            gain = max_peak / peak
        out = [x * gain for x in floats]

        fi = min(len(out), int(sr * ch * fade_in_ms / 1000.0))
        fo = min(len(out), int(sr * ch * fade_out_ms / 1000.0))
        for i in range(fi):
            out[i] *= (i / float(fi))
        for i in range(fo):
            out[len(out) - 1 - i] *= (i / float(fo))

        packed = struct.pack(f"<{len(out)}h", *[max(-32768, min(32767, int(round(x * 32767.0)))) for x in out])
        buf = io.BytesIO()
        with wave.open(buf, "wb") as owf:
            owf.setnchannels(ch)
            owf.setsampwidth(sw)
            owf.setframerate(sr)
            owf.writeframes(packed)
        return buf.getvalue()
    except Exception:
        return wav_bytes
