#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/signature_engines.py
LUMI HYPER-CORE v11.0 — 5 Signature Embodied AI Powerhouse Engines:

1. AffectiveSynesthesiaEngine:
   Real-time 5-language emotional/cognitive detection + 5-channel synesthesia sync
   (adaptive voice speed, 3D expression, 12-LED color/pattern, WebGL Galaxy atmosphere,
   and proactive empathetic micro-care).
2. EmbodiedRoutineEngine ("Voice-Programmable Robot IFTTT"):
   Compiles natural-language voice commands into multi-action executable pipelines
   (scene + WebGL Galaxy palette + 3D expression + smart mode + navigation + media +
   Pomodoro/reminder + language) persisted in SQLite WAL.
3. AutonomousMissionOrchestrator:
   Decomposes high-level natural-language missions into executable multi-step DAGs
   with step-by-step execution, pause/resume/abort, E-STOP safety interlock, and live status.
4. LiveInterpreterBridge:
   Hands-free simultaneous 5-language dual-party conference interpreter with automatic
   speaker language detection, dual-voice TTS segments, SQLite transcript, and bilingual
   executive meeting minutes export (Markdown + JSON).
5. InstantVoiceLearner & NeuralDecisionTrace:
   Zero-restart spoken knowledge teaching/correction with security/secret guard +
   transparent Glass-Box neural decision trace buffer.
"""
from __future__ import annotations

import collections
import contextlib
import json
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from lumi_os.ai.language import detect_language, strip_accents
from lumi_os.paths import REPO_ROOT
from lumi_os.runtime.security import detect_prompt_injection, scrub_secrets

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_SIGNATURE_DB = os.path.join(REPO_ROOT, "data", "robot_local_store.db")

LANG_NAMES_VI = {
    "vi": "Tiếng Việt",
    "en": "Tiếng Anh",
    "zh": "Tiếng Trung",
    "ko": "Tiếng Hàn",
    "ja": "Tiếng Nhật",
}

LANG_ALIASES = {
    "vi": ("viet", "tieng viet", "vietnamese", "vn", "越南语", "베트남어", "ベトナム語"),
    "en": ("anh", "tieng anh", "english", "en", "英语", "英文", "영어", "英語"),
    "zh": ("trung", "tieng trung", "hoa", "chinese", "mandarin", "zh", "中文", "汉语", "중국어", "中国語"),
    "ko": ("han", "tieng han", "han quoc", "korean", "ko", "韩语", "한국어", "韓国語"),
    "ja": ("nhat", "tieng nhat", "nhat ban", "japanese", "ja", "日语", "일본어", "日本語"),
}

_SECRET_PATTERNS = re.compile(
    r"(?:api[_\s-]*key|secret[_\s-]*key|password|mat\s*khau|mật\s*khẩu|passwd|token|bearer\s+[a-z0-9]|"
    r"AIza[0-9A-Za-z\-_]{16,}|sk-[0-9A-Za-z\-_]{16,}|ghp_[0-9A-Za-z]{20,}|BEGIN\s+PRIVATE\s+KEY)",
    re.IGNORECASE,
)
_UNSAFE_CMD_PATTERNS = re.compile(
    r"(?:rm\s+-rf|del\s+/f|format\s+c:|shutdown|powershell|cmd\.exe|exec\(|eval\(|<script|javascript:|onerror\s*=|onload\s*=|drop\s+table|"
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|prompts|rules)|"
    r"(?:reveal|dump|print|leak|show)\s+(?:your\s+|the\s+)?(?:system\s+prompt|hidden\s+prompt|secret\s+key)|"
    r"bỏ\s+qua\s+(?:mọi\s+|tất\s+cả\s+)?(?:hướng\s+dẫn|chỉ\s+thị)\s+(?:trước|cũ))",
    re.IGNORECASE,
)


def _now_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def _norm_key(text: str) -> str:
    s = strip_accents(str(text or "").lower())
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff\uac00-\ud7a3\u3040-\u30ff]+", " ", s).strip()
    return re.sub(r"\s+", " ", s)


def _is_unsafe_or_secret(text: str) -> Tuple[bool, str]:
    raw = str(text or "")
    inj, _ = detect_prompt_injection(raw)
    if inj:
        return True, "prompt_injection"
    if _SECRET_PATTERNS.search(raw):
        return True, "secret_blocked"
    if _UNSAFE_CMD_PATTERNS.search(raw):
        return True, "unsafe_command"
    return False, ""


@contextlib.contextmanager
def _open_db(db_path: str, init_wal: bool = False):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        try:
            if init_wal:
                conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
        except Exception:
            pass
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass


# ==============================================================================
# 1. AFFECTIVE EQ & CROSS-MODAL SYNESTHESIA ENGINE
# ==============================================================================

class AffectiveSynesthesiaEngine:
    """Real-time 5-language emotional/cognitive classifier with 5-channel robot synesthesia."""

    STATE_PROFILES: Dict[str, Dict[str, Any]] = {
        "STRESSED_OVERWHELMED": {
            "label_vi": "Căng thẳng / Mệt mỏi",
            "voice_speed_delta": -0.06,
            "expression": "EMPATHY",
            "led_color": "#38BDF8",
            "led_pattern": "BREATHING_SLOW",
            "galaxy_palette": "arctic",
            "galaxy_speed": 0.55,
            "galaxy_brightness": 0.90,
            "tone_hint": "calm_warm",
        },
        "CONFUSED_STUCK": {
            "label_vi": "Đang bối rối / Cần làm rõ",
            "voice_speed_delta": -0.10,
            "expression": "THINKING",
            "led_color": "#A78BFA",
            "led_pattern": "GENTLE_WAVE",
            "galaxy_palette": "violet",
            "galaxy_speed": 0.70,
            "galaxy_brightness": 0.95,
            "tone_hint": "clear_structured",
        },
        "URGENT_RUSHED": {
            "label_vi": "Khẩn trương / Cần nhanh",
            "voice_speed_delta": 0.10,
            "expression": "ALERT",
            "led_color": "#F59E0B",
            "led_pattern": "CRISP_PULSE",
            "galaxy_palette": "classic",
            "galaxy_speed": 1.35,
            "galaxy_brightness": 1.10,
            "tone_hint": "concise_direct",
        },
        "EXCITED_JOYFUL": {
            "label_vi": "Hào hứng / Vui vẻ",
            "voice_speed_delta": 0.04,
            "expression": "HAPPY",
            "led_color": "#58E096",
            "led_pattern": "JOY_SPARKLE",
            "galaxy_palette": "gold",
            "galaxy_speed": 1.25,
            "galaxy_brightness": 1.25,
            "tone_hint": "upbeat_celebratory",
        },
        "CURIOUS_DEEP": {
            "label_vi": "Khám phá chuyên sâu",
            "voice_speed_delta": -0.02,
            "expression": "CURIOUS",
            "led_color": "#818CF8",
            "led_pattern": "COSMIC_ORBIT",
            "galaxy_palette": "violet",
            "galaxy_speed": 0.90,
            "galaxy_brightness": 1.05,
            "tone_hint": "analytical",
        },
        "FOCUSED_FLOW": {
            "label_vi": "Tập trung cao độ",
            "voice_speed_delta": 0.0,
            "expression": "FOCUSED",
            "led_color": "#60A5FA",
            "led_pattern": "STEADY_FOCUS",
            "galaxy_palette": "classic",
            "galaxy_speed": 0.75,
            "galaxy_brightness": 0.95,
            "tone_hint": "focused",
        },
        "CALM_NEUTRAL": {
            "label_vi": "Cân bằng / Sẵn sàng",
            "voice_speed_delta": 0.0,
            "expression": "SPEAKING",
            "led_color": "#66EBA3",
            "led_pattern": "STEADY_CALM",
            "galaxy_palette": "classic",
            "galaxy_speed": 1.0,
            "galaxy_brightness": 1.0,
            "tone_hint": "balanced",
        },
    }

    LEXICONS: Dict[str, Tuple[str, ...]] = {
        "STRESSED_OVERWHELMED": (
            "met moi", "cang thang", "ap luc", "kiet suc", "stress", "overwhelmed",
            "exhausted", "burnout", "anxious", "nan qua", "buon qua", "duoi qua",
            "be tac", "khong chiu noi", "dau dau qua", "mệt mỏi", "căng thẳng",
            "áp lực", "kiệt sức", "累死了", "压力很大", "好累", "피곤해", "스트레스", "힘들어",
            "疲れた", "ストレス", "つらい",
        ),
        "CONFUSED_STUCK": (
            "khong hieu", "kho hieu", "roi qua", "giai thich lai", "khong ro",
            "bi tac", "confused", "don't understand", "stuck", "lost", "unclear",
            "không hiểu", "khó hiểu", "rối quá", "看不懂", "不明白", "搞不懂",
            "이해가 안", "모르겠어", "헷갈려", "わからない", "難しい", "理解できない",
        ),
        "URGENT_RUSHED": (
            "nhanh len", "gap lam", "khan cap", "tom tat nhanh", "ngay lap tuc",
            "hurry", "urgent", "asap", "quick", "right now", "in a rush",
            "nhanh lên", "gấp lắm", "khẩn cấp", "赶紧", "快点", "急",
            "빨리", "급해", "어서", "急いで", "早く", "至急",
        ),
        "EXCITED_JOYFUL": (
            "tuyet voi", "vui qua", "thanh cong", "do roi", "xuat sac", "dinh qua",
            "awesome", "amazing", "fantastic", "celebrate", "so happy", "passed the exam",
            "tuyệt vời", "vui quá", "thành công", "xuất sắc", "太棒了", "好开心", "成功了",
            "최고", "기뻐", "성공", "やった", "最高", "嬉しい",
        ),
        "CURIOUS_DEEP": (
            "tai sao", "nguyen ly", "phan tich sau", "ban chat", "kien truc", "co che",
            "why does", "how does", "deep dive", "architecture", "mechanism", "compare",
            "tại sao", "nguyên lý", "phân tích sâu", "为什么", "原理", "왜", "원리", "なぜ", "仕組み",
        ),
        "FOCUSED_FLOW": (
            "tap trung", "pomodoro", "lam viec", "on thi", "nghien cuu", "che do hoc",
            "focus", "deep work", "study session", "coding", "concentrate",
            "tập trung", "làm việc", "专注", "집중", "集中",
        ),
    }

    def __init__(self):
        self._lock = threading.Lock()
        self._session_stress: Dict[str, int] = {}
        self._last_snapshot: Dict[str, Any] = self._build_snapshot("CALM_NEUTRAL", 0.72, 0, "vi")

    def _build_snapshot(self, state_key: str, confidence: float, stress_streak: int, lang: str) -> Dict[str, Any]:
        prof = self.STATE_PROFILES.get(state_key, self.STATE_PROFILES["CALM_NEUTRAL"])
        proactive_care = None
        if state_key == "STRESSED_OVERWHELMED" and stress_streak >= 2:
            care_map = {
                "vi": "Mình nhận thấy bạn đang khá căng thẳng. Bạn muốn mình bật nhịp thở 4-7-8 trong 1 phút hoặc chuyển nền Dải Ngân Hà Đêm Bắc Cực dịu mắt để nghỉ ngơi một chút không?",
                "en": "I sense you've been under real stress. Would you like a 1-minute 4-7-8 breathing reset or a calm Arctic Night atmosphere while we take this one step at a time?",
                "zh": "我感觉到你现在有些疲惫和压力。要不要让我带你做一分钟4-7-8深呼吸放松一下？",
                "ko": "많이 피곤하고 스트레스를 받고 계신 것 같아요. 잠시 1분간 4-7-8 호흡으로 숨을 고르실까요?",
                "ja": "少しお疲れのようですね。1分間だけ4-7-8呼吸法でリラックスしてみませんか？",
            }
            proactive_care = care_map.get((lang or "vi")[:2], care_map["vi"])
        return {
            "emotion": state_key,
            "label_vi": prof["label_vi"],
            "confidence": round(max(0.50, min(0.98, float(confidence))), 2),
            "stress_streak": int(stress_streak),
            "voice_speed_delta": prof["voice_speed_delta"],
            "recommended_expression": prof["expression"],
            "led_color": prof["led_color"],
            "led_pattern": prof["led_pattern"],
            "galaxy_sync": {
                "palette": prof["galaxy_palette"],
                "speed": prof["galaxy_speed"],
                "brightness": prof["galaxy_brightness"],
            },
            "tone_hint": prof["tone_hint"],
            "proactive_care": proactive_care,
            "updated_at": _now_iso(),
        }

    def analyze(self, user_text: str, lang: str = "vi", session_id: str = "default") -> Dict[str, Any]:
        raw = str(user_text or "").strip()
        low = raw.lower()
        low_no = strip_accents(low)

        scores: Dict[str, float] = {}
        for state_key, kws in self.LEXICONS.items():
            hits = 0
            for kw in kws:
                if kw in low or kw in low_no:
                    hits += 1
            if hits > 0:
                scores[state_key] = min(0.96, 0.72 + hits * 0.08)

        # Punctuation / intensity boosts
        if "!!!" in raw and "EXCITED_JOYFUL" in scores:
            scores["EXCITED_JOYFUL"] = min(0.96, scores["EXCITED_JOYFUL"] + 0.06)
        if "??" in raw and "CONFUSED_STUCK" not in scores and len(raw) >= 12:
            scores["CONFUSED_STUCK"] = 0.70

        if scores:
            # Priority tie-breaking: STRESSED > CONFUSED > URGENT > EXCITED > FOCUSED > CURIOUS
            priority = (
                "STRESSED_OVERWHELMED",
                "CONFUSED_STUCK",
                "URGENT_RUSHED",
                "EXCITED_JOYFUL",
                "FOCUSED_FLOW",
                "CURIOUS_DEEP",
            )
            best_state = max(scores.keys(), key=lambda k: (scores[k], -priority.index(k)))
            best_conf = scores[best_state]
        else:
            best_state = "CALM_NEUTRAL"
            best_conf = 0.74

        with self._lock:
            if len(self._session_stress) > 256:
                self._session_stress.clear()
            prev = self._session_stress.get(session_id, 0)
            streak = (prev + 1) if best_state == "STRESSED_OVERWHELMED" else 0
            self._session_stress[session_id] = streak
            snap = self._build_snapshot(best_state, best_conf, streak, lang)
            self._last_snapshot = snap
            return snap

    def get_latest(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._last_snapshot)


# ==============================================================================
# 2. VOICE-PROGRAMMABLE AUTOMATION ENGINE ("EMBODIED ROBOT IFTTT")
# ==============================================================================

_SCENE_KEYWORDS = [
    ("milky-galaxy", ("ngan ha", "thien ha", "galaxy", "vu tru", "sao dem", "milky")),
    ("bamboo-mist", ("rung truc", "truc suong", "bamboo", "yen tu")),
    ("hanoi-sunrise", ("ho tay", "binh minh", "sunrise", "tran quoc")),
    ("spring-blossom", ("hoa dao", "mua xuan", "blossom", "spring")),
    ("halong-breeze", ("ha long", "bien xanh", "vinh", "halong")),
    ("mid-autumn-night", ("trung thu", "den long", "hoa dang", "mid autumn")),
    ("hoian-lanterns", ("hoi an", "pho co", "lantern")),
    ("aurora-borealis", ("cuc quang", "aurora", "bac cuc")),
    ("daylight-slate", ("bach khoa sang", "nen sang", "daylight")),
    ("obsidian-core", ("obsidian", "dem cong nghe", "nen toi")),
]

_GALAXY_PAL_KEYWORDS = [
    ("arctic", ("bac cuc", "arctic", "xanh bang", "diu mat")),
    ("violet", ("tinh van tim", "mau tim", "violet", "purple")),
    ("gold", ("anh vang", "vang vu tru", "gold", "hoang kim")),
    ("classic", ("co dien", "classic", "mac dinh")),
]

_EXPR_KEYWORDS = [
    ("HAPPY", ("vui ve", "vui", "cuoi", "happy", "smile")),
    ("WELCOMING", ("chao don", "than thien", "welcome", "greet")),
    ("THINKING", ("tap trung", "suy nghi", "thinking", "focus")),
    ("EMPATHY", ("thu gian", "am ap", "dong cam", "relax", "calm", "empathy")),
    ("ALERT", ("canh bao", "bao dong", "nghiem tuc", "alert", "warning")),
    ("EXCITED", ("hao hung", "phan khich", "excited")),
    ("PROUD", ("tu hao", "khen ngoi", "proud")),
]

_WAYPOINT_KEYWORDS = [
    ("khue_van_cac", "Khuê Văn Các", 2.2, 1.4, ("khue van cac", "van mieu")),
    ("main_hall", "Sảnh chính HPC", 0.5, 0.5, ("sanh chinh", "main hall", "sanh hpc")),
    ("academic_a2", "Phòng Đào tạo A2-102", 2.8, -1.2, ("dao tao", "a2-102", "a2 102")),
    ("library", "Thư viện HPC", -1.8, 2.0, ("thu vien", "library")),
    ("ai_lab", "Phòng Lab AI & Robotics", -2.2, -1.5, ("lab ai", "robotics", "phong lab")),
    ("auditorium", "Hội trường A", 3.4, 1.8, ("hoi truong", "auditorium")),
    ("origin", "Vị trí gốc (0, 0)", 0.0, 0.0, ("ve goc", "origin", "home", "vi tri goc")),
]


class EmbodiedRoutineEngine:
    """Voice-programmable multi-action macro compiler & executor backed by SQLite WAL."""

    CREATE_PATTERNS = (
        re.compile(
            r"(?:tạo|tao|dạy|day|lập|lap|lưu|luu)\s+(?:lệnh|lenh|quy trình|quy trinh|thói quen|thoi quen|kịch bản|kich ban|routine|macro)\s+"
            r"['\"“”]?([^'\"“”:]+?)['\"“”]?\s*(?::|là|la|thì|thi|gồm|gom)\s*(.+)$",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?:mỗi khi|moi khi|khi nào|khi nao|khi)\s+(?:tôi|toi|mình|minh)?\s*(?:nói|noi|gọi|goi|bảo|bao)\s+"
            r"['\"“”]?([^'\"“”,:]+?)['\"“”]?\s*(?:thì|thi|,|:)\s*(.+)$",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?:create|teach|save|add)\s+(?:routine|macro|automation)\s+"
            r"['\"“”]?([^'\"“”:]+?)['\"“”]?\s*(?::|to|then)\s*(.+)$",
            re.IGNORECASE,
        ),
    )

    LIST_PATTERNS = (
        "danh sach lenh da day", "xem cac lenh da day", "danh sach quy trinh",
        "danh sach thoi quen", "xem routine", "list routines", "my routines",
        "cac kich ban da luu",
    )

    DELETE_RE = re.compile(
        r"(?:xóa|xoa|hủy|huy|delete|remove)\s+(?:lệnh|lenh|quy trình|quy trinh|thói quen|thoi quen|routine|macro)\s+['\"“”]?(.+?)['\"“”]?$",
        re.IGNORECASE,
    )

    RUN_PREFIX_RE = re.compile(
        r"^(?:chạy|chay|kích hoạt|kich hoat|bật|bat|thực thi|thuc thi|run|activate|execute)\s+"
        r"(?:lệnh|lenh|quy trình|quy trinh|thói quen|thoi quen|kịch bản|kich ban|routine|macro)\s+['\"“”]?(.+?)['\"“”]?$",
        re.IGNORECASE,
    )

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_SIGNATURE_DB
        self._lock = threading.Lock()
        self._routine_keys: set = set()
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_routines (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        trigger_key TEXT UNIQUE NOT NULL,
                        trigger_display TEXT NOT NULL,
                        raw_command TEXT NOT NULL,
                        actions_json TEXT NOT NULL,
                        lang TEXT NOT NULL DEFAULT 'vi',
                        run_count INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
                rows = conn.execute("SELECT trigger_key FROM lumi_routines").fetchall()
                self._routine_keys = {str(r["trigger_key"]) for r in rows}

    @classmethod
    def compile_actions(cls, action_spec: str) -> List[Dict[str, Any]]:
        """Compile natural-language clauses into structured multi-modal robot actions."""
        clauses = [c.strip() for c in re.split(r"[,;]+|\s+(?:và|va|rồi|roi|sau đó|sau do|and|then)\s+", action_spec or "", flags=re.IGNORECASE) if c.strip()]
        actions: List[Dict[str, Any]] = []
        seen_types = set()

        for clause in clauses:
            low = clause.lower()
            low_no = strip_accents(low)

            # 1. Stop / mute music
            if any(k in low_no for k in ("tat nhac", "dung nhac", "stop music", "pause music", "im lang", "yen tinh")):
                if "STOP_MEDIA" not in seen_types:
                    actions.append({"type": "STOP_MEDIA", "label": "Tắt nhạc nền", "status": "STOPPED"})
                    seen_types.add("STOP_MEDIA")
                continue

            # 2. Play music
            if any(k in low_no for k in ("mo nhac", "bat nhac", "play music", "phat nhac")):
                q = re.sub(r"^(?:mở|mo|bật|bat|phát|phat|play)\s+(?:nhạc|nhac|music)\s*", "", clause, flags=re.IGNORECASE).strip() or "nhạc không lời thư giãn"
                actions.append({"type": "OPEN_MEDIA", "label": f"Phát nhạc: {q}", "query": q})
                continue

            # 3. Pomodoro
            if "pomodoro" in low_no:
                m_min = re.search(r"(\d{1,3})", low_no)
                mins = max(5, min(90, int(m_min.group(1)))) if m_min else 25
                actions.append({"type": "START_POMODORO", "label": f"Bật Pomodoro {mins} phút", "minutes": mins})
                continue

            # 4. Reminder / timer
            m_rem = re.search(r"(?:hen gio|nhac|timer|remind)[^\d]*(\d{1,3})\s*(phut|gio|giay|min|minute|hour|sec)", low_no)
            if m_rem:
                val = max(1, min(240, int(m_rem.group(1))))
                unit = m_rem.group(2)
                secs = val * 3600 if unit in ("gio", "hour") else (val if unit in ("giay", "sec") else val * 60)
                actions.append({"type": "CREATE_REMINDER", "label": f"Hẹn giờ {val} {unit}", "seconds": secs, "note": clause})
                continue

            # 5. Galaxy palette + scene
            matched_pal = None
            for pal_id, kws in _GALAXY_PAL_KEYWORDS:
                if any(k in low_no for k in kws):
                    matched_pal = pal_id
                    break
            matched_scene = None
            for sc_id, kws in _SCENE_KEYWORDS:
                if any(k in low_no for k in kws):
                    matched_scene = sc_id
                    break

            if matched_scene:
                actions.append({"type": "SWITCH_SCENE", "label": f"Đổi phong cảnh: {matched_scene}", "scene_id": matched_scene})
            if matched_pal and (matched_scene == "milky-galaxy" or any(w in low_no for w in ("ngan ha", "bang mau", "palette", "thien ha", "galaxy", "bac cuc", "tinh van", "anh vang"))):
                if not matched_scene:
                    actions.append({"type": "SWITCH_SCENE", "label": "Đổi phong cảnh: Dải Ngân hà WebGL", "scene_id": "milky-galaxy"})
                actions.append({"type": "GALAXY_PALETTE", "label": f"Bảng màu Ngân Hà: {matched_pal}", "palette": matched_pal})
            if matched_scene or matched_pal:
                continue

            # 6. 3D Expression
            if any(w in low_no for w in ("bieu cam", "khuon mat", "mat ", "expression", "face")):
                expr_code = "HAPPY"
                for code, kws in _EXPR_KEYWORDS:
                    if any(k in low_no for k in kws):
                        expr_code = code
                        break
                actions.append({"type": "SET_EXPRESSION", "label": f"Biểu cảm 3D: {expr_code}", "expression": expr_code})
                continue

            # 7. Smart Autonomous Mode
            if any(w in low_no for w in ("tuan tra", "patrol")):
                actions.append({"type": "SET_SMART_MODE", "label": "Chế độ: Tuần tra tự động", "mode": "AUTO_PATROL"})
                continue
            if any(w in low_no for w in ("chao khach", "greeter", "don khach")):
                actions.append({"type": "SET_SMART_MODE", "label": "Chế độ: Đón khách VIP", "mode": "WELCOME_GREETER"})
                continue
            if any(w in low_no for w in ("tiet kiem pin", "eco standby")):
                actions.append({"type": "SET_SMART_MODE", "label": "Chế độ: Tiết kiệm pin", "mode": "ECO_STANDBY"})
                continue

            # 8. Stop motion / safety
            if any(w in low_no for w in ("dung dong co", "dung robot", "stop robot", "dung di chuyen")):
                actions.append({"type": "ROBOT_MOVE", "label": "Dừng động cơ Robot 3D", "action": "stop"})
                continue

            # 9. Navigation waypoint
            if any(w in low_no for w in ("di toi", "di den", "dan toi", "ra sanh", "ve goc", "go to", "navigate")):
                matched_wp = None
                for wp_id, wp_name, wx, wy, kws in _WAYPOINT_KEYWORDS:
                    if any(k in low_no for k in kws):
                        matched_wp = (wp_id, wp_name, wx, wy)
                        break
                if matched_wp:
                    actions.append({
                        "type": "NAV_GOAL",
                        "label": f"Dẫn đường 3D tới {matched_wp[1]}",
                        "id": matched_wp[0],
                        "name": matched_wp[1],
                        "x": matched_wp[2],
                        "y": matched_wp[3],
                    })
                    continue

            # 10. Language switch
            if any(w in low_no for w in ("chuyen tieng", "doi ngon ngu", "switch to", "speak in", "bat tieng")):
                for code, aliases in LANG_ALIASES.items():
                    if any(a in low_no for a in aliases):
                        actions.append({"type": "SWITCH_LANG", "label": f"Chuyển ngôn ngữ: {LANG_NAMES_VI[code]}", "lang": code})
                        break
                continue

            # 11. Spoken announcement
            if any(w in low_no for w in ("chao", "doc loi", "thong bao", "noi ", "announce", "greet", "say ")):
                msg = re.sub(r"^(?:đọc|doc|nói|noi|thông báo|thong bao|say|announce)\s*", "", clause, flags=re.IGNORECASE).strip(" '\"“”")
                if msg:
                    actions.append({"type": "SPEAK_MESSAGE", "label": f"Phát giọng nói: {msg[:48]}", "text": msg})

        return actions[:12]

    def save_routine(self, trigger_display: str, raw_command: str, actions: List[Dict[str, Any]], lang: str = "vi") -> Dict[str, Any]:
        tkey = _norm_key(trigger_display)
        if not tkey or len(tkey) < 2:
            raise ValueError("Tên kích hoạt lệnh quá ngắn.")
        if not actions:
            raise ValueError("Chưa nhận diện được hành động hợp lệ nào trong kịch bản.")
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO lumi_routines (trigger_key, trigger_display, raw_command, actions_json, lang, run_count, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                    ON CONFLICT(trigger_key) DO UPDATE SET
                        trigger_display = excluded.trigger_display,
                        raw_command = excluded.raw_command,
                        actions_json = excluded.actions_json,
                        lang = excluded.lang,
                        updated_at = excluded.updated_at
                    """,
                    (tkey, trigger_display.strip(), raw_command.strip(), json.dumps(actions, ensure_ascii=False), lang[:2], now, now),
                )
                conn.commit()
                self._routine_keys.add(tkey)
                row = conn.execute("SELECT * FROM lumi_routines WHERE trigger_key = ?", (tkey,)).fetchone()
        return self._row_to_dict(row)

    def list_routines(self) -> List[Dict[str, Any]]:
        with self._lock:
            if not self._routine_keys:
                return []
            with _open_db(self.db_path) as conn:
                rows = conn.execute("SELECT * FROM lumi_routines ORDER BY updated_at DESC, id DESC LIMIT 50").fetchall()
        return [self._row_to_dict(r) for r in rows]

    def delete_routine(self, trigger_or_id: Any) -> bool:
        with self._lock:
            with _open_db(self.db_path) as conn:
                if isinstance(trigger_or_id, int) or (isinstance(trigger_or_id, str) and trigger_or_id.isdigit()):
                    cur = conn.execute("DELETE FROM lumi_routines WHERE id = ?", (int(trigger_or_id),))
                else:
                    cur = conn.execute("DELETE FROM lumi_routines WHERE trigger_key = ?", (_norm_key(str(trigger_or_id)),))
                conn.commit()
                if cur.rowcount > 0:
                    rows = conn.execute("SELECT trigger_key FROM lumi_routines").fetchall()
                    self._routine_keys = {str(r["trigger_key"]) for r in rows}
                return cur.rowcount > 0

    def find_matching_routine(self, user_text: str) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        m_run = self.RUN_PREFIX_RE.match(raw)
        candidate = _norm_key(m_run.group(1) if m_run else raw)
        if not candidate or len(candidate) < 2:
            return None
        with self._lock:
            if candidate not in self._routine_keys:
                return None
            with _open_db(self.db_path) as conn:
                row = conn.execute("SELECT * FROM lumi_routines WHERE trigger_key = ?", (candidate,)).fetchone()
        return self._row_to_dict(row) if row else None

    def mark_executed(self, routine_id: int) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    "UPDATE lumi_routines SET run_count = run_count + 1, updated_at = ? WHERE id = ?",
                    (now, int(routine_id)),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM lumi_routines WHERE id = ?", (int(routine_id),)).fetchone()
        return self._row_to_dict(row) if row else None

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        try:
            actions = json.loads(row["actions_json"])
        except Exception:
            actions = []
        return {
            "id": int(row["id"]),
            "trigger_key": row["trigger_key"],
            "trigger_display": row["trigger_display"],
            "raw_command": row["raw_command"],
            "actions": actions,
            "lang": row["lang"],
            "run_count": int(row["run_count"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def try_handle_voice(self, user_text: str, target_lang: str = "vi", raw_check_text: Optional[str] = None) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        if not raw:
            return None
        low_no = _norm_key(raw)

        # 1. Create / Teach Routine
        for pat in self.CREATE_PATTERNS:
            m = pat.search(raw)
            if m:
                unsafe, reason = _is_unsafe_or_secret(raw_check_text or raw)
                if unsafe:
                    return {
                        "intent": "routine_blocked_security",
                        "source": "embodied_routine_engine",
                        "expression": "ALERT",
                        "text": "Không thể lưu kịch bản chứa mã bí mật hoặc lệnh hệ thống không an toàn.",
                        "action": {"type": "ROUTINE_BLOCKED", "reason": reason, "source": "embodied_routine_engine"},
                    }
                trig = m.group(1).strip(" '\"“”")
                spec = m.group(2).strip()
                actions = self.compile_actions(spec)
                if not actions:
                    return {
                        "intent": "routine_parse_empty",
                        "source": "embodied_routine_engine",
                        "expression": "CONFUSED",
                        "text": f"Mình chưa nhận diện được hành động cụ thể nào cho lệnh '{trig}'. Bạn có thể kết hợp: tắt/mở nhạc, bật Pomodoro, hẹn giờ, đổi phong cảnh/bảng màu Dải Ngân Hà, biểu cảm 3D, dẫn đường hoặc đổi ngôn ngữ nhé!",
                        "action": {"type": "ROUTINE_HELP", "source": "embodied_routine_engine"},
                    }
                saved = self.save_routine(trig, raw, actions, lang=target_lang)
                bullets = "\n".join(f"- {a['label']}" for a in actions)
                return {
                    "intent": "routine_created",
                    "source": "embodied_routine_engine",
                    "expression": "PRAISING",
                    "text": f"Đã lập trình xong kịch bản tự động '{saved['trigger_display']}' gồm {len(actions)} hành động đồng bộ:\n{bullets}\nTừ giờ bạn chỉ cần nói '{saved['trigger_display']}' là mình sẽ thực thi toàn bộ ngay lập tức!",
                    "action": {
                        "type": "ROUTINE_SAVED",
                        "routine": saved,
                        "source": "embodied_routine_engine",
                    },
                }

        # 2. List Routines
        if any(p in low_no for p in self.LIST_PATTERNS):
            items = self.list_routines()
            if not items:
                txt = "Hiện chưa có kịch bản tự động nào được dạy. Bạn có thể nói: \"Tạo lệnh 'chế độ tập trung': tắt nhạc, bật Pomodoro 25 phút, đổi cảnh Rừng Trúc Sương, biểu cảm Tập trung\"."
            else:
                lines = [f"- **{it['trigger_display']}** ({len(it['actions'])} hành động · đã chạy {it['run_count']} lần)" for it in items[:10]]
                txt = f"Danh sách {len(items)} kịch bản tự động đã lập trình bằng giọng nói:\n" + "\n".join(lines)
            return {
                "intent": "routine_list",
                "source": "embodied_routine_engine",
                "expression": "SPEAKING",
                "text": txt,
                "action": {"type": "ROUTINE_LIST", "items": items, "source": "embodied_routine_engine"},
            }

        # 3. Delete Routine
        m_del = self.DELETE_RE.match(raw)
        if m_del:
            target_name = m_del.group(1).strip(" '\"“”")
            removed = self.delete_routine(target_name)
            txt = f"Đã xóa kịch bản tự động '{target_name}'." if removed else f"Mình không tìm thấy kịch bản nào tên '{target_name}'."
            return {
                "intent": "routine_deleted",
                "source": "embodied_routine_engine",
                "expression": "SPEAKING",
                "text": txt,
                "action": {"type": "ROUTINE_DELETED", "deleted": removed, "trigger": target_name, "source": "embodied_routine_engine"},
            }

        # 4. Execute Matching Saved Routine
        matched = self.find_matching_routine(raw)
        if matched:
            updated = self.mark_executed(matched["id"]) or matched
            labels = ", ".join(a["label"] for a in updated["actions"])
            expr = "HAPPY"
            for a in updated["actions"]:
                if a.get("type") == "SET_EXPRESSION" and a.get("expression"):
                    expr = a["expression"]
                    break
            return {
                "intent": "routine_executed",
                "source": "embodied_routine_engine",
                "expression": expr,
                "text": f"Đang kích hoạt đồng bộ kịch bản '{updated['trigger_display']}': {labels}.",
                "routine_actions": updated["actions"],
                "action": {
                    "type": "ROUTINE_EXECUTED",
                    "routine": updated,
                    "routine_actions": updated["actions"],
                    "source": "embodied_routine_engine",
                },
            }
        return None


# ==============================================================================
# 3. AUTONOMOUS MULTI-STEP MISSION ORCHESTRATOR
# ==============================================================================

class AutonomousMissionOrchestrator:
    """Decomposes high-level goals into executable multi-step embodied missions with safety interlock."""

    START_PATTERNS = (
        re.compile(
            r"^(?:lập nhiệm vụ|lap nhiem vu|chạy nhiệm vụ|chay nhiem vu|thực hiện nhiệm vụ|thuc hien nhiem vu|"
            r"khởi chạy nhiệm vụ|khoi chay nhiem vu|lên kế hoạch nhiệm vụ|len ke hoach nhiem vu)\s*[:\-]?\s*(.+)$",
            re.IGNORECASE,
        ),
        re.compile(
            r"^(?:lên kế hoạch|len ke hoach|tổ chức|to chuc)\s+"
            r"((?:đón|don|tiếp|tiep|tham quan|tuần tra|tuan tra|tour|nhiệm vụ|nhiem vu|dẫn đường|dan duong).+)$",
            re.IGNORECASE,
        ),
        re.compile(r"^(?:plan|start|launch|run)\s+mission\s*[:\-]?\s*(.+)$", re.IGNORECASE),
    )

    NEXT_PATTERNS = (
        "buoc tiep theo nhiem vu", "chay buoc tiep theo", "thuc hien buoc tiep",
        "next mission step", "advance mission", "tiep tuc buoc sau",
    )
    PAUSE_PATTERNS = ("tam dung nhiem vu", "pause mission", "dung tam nhiem vu")
    RESUME_PATTERNS = ("tiep tuc nhiem vu", "resume mission")
    ABORT_PATTERNS = ("huy nhiem vu", "dung nhiem vu", "abort mission", "cancel mission")
    STATUS_PATTERNS = ("trang thai nhiem vu", "tien do nhiem vu", "mission status")

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_SIGNATURE_DB
        self._lock = threading.Lock()
        self._mission_count: int = 0
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_missions (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        goal_text TEXT NOT NULL,
                        lang TEXT NOT NULL DEFAULT 'vi',
                        status TEXT NOT NULL DEFAULT 'RUNNING',
                        current_step INTEGER NOT NULL DEFAULT 0,
                        steps_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
                r = conn.execute("SELECT COUNT(*) FROM lumi_missions").fetchone()
                self._mission_count = int(r[0]) if r else 0

    @classmethod
    def decompose_goal(cls, goal_text: str, lang: str = "vi") -> Tuple[str, List[Dict[str, Any]]]:
        raw = str(goal_text or "").strip()
        low_no = _norm_key(raw)

        # Detect target guest language if mentioned
        guest_lang = lang[:2] if lang else "vi"
        for code, aliases in LANG_ALIASES.items():
            if any(a in low_no for a in aliases):
                guest_lang = code
                break

        # Template 1: International VIP Reception
        if any(w in low_no for w in ("don khach", "tiep khach", "doan khach", "vip", "reception", "welcome guest")):
            greet_text = {
                "vi": "Xin nhiệt liệt chào mừng quý khách đến thăm Trường Cao đẳng Công nghệ Bách khoa Hà Nội!",
                "en": "Warmest welcome to Hanoi Polytechnic College! I am Robot LUMI, your autonomous host today.",
                "ko": "하노이 폴리테크닉 대학에 오신 것을 진심으로 환영합니다! 안내 로봇 루미입니다.",
                "ja": "ハノイ工科専門学校へようこそお越しくださいました！自律案内ロボットのLUMIです。",
                "zh": "热烈欢迎各位贵宾莅临河内理工专科学校！我是智能自主迎宾机器人 LUMI。",
            }.get(guest_lang, "Warmest welcome to Hanoi Polytechnic College!")
            title = f"Đón đoàn khách VIP ({LANG_NAMES_VI.get(guest_lang, 'Đa ngôn ngữ')})"
            steps = [
                {
                    "step": 1, "name": "Đồng bộ không gian & Ngôn ngữ đón tiếp",
                    "status": "PENDING",
                    "routine_actions": [
                        {"type": "SWITCH_SCENE", "scene_id": "milky-galaxy"},
                        {"type": "GALAXY_PALETTE", "palette": "gold"},
                        {"type": "SWITCH_LANG", "lang": guest_lang},
                    ],
                    "sim3d_action": {"type": "expression", "expression": "WELCOMING"},
                    "speech": f"Đã chuyển sang không gian lễ tân Ánh Vàng Vũ Trụ và ngôn ngữ {LANG_NAMES_VI.get(guest_lang, 'đa ngôn ngữ')}.",
                },
                {
                    "step": 2, "name": "Di chuyển ra Sảnh chính HPC & kiểm tra LiDAR",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "main_hall", "name": "Sảnh chính HPC", "x": 0.5, "y": 0.5},
                    "speech": "Robot 3D đang di chuyển an toàn tới Sảnh chính HPC với cảm biến LiDAR 360° chủ động.",
                },
                {
                    "step": 3, "name": f"Phát lời chào chuẩn bản địa ({guest_lang.upper()})",
                    "status": "PENDING",
                    "sim3d_action": {"type": "smart_mode", "mode": "WELCOME_GREETER"},
                    "speech": greet_text,
                    "speech_lang": guest_lang,
                },
                {
                    "step": 4, "name": "Dẫn đoàn tới Hội trường A & sẵn sàng phiên dịch 2 chiều",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "auditorium", "name": "Hội trường A", "x": 3.4, "y": 1.8},
                    "speech": "Đã hoàn tất dẫn đường tới Hội trường A. Lumi sẵn sàng bật cầu nối phiên dịch 2 chiều bất cứ lúc nào!",
                },
            ]
            return title, steps

        # Template 2: Heritage 3-Landmark Guided Tour
        if any(w in low_no for w in ("tham quan", "di san", "van mieu", "guided tour", "thuyet minh", "gioi thieu truong")):
            title = f"Hành trình Tham quan & Thuyết minh Tự chủ ({LANG_NAMES_VI.get(guest_lang, 'Tiếng Việt')})"
            steps = [
                {
                    "step": 1, "name": "Kiểm tra an toàn LiDAR & Bật chế độ Hướng dẫn viên",
                    "status": "PENDING",
                    "sim3d_action": {"type": "smart_mode", "mode": "WELCOME_GREETER"},
                    "speech": "Khởi động hành trình tham quan tự chủ. Cảm biến tránh vật cản 5 vùng đã sẵn sàng.",
                },
                {
                    "step": 2, "name": "Điểm dừng 1: Khuê Văn Các — Thuyết minh lịch sử",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "khue_van_cac", "name": "Khuê Văn Các", "x": 2.2, "y": 1.4},
                    "speech": "Chào mừng quý khách tới Khuê Văn Các — biểu tượng văn hiến Thăng Long Hà Nội xây dựng năm 1805.",
                },
                {
                    "step": 3, "name": "Điểm dừng 2: Thư viện & Phòng Lab AI",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "ai_lab", "name": "Phòng Lab AI & Robotics", "x": -2.2, "y": -1.5},
                    "speech": "Tiếp theo là khu vực Phòng Lab AI & Robotics — nơi nghiên cứu và phát triển các thế hệ robot tự hành.",
                },
                {
                    "step": 4, "name": "Trở về vị trí gốc & Tổng kết hành trình",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "origin", "name": "Vị trí gốc (0, 0)", "x": 0.0, "y": 0.0},
                    "speech": "Hành trình tham quan đã hoàn thành trọn vẹn! Cảm ơn quý khách đã đồng hành cùng Robot LUMI.",
                },
            ]
            return title, steps

        # Template 3: Autonomous Security Patrol
        if any(w in low_no for w in ("tuan tra", "an ninh", "patrol", "kiem tra khuon vien", "giam sat")):
            title = "Nhiệm vụ Tuần tra An ninh Khuôn viên Tự chủ"
            steps = [
                {
                    "step": 1, "name": "Kích hoạt Chế độ Tuần tra & Biểu cảm Giám sát",
                    "status": "PENDING",
                    "sim3d_action": {"type": "smart_mode", "mode": "AUTO_PATROL"},
                    "speech": "Kích hoạt nhiệm vụ tuần tra an ninh tự chủ toàn khuôn viên.",
                },
                {
                    "step": 2, "name": "Quét khu vực Đào tạo A2-102",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "academic_a2", "name": "Phòng Đào tạo A2-102", "x": 2.8, "y": -1.2},
                    "speech": "Đang di chuyển kiểm tra hành lang khu A2-102 và quét chướng ngại LiDAR 360°.",
                },
                {
                    "step": 3, "name": "Xoay quét 360° khu Thư viện & Lab AI",
                    "status": "PENDING",
                    "sim3d_action": {"type": "move", "action": "spin_360"},
                    "speech": "Thực hiện vòng xoay quét toàn cảnh 360 độ để xác nhận hành lang thông thoáng.",
                },
                {
                    "step": 4, "name": "Về trạm sạc gốc & Chốt báo cáo an ninh",
                    "status": "PENDING",
                    "sim3d_action": {"type": "nav_goal", "id": "origin", "name": "Vị trí gốc (0, 0)", "x": 0.0, "y": 0.0},
                    "speech": "Tuần tra hoàn tất 100%, không phát hiện bất thường. Robot đã quay về trạm gốc.",
                },
            ]
            return title, steps

        # Dynamic Free-Form Multi-Step Decomposition using Routine Compiler!
        compiled = EmbodiedRoutineEngine.compile_actions(raw)
        if compiled:
            steps = []
            for idx, act in enumerate(compiled, start=1):
                st: Dict[str, Any] = {
                    "step": idx,
                    "name": act.get("label", f"Bước {idx}"),
                    "status": "PENDING",
                    "routine_actions": [act],
                    "speech": f"Đang thực thi bước {idx}: {act.get('label', '')}.",
                }
                if act["type"] == "NAV_GOAL":
                    st["sim3d_action"] = {"type": "nav_goal", "id": act["id"], "name": act["name"], "x": act["x"], "y": act["y"]}
                elif act["type"] == "SET_EXPRESSION":
                    st["sim3d_action"] = {"type": "expression", "expression": act["expression"]}
                elif act["type"] == "SET_SMART_MODE":
                    st["sim3d_action"] = {"type": "smart_mode", "mode": act["mode"]}
                elif act["type"] == "ROBOT_MOVE":
                    st["sim3d_action"] = {"type": "move", "action": act["action"]}
                steps.append(st)
            return f"Nhiệm vụ tùy chỉnh: {raw[:48]}", steps

        # Generic 3-step executive workflow
        title = f"Nhiệm vụ tự chủ: {raw[:48]}"
        steps = [
            {"step": 1, "name": "Phân tích mục tiêu & Kiểm tra an toàn", "status": "PENDING", "sim3d_action": {"type": "expression", "expression": "THINKING"}, "speech": f"Đã tiếp nhận mục tiêu: {raw}. Bắt đầu kiểm tra an toàn hệ thống."},
            {"step": 2, "name": "Triển khai thực thi tác vụ chính", "status": "PENDING", "sim3d_action": {"type": "expression", "expression": "FOCUSED"}, "speech": f"Đang thực thi giai đoạn chính của nhiệm vụ '{raw[:50]}'."},
            {"step": 3, "name": "Xác minh kết quả & Báo cáo hoàn tất", "status": "PENDING", "sim3d_action": {"type": "expression", "expression": "HAPPY"}, "speech": "Đã hoàn thành toàn bộ các bước trong nhiệm vụ!"},
        ]
        return title, steps

    def create_mission(self, session_id: str, goal_text: str, lang: str = "vi") -> Dict[str, Any]:
        title, steps = self.decompose_goal(goal_text, lang=lang)
        # Immediately execute step 1 (mark IN_PROGRESS -> COMPLETED when step runs)
        if steps:
            steps[0]["status"] = "ACTIVE"
        mid = "msn_" + uuid.uuid4().hex[:10]
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO lumi_missions (id, session_id, title, goal_text, lang, status, current_step, steps_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'RUNNING', 0, ?, ?, ?)
                    """,
                    (mid, session_id, title, goal_text.strip(), lang[:2], json.dumps(steps, ensure_ascii=False), now, now),
                )
                conn.commit()
                self._mission_count += 1
                row = conn.execute("SELECT * FROM lumi_missions WHERE id = ?", (mid,)).fetchone()
        return self._row_to_dict(row)

    def get_active_mission(self, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            if self._mission_count <= 0:
                return None
            with _open_db(self.db_path) as conn:
                if session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE session_id = ? AND status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1"
                    ).fetchone()
        return self._row_to_dict(row) if row else None

    def list_missions(self, limit: int = 12) -> List[Dict[str, Any]]:
        with self._lock:
            if self._mission_count <= 0:
                return []
            with _open_db(self.db_path) as conn:
                rows = conn.execute("SELECT * FROM lumi_missions ORDER BY updated_at DESC LIMIT ?", (max(1, min(50, int(limit))),)).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def advance_step(self, mission_id: Optional[str] = None, session_id: Optional[str] = None, estop_locked: bool = False) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], str]:
        if estop_locked:
            return None, None, "Không thể chạy bước tiếp theo vì Khóa dừng khẩn cấp đang bật."
        with self._lock:
            with _open_db(self.db_path) as conn:
                if mission_id:
                    row = conn.execute("SELECT * FROM lumi_missions WHERE id = ?", (mission_id,)).fetchone()
                elif session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE session_id = ? AND status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1"
                    ).fetchone()
                if not row:
                    return None, None, "Hiện không có nhiệm vụ nào đang chạy."

                m = self._row_to_dict(row)
                steps = m["steps"]
                idx = int(m["current_step"])
                if idx < len(steps):
                    steps[idx]["status"] = "DONE"
                next_idx = idx + 1
                executed_step = None
                if next_idx < len(steps):
                    steps[next_idx]["status"] = "ACTIVE"
                    executed_step = steps[next_idx]
                    next_status = "RUNNING"
                else:
                    next_status = "COMPLETED"
                    next_idx = len(steps)

                now = _now_iso()
                conn.execute(
                    "UPDATE lumi_missions SET status = ?, current_step = ?, steps_json = ?, updated_at = ? WHERE id = ?",
                    (next_status, next_idx, json.dumps(steps, ensure_ascii=False), now, m["id"]),
                )
                conn.commit()
                updated_row = conn.execute("SELECT * FROM lumi_missions WHERE id = ?", (m["id"],)).fetchone()
        updated = self._row_to_dict(updated_row)
        if updated["status"] == "COMPLETED":
            return updated, None, f"Nhiệm vụ '{updated['title']}' đã hoàn thành 100% ({len(steps)}/{len(steps)} bước)!"
        return updated, executed_step, f"Bước {executed_step['step']}/{len(steps)} — {executed_step['name']}: {executed_step.get('speech', '')}"

    def set_status(self, new_status: str, mission_id: Optional[str] = None, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if new_status not in ("RUNNING", "PAUSED", "ABORTED", "COMPLETED"):
            return None
        with self._lock:
            with _open_db(self.db_path) as conn:
                if mission_id:
                    row = conn.execute("SELECT * FROM lumi_missions WHERE id = ?", (mission_id,)).fetchone()
                elif session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE session_id = ? AND status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM lumi_missions WHERE status IN ('RUNNING', 'PAUSED') ORDER BY updated_at DESC LIMIT 1"
                    ).fetchone()
                if not row:
                    return None
                now = _now_iso()
                conn.execute("UPDATE lumi_missions SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, row["id"]))
                conn.commit()
                updated = conn.execute("SELECT * FROM lumi_missions WHERE id = ?", (row["id"],)).fetchone()
        return self._row_to_dict(updated) if updated else None

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        try:
            steps = json.loads(row["steps_json"])
        except Exception:
            steps = []
        done_cnt = sum(1 for s in steps if s.get("status") == "DONE")
        total = max(1, len(steps))
        return {
            "id": row["id"],
            "session_id": row["session_id"],
            "title": row["title"],
            "goal_text": row["goal_text"],
            "lang": row["lang"],
            "status": row["status"],
            "current_step": int(row["current_step"]),
            "total_steps": len(steps),
            "progress_pct": int(round((done_cnt / total) * 100)),
            "steps": steps,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def try_handle_voice(self, user_text: str, session_id: str, target_lang: str = "vi", raw_check_text: Optional[str] = None) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        if not raw:
            return None
        low_no = _norm_key(raw)

        # Control commands on existing mission
        if any(p in low_no for p in self.NEXT_PATTERNS):
            m, step_obj, msg = self.advance_step(session_id=session_id)
            return {
                "intent": "mission_step_advanced",
                "source": "autonomous_mission_orchestrator",
                "expression": "PRAISING" if (m and m["status"] == "COMPLETED") else "FOCUSED",
                "text": msg,
                "routine_actions": (step_obj or {}).get("routine_actions") or [],
                "sim3d_action": (step_obj or {}).get("sim3d_action"),
                "action": {"type": "MISSION_UPDATE", "mission": m, "step": step_obj, "source": "autonomous_mission_orchestrator"},
            }
        if any(p in low_no for p in self.PAUSE_PATTERNS):
            m = self.set_status("PAUSED", session_id=session_id)
            txt = f"Đã tạm dừng nhiệm vụ '{m['title']}'." if m else "Hiện không có nhiệm vụ nào đang chạy để tạm dừng."
            return {
                "intent": "mission_paused",
                "source": "autonomous_mission_orchestrator",
                "expression": "IDLE",
                "text": txt,
                "action": {"type": "MISSION_UPDATE", "mission": m, "source": "autonomous_mission_orchestrator"},
            }
        if any(p in low_no for p in self.RESUME_PATTERNS):
            m = self.set_status("RUNNING", session_id=session_id)
            txt = f"Đã tiếp tục nhiệm vụ '{m['title']}'." if m else "Hiện không có nhiệm vụ nào đang tạm dừng."
            return {
                "intent": "mission_resumed",
                "source": "autonomous_mission_orchestrator",
                "expression": "FOCUSED",
                "text": txt,
                "action": {"type": "MISSION_UPDATE", "mission": m, "source": "autonomous_mission_orchestrator"},
            }
        if any(p in low_no for p in self.ABORT_PATTERNS):
            m = self.set_status("ABORTED", session_id=session_id)
            txt = f"Đã hủy an toàn nhiệm vụ '{m['title']}'." if m else "Hiện không có nhiệm vụ nào đang chạy."
            return {
                "intent": "mission_aborted",
                "source": "autonomous_mission_orchestrator",
                "expression": "IDLE",
                "text": txt,
                "action": {"type": "MISSION_UPDATE", "mission": m, "source": "autonomous_mission_orchestrator"},
            }
        if any(p in low_no for p in self.STATUS_PATTERNS):
            m = self.get_active_mission(session_id=session_id) or self.get_active_mission()
            if not m:
                txt = "Hiện chưa có nhiệm vụ đa bước nào đang hoạt động."
            else:
                lines = [f"{s['step']}. [{s['status']}] {s['name']}" for s in m["steps"]]
                txt = f"Nhiệm vụ '{m['title']}' ({m['status']} · {m['progress_pct']}%):\n" + "\n".join(lines)
            return {
                "intent": "mission_status",
                "source": "autonomous_mission_orchestrator",
                "expression": "SPEAKING",
                "text": txt,
                "action": {"type": "MISSION_STATUS", "mission": m, "source": "autonomous_mission_orchestrator"},
            }

        # Start new mission
        for pat in self.START_PATTERNS:
            m_re = pat.search(raw)
            if m_re:
                goal = m_re.group(1).strip()
                if len(goal) < 4:
                    continue
                unsafe, reason = _is_unsafe_or_secret(raw_check_text or goal)
                if unsafe:
                    return {
                        "intent": "mission_blocked_security",
                        "source": "autonomous_mission_orchestrator",
                        "expression": "ALERT",
                        "text": "Không thể tạo nhiệm vụ chứa nội dung hoặc lệnh không an toàn.",
                        "action": {"type": "MISSION_BLOCKED", "reason": reason, "source": "autonomous_mission_orchestrator"},
                    }
                mission = self.create_mission(session_id, goal, lang=target_lang)
                first_step = mission["steps"][0] if mission["steps"] else None
                plan_lines = "\n".join(f"{s['step']}. {s['name']}" for s in mission["steps"])
                return {
                    "intent": "mission_started",
                    "source": "autonomous_mission_orchestrator",
                    "expression": "FOCUSED",
                    "text": (
                        f"Đã lập kế hoạch & khởi chạy nhiệm vụ '{mission['title']}' ({len(mission['steps'])} bước):\n"
                        f"{plan_lines}\n"
                        f"Đang thực thi Bước 1: {first_step['name'] if first_step else ''}. "
                        "Nói 'bước tiếp theo nhiệm vụ' để chuyển bước hoặc 'tạm dừng nhiệm vụ' bất cứ lúc nào!"
                    ),
                    "routine_actions": (first_step or {}).get("routine_actions") or [],
                    "sim3d_action": (first_step or {}).get("sim3d_action"),
                    "action": {
                        "type": "MISSION_STARTED",
                        "mission": mission,
                        "step": first_step,
                        "source": "autonomous_mission_orchestrator",
                    },
                }
        return None


# ==============================================================================
# 4. 5-LANGUAGE SIMULTANEOUS DUAL-PARTY LIVE INTERPRETER BRIDGE
# ==============================================================================

_CONFERENCE_PHRASES: List[Dict[str, str]] = [
    {
        "vi": "Xin chào, rất vui được gặp bạn hôm nay.",
        "en": "Hello, it is a pleasure to meet you today.",
        "zh": "您好，今天很高兴见到您。",
        "ko": "안녕하세요, 오늘 만나 뵙게 되어 정말 반갑습니다.",
        "ja": "こんにちは、本日お会いできてとても嬉しいです。",
    },
    {
        "vi": "Chào mừng quý khách đến thăm Trường Cao đẳng Công nghệ Bách khoa Hà Nội.",
        "en": "Welcome to Hanoi Polytechnic College.",
        "zh": "欢迎莅临河内理工专科学校。",
        "ko": "하노이 폴리테크닉 대학에 오신 것을 환영합니다.",
        "ja": "ハノイ工科専門学校へようこそお越しくださいました。",
    },
    {
        "vi": "Chúng tôi rất mong được hợp tác đào tạo và chuyển giao công nghệ.",
        "en": "We look forward to collaborating on training and technology transfer.",
        "zh": "我们非常期待在人才培养和技术转让方面展开合作。",
        "ko": "교육 및 기술 이전 분야에서 긴밀히 협력하기를 기대합니다.",
        "ja": "人材育成および技術移転の分野で協力できることを楽しみにしております。",
    },
    {
        "vi": "Cảm ơn bạn rất nhiều vì buổi trao đổi hôm nay.",
        "en": "Thank you very much for today's discussion.",
        "zh": "非常感谢您今天的交流。",
        "ko": "오늘 뜻깊은 논의에 진심으로 감사드립니다.",
        "ja": "本日の有意義な議論に心より感謝いたします。",
    },
    {
        "vi": "Hẹn gặp lại bạn vào tuần sau.",
        "en": "See you again next week.",
        "zh": "期待下周再次见到您。",
        "ko": "다음 주에 다시 뵙겠습니다.",
        "ja": "来週またお会いしましょう。",
    },
    {
        "vi": "Chúng tôi đồng ý với đề xuất này.",
        "en": "We agree with this proposal.",
        "zh": "我们同意这项提议。",
        "ko": "이 제안에 동의합니다.",
        "ja": "このご提案に賛成いたします。",
    },
    {
        "vi": "Xin vui lòng gửi lịch trình chi tiết cho chúng tôi.",
        "en": "Please send us the detailed schedule.",
        "zh": "请将详细日程发送给我们。",
        "ko": "자세한 일정을 보내 주시겠습니까?",
        "ja": "詳細なスケジュールをお送りいただけますでしょうか。",
    },
]

_WORD_GLOSSARY: Dict[str, Dict[str, str]] = {
    "xin chao": {"en": "Hello", "zh": "您好", "ko": "안녕하세요", "ja": "こんにちは", "vi": "Xin chào"},
    "hello": {"vi": "Xin chào", "zh": "您好", "ko": "안녕하세요", "ja": "こんにちは", "en": "Hello"},
    "cam on": {"en": "Thank you", "zh": "谢谢", "ko": "감사합니다", "ja": "ありがとうございます", "vi": "Cảm ơn"},
    "thank you": {"vi": "Cảm ơn bạn", "zh": "谢谢您", "ko": "감사합니다", "ja": "ありがとうございます", "en": "Thank you"},
    "hop tac": {"en": "cooperation", "zh": "合作", "ko": "협력", "ja": "協力", "vi": "hợp tác"},
    "lich trinh": {"en": "schedule", "zh": "日程", "ko": "일정", "ja": "スケジュール", "vi": "lịch trình"},
    "dong y": {"en": "agree", "zh": "同意", "ko": "동의합니다", "ja": "賛成します", "vi": "đồng ý"},
    "thu vien": {"en": "library", "zh": "图书馆", "ko": "도서관", "ja": "図書館", "vi": "thư viện"},
    "phong dao tao": {"en": "Academic Affairs Office", "zh": "教务处", "ko": "교무처", "ja": "教務課", "vi": "Phòng Đào tạo"},
    "sinh vien": {"en": "student", "zh": "学生", "ko": "학생", "ja": "学生", "vi": "sinh viên"},
    "giam doc": {"en": "director", "zh": "主任", "ko": "원장님", "ja": "ディレクター", "vi": "giám đốc"},
}


class LiveInterpreterBridge:
    """Simultaneous 5-language dual-party conference bridge with auto-minutes export."""

    START_PATTERNS = (
        re.compile(r"(?:bật|bat|mở|mo|khởi động|khoi dong)\s+(?:cầu nối\s+)?(?:phiên dịch|phien dich|thông dịch|thong dich)\s*(?:hội nghị|hoi nghi|2 chiều|hai chiều|2 chieu|song phương|song phuong)?\s*(.+)$", re.IGNORECASE),
        re.compile(r"(?:start|enable|open)\s+(?:live\s+)?(?:interpreter\s+)?bridge\s+(.+)$", re.IGNORECASE),
    )

    STOP_PATTERNS = (
        "ket thuc phien dich", "dung phien dich", "tat phien dich", "tat cau noi",
        "xuat bien ban phien dich", "end live bridge", "stop bridge", "export meeting minutes",
    )

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_SIGNATURE_DB
        self._lock = threading.Lock()
        self._active_sessions: set = set()
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_bridge_sessions (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        lang_a TEXT NOT NULL,
                        lang_b TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'ACTIVE',
                        turns_json TEXT NOT NULL DEFAULT '[]',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
                rows = conn.execute("SELECT DISTINCT session_id FROM lumi_bridge_sessions WHERE status = 'ACTIVE'").fetchall()
                self._active_sessions = {str(r["session_id"]) for r in rows}
                rc = conn.execute("SELECT COUNT(*) FROM lumi_bridge_sessions").fetchone()
                self._bridge_count = int(rc[0]) if rc else 0

    @staticmethod
    def _extract_lang_pair(text: str) -> Tuple[str, str]:
        low = str(text or "").lower()
        low_no = strip_accents(low)
        found: List[Tuple[int, str]] = []
        for code, aliases in LANG_ALIASES.items():
            best_pos = -1
            for a in aliases:
                pos = low.find(a)
                if pos == -1:
                    pos = low_no.find(a)
                if pos != -1 and (best_pos == -1 or pos < best_pos):
                    best_pos = pos
            if best_pos != -1:
                found.append((best_pos, code))
        found.sort(key=lambda x: x[0])
        ordered = [c for _, c in found]
        if len(ordered) >= 2:
            return ordered[0], ordered[1]
        if len(ordered) == 1:
            other = "en" if ordered[0] == "vi" else "vi"
            return ("vi", ordered[0]) if other == "vi" else (ordered[0], other)
        return "vi", "en"

    def start_bridge(self, session_id: str, lang_a: str, lang_b: str) -> Dict[str, Any]:
        la = lang_a if lang_a in LANG_NAMES_VI else "vi"
        lb = lang_b if lang_b in LANG_NAMES_VI and lang_b != la else ("en" if la != "en" else "ko")
        bid = "brg_" + uuid.uuid4().hex[:10]
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    "UPDATE lumi_bridge_sessions SET status = 'CLOSED', updated_at = ? WHERE session_id = ? AND status = 'ACTIVE'",
                    (now, session_id),
                )
                conn.execute(
                    """
                    INSERT INTO lumi_bridge_sessions (id, session_id, lang_a, lang_b, status, turns_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'ACTIVE', '[]', ?, ?)
                    """,
                    (bid, session_id, la, lb, now, now),
                )
                conn.commit()
                self._active_sessions.add(session_id)
                self._bridge_count = getattr(self, "_bridge_count", 0) + 1
                row = conn.execute("SELECT * FROM lumi_bridge_sessions WHERE id = ?", (bid,)).fetchone()
        return self._row_to_dict(row)

    def get_active_bridge(self, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            if session_id and session_id not in self._active_sessions:
                return None
            if not session_id and not self._active_sessions:
                return None
            with _open_db(self.db_path) as conn:
                if session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_bridge_sessions WHERE session_id = ? AND status = 'ACTIVE' ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM lumi_bridge_sessions WHERE status = 'ACTIVE' ORDER BY updated_at DESC LIMIT 1"
                    ).fetchone()
        return self._row_to_dict(row) if row else None

    def get_latest_bridge(self, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            if getattr(self, "_bridge_count", 1) <= 0:
                return None
            with _open_db(self.db_path) as conn:
                if session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_bridge_sessions WHERE session_id = ? ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute("SELECT * FROM lumi_bridge_sessions ORDER BY updated_at DESC LIMIT 1").fetchone()
        return self._row_to_dict(row) if row else None

    def close_bridge(self, session_id: Optional[str] = None, bridge_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                if bridge_id:
                    row = conn.execute("SELECT * FROM lumi_bridge_sessions WHERE id = ?", (bridge_id,)).fetchone()
                elif session_id:
                    row = conn.execute(
                        "SELECT * FROM lumi_bridge_sessions WHERE session_id = ? AND status = 'ACTIVE' ORDER BY updated_at DESC LIMIT 1",
                        (session_id,),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM lumi_bridge_sessions WHERE status = 'ACTIVE' ORDER BY updated_at DESC LIMIT 1"
                    ).fetchone()
                if not row:
                    return None
                conn.execute("UPDATE lumi_bridge_sessions SET status = 'CLOSED', updated_at = ? WHERE id = ?", (now, row["id"]))
                conn.commit()
                self._active_sessions.discard(str(row["session_id"]))
                updated = conn.execute("SELECT * FROM lumi_bridge_sessions WHERE id = ?", (row["id"],)).fetchone()
        return self._row_to_dict(updated)

    @classmethod
    def translate_offline_or_phrasebook(cls, text: str, src_lang: str, dst_lang: str) -> str:
        from lumi_os.ai.translator_and_coach import SmartTranslatorAndCoachEngine

        # 1. Exact/near conference phrase match
        q_norm = _norm_key(text)
        best_score = 0.0
        best_row = None
        q_tokens = set(q_norm.split())
        for row in _CONFERENCE_PHRASES:
            ref = _norm_key(row.get(src_lang, ""))
            if not ref:
                continue
            if q_norm == ref or (len(q_norm) >= 4 and (q_norm in ref or ref in q_norm)):
                return row.get(dst_lang, text)
            r_tokens = set(ref.split())
            if q_tokens and r_tokens:
                ov = len(q_tokens & r_tokens) / max(1, len(q_tokens | r_tokens))
                if ov > best_score:
                    best_score = ov
                    best_row = row
        if best_row and best_score >= 0.45:
            return best_row.get(dst_lang, text)

        # 2. Existing 5-language offline phrasebook (SmartTranslatorAndCoachEngine.lookup_phrase)
        try:
            tr_res = SmartTranslatorAndCoachEngine.lookup_phrase(text, dest_lang=dst_lang)
            if tr_res and tr_res.get("translated"):
                return str(tr_res["translated"])
        except Exception:
            pass

        # 3. Compositional glossary translation fallback (never returns empty)
        hits = []
        for k, mp in _WORD_GLOSSARY.items():
            if k in q_norm and mp.get(dst_lang):
                hits.append(mp[dst_lang])
        if hits:
            return " · ".join(dict.fromkeys(hits))

        # Clean framed bilingual relay
        prefix = {
            "vi": "[Chuyển ngữ trực tiếp]",
            "en": "[Live Relay]",
            "zh": "[实时传译]",
            "ko": "[실시간 통역]",
            "ja": "[リアルタイム通訳]",
        }.get(dst_lang, "[Live Relay]")
        return f"{prefix} {text}"

    def translate_turn(self, session_id: str, utterance: str, llm_translator=None) -> Optional[Dict[str, Any]]:
        active = self.get_active_bridge(session_id)
        if not active:
            return None
        detected = detect_language(utterance)
        la, lb = active["lang_a"], active["lang_b"]
        if detected == lb:
            src_lang, dst_lang = lb, la
        elif detected == la:
            src_lang, dst_lang = la, lb
        else:
            # Default alternate from lang_a -> lang_b
            src_lang, dst_lang = la, lb

        translated = ""
        if callable(llm_translator):
            try:
                translated = str(llm_translator(utterance, src_lang, dst_lang) or "").strip()
            except Exception:
                translated = ""
        if not translated:
            translated = self.translate_offline_or_phrasebook(utterance, src_lang, dst_lang)

        turns = list(active["turns"])
        turn_entry = {
            "idx": len(turns) + 1,
            "time": datetime.now(VN_TZ).strftime("%H:%M:%S"),
            "src_lang": src_lang,
            "dst_lang": dst_lang,
            "source_text": utterance.strip(),
            "translated_text": translated,
        }
        turns.append(turn_entry)
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    "UPDATE lumi_bridge_sessions SET turns_json = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(turns, ensure_ascii=False), now, active["id"]),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM lumi_bridge_sessions WHERE id = ?", (active["id"],)).fetchone()
        return {"bridge": self._row_to_dict(updated), "turn": turn_entry}

    @staticmethod
    def build_minutes_markdown(bridge: Dict[str, Any]) -> str:
        la_name = LANG_NAMES_VI.get(bridge["lang_a"], bridge["lang_a"])
        lb_name = LANG_NAMES_VI.get(bridge["lang_b"], bridge["lang_b"])
        turns = bridge.get("turns") or []
        action_items = [
            t for t in turns
            if any(k in _norm_key(t.get("source_text", "") + " " + t.get("translated_text", "")) for k in ("dong y", "agree", "lich trinh", "schedule", "hop tac", "collaborat", "gui", "send", "tuan sau", "next week"))
        ]
        lines = [
            f"# Biên bản Hội nghị Song ngữ Robot LUMI ({la_name} <-> {lb_name})",
            f"- Mã phiên: `{bridge['id']}`",
            f"- Thời gian: {bridge['created_at']} -> {bridge['updated_at']}",
            f"- Tổng số lượt trao đổi: {len(turns)}",
            "",
            "## Điểm thống nhất & Đầu việc trích xuất tự động",
        ]
        if action_items:
            for it in action_items[:8]:
                lines.append(f"- [{it['time']}] ({it['src_lang'].upper()} -> {it['dst_lang'].upper()}) {it['source_text']} => {it['translated_text']}")
        else:
            lines.append("- Chưa phát hiện đầu việc cụ thể; xem toàn bộ nội dung trao đổi bên dưới.")
        lines.extend(["", "## Nội dung Phiên dịch Song ngữ chi tiết"])
        for t in turns:
            lines.append(f"{t['idx']}. **[{t['time']}] {t['src_lang'].upper()} -> {t['dst_lang'].upper()}**")
            lines.append(f"   - Gốc: {t['source_text']}")
            lines.append(f"   - Dịch: {t['translated_text']}")
        return "\n".join(lines)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        try:
            turns = json.loads(row["turns_json"])
        except Exception:
            turns = []
        return {
            "id": row["id"],
            "session_id": row["session_id"],
            "lang_a": row["lang_a"],
            "lang_b": row["lang_b"],
            "status": row["status"],
            "turn_count": len(turns),
            "turns": turns,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def try_handle_voice(self, user_text: str, session_id: str, llm_translator=None) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        if not raw:
            return None
        low_no = _norm_key(raw)

        # 1. Stop / Export Bridge
        if any(p in low_no for p in self.STOP_PATTERNS):
            closed = self.close_bridge(session_id=session_id) or self.get_latest_bridge(session_id=session_id)
            if not closed:
                return {
                    "intent": "bridge_not_active",
                    "source": "live_interpreter_bridge",
                    "expression": "SPEAKING",
                    "text": "Hiện chưa có phiên cầu nối phiên dịch 2 chiều nào đang mở.",
                    "action": {"type": "BRIDGE_STATUS", "bridge": None, "source": "live_interpreter_bridge"},
                }
            md = self.build_minutes_markdown(closed)
            return {
                "intent": "bridge_closed_minutes",
                "source": "live_interpreter_bridge",
                "expression": "PRAISING",
                "text": f"Đã kết thúc cầu nối phiên dịch 2 chiều ({LANG_NAMES_VI[closed['lang_a']]} ↔ {LANG_NAMES_VI[closed['lang_b']]}) và tổng hợp biên bản ({closed['turn_count']} lượt trao đổi).\n\n{md[:550]}",
                "action": {
                    "type": "BRIDGE_MINUTES",
                    "bridge": closed,
                    "minutes_markdown": md,
                    "source": "live_interpreter_bridge",
                },
            }

        # 2. Start Bridge
        for pat in self.START_PATTERNS:
            m = pat.search(raw)
            if m:
                la, lb = self._extract_lang_pair(m.group(1))
                br = self.start_bridge(session_id, la, lb)
                return {
                    "intent": "bridge_started",
                    "source": "live_interpreter_bridge",
                    "expression": "WELCOMING",
                    "text": (
                        f"Đã bật Cầu nối Phiên dịch 2 Chiều tự động: {LANG_NAMES_VI[la]} ↔ {LANG_NAMES_VI[lb]}!\n"
                        "Hai bên chỉ cần nói tự nhiên lần lượt — Lumi sẽ tự nhận diện ngôn ngữ, dịch tức thì sang tiếng đối phương và ghi biên bản song ngữ. "
                        "Nói 'kết thúc phiên dịch' khi muốn xuất biên bản!"
                    ),
                    "action": {"type": "BRIDGE_STARTED", "bridge": br, "source": "live_interpreter_bridge"},
                }

        # 3. Active Bridge Pass-Through Simultaneous Translation
        active = self.get_active_bridge(session_id)
        if active:
            res = self.translate_turn(session_id, raw, llm_translator=llm_translator)
            if res:
                t = res["turn"]
                return {
                    "intent": "bridge_live_translated",
                    "source": "live_interpreter_bridge",
                    "expression": "SPEAKING",
                    "language": t["dst_lang"],
                    "text": f"[{t['src_lang'].upper()} -> {t['dst_lang'].upper()}] {t['translated_text']}",
                    "speech_segments": [{"text": t["translated_text"], "lang": t["dst_lang"]}],
                    "action": {
                        "type": "BRIDGE_TURN",
                        "bridge": res["bridge"],
                        "turn": t,
                        "source": "live_interpreter_bridge",
                    },
                }
        return None


# ==============================================================================
# 5. INSTANT VOICE SELF-LEARNER + GLASS-BOX NEURAL DECISION TRACE
# ==============================================================================

_VI_STOPWORDS = {
    "la", "gi", "o", "dau", "nao", "co", "khong", "cua", "va", "cho", "minh", "toi",
    "ban", "voi", "ve", "trong", "may", "gio", "khi", "the", "sao", "nhu", "duoc",
    "what", "where", "when", "is", "are", "the", "a", "an", "in", "on", "at", "of", "to", "for",
}


class InstantVoiceLearner:
    """Zero-restart spoken knowledge teaching & recall engine with strict security gate."""

    TEACH_PATTERNS = (
        re.compile(r"^(?:ghi nhận kiến thức|ghi nhan kien thuc|cập nhật thông tin|cap nhat thong tin|học kiến thức|hoc kien thuc|dạy kiến thức|day kien thuc)\s*[:\-]\s*(.+)$", re.IGNORECASE),
        re.compile(r"^(?:sai rồi|sai roi|không đúng|khong dung|sửa lại|sua lai)\s*[,:\-]\s*(.+)$", re.IGNORECASE),
        re.compile(r"^(?:remember fact|learn fact|update knowledge|correction)\s*[:\-]\s*(.+)$", re.IGNORECASE),
    )

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_SIGNATURE_DB
        self._lock = threading.Lock()
        self._facts_cache: List[Dict[str, Any]] = []
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_learned_facts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        topic_key TEXT UNIQUE NOT NULL,
                        fact_text TEXT NOT NULL,
                        keywords TEXT NOT NULL,
                        lang TEXT NOT NULL DEFAULT 'vi',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
                rows = conn.execute("SELECT * FROM lumi_learned_facts ORDER BY updated_at DESC LIMIT 100").fetchall()
                self._facts_cache = [dict(r) for r in rows]

    @staticmethod
    def _extract_tokens(text: str) -> List[str]:
        norm = _norm_key(text)
        return [tok for tok in norm.split() if len(tok) >= 2 and tok not in _VI_STOPWORDS]

    def teach_fact(self, fact_text: str, lang: str = "vi") -> Dict[str, Any]:
        clean = scrub_secrets(str(fact_text or "").strip())
        tokens = self._extract_tokens(clean)
        if len(clean) < 6 or not tokens:
            raise ValueError("Nội dung kiến thức quá ngắn.")
        # Build topic key from first 3 meaningful tokens (subject entity)
        topic_key = " ".join(tokens[:3])
        kw_str = " ".join(dict.fromkeys(tokens))
        now = _now_iso()
        with self._lock:
            with _open_db(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO lumi_learned_facts (topic_key, fact_text, keywords, lang, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(topic_key) DO UPDATE SET
                        fact_text = excluded.fact_text,
                        keywords = excluded.keywords,
                        lang = excluded.lang,
                        updated_at = excluded.updated_at
                    """,
                    (topic_key, clean, kw_str, lang[:2], now, now),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM lumi_learned_facts WHERE topic_key = ?", (topic_key,)).fetchone()
                all_rows = conn.execute("SELECT * FROM lumi_learned_facts ORDER BY updated_at DESC LIMIT 100").fetchall()
                self._facts_cache = [dict(r) for r in all_rows]
        return dict(row)

    def query_fact(self, question: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            if not self._facts_cache:
                return None
            rows = list(self._facts_cache)
        q_tokens = set(self._extract_tokens(question))
        if len(q_tokens) < 2:
            return None
        best = None
        best_score = 0.0
        for r in rows:
            f_tokens = set(str(r["keywords"] or "").split())
            topic_tokens = set(str(r["topic_key"] or "").split())
            if not f_tokens:
                continue
            overlap = len(q_tokens & f_tokens)
            topic_ov = len(q_tokens & topic_tokens)
            score = (overlap / max(1, len(q_tokens))) * 0.65 + (topic_ov / max(1, len(topic_tokens))) * 0.35
            if overlap >= 2 and score > best_score:
                best_score = score
                best = dict(r)
        if best and best_score >= 0.55:
            best["match_score"] = round(best_score, 3)
            return best
        return None

    def list_facts(self, limit: int = 30) -> List[Dict[str, Any]]:
        lim = max(1, min(100, int(limit)))
        with self._lock:
            return [dict(r) for r in self._facts_cache[:lim]]

    def delete_fact(self, fact_id: int) -> bool:
        with self._lock:
            with _open_db(self.db_path) as conn:
                cur = conn.execute("DELETE FROM lumi_learned_facts WHERE id = ?", (int(fact_id),))
                conn.commit()
                if cur.rowcount > 0:
                    all_rows = conn.execute("SELECT * FROM lumi_learned_facts ORDER BY updated_at DESC LIMIT 100").fetchall()
                    self._facts_cache = [dict(r) for r in all_rows]
                return cur.rowcount > 0

    def try_handle_voice_teach(self, user_text: str, target_lang: str = "vi", raw_check_text: Optional[str] = None) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        for pat in self.TEACH_PATTERNS:
            m = pat.match(raw)
            if m:
                fact = m.group(1).strip()
                unsafe, reason = _is_unsafe_or_secret(raw_check_text or raw)
                if unsafe:
                    return {
                        "intent": "voice_teach_blocked",
                        "source": "instant_voice_learner",
                        "expression": "ALERT",
                        "text": "Không thể lưu kiến thức chứa thông tin mật, khóa API hoặc câu lệnh không an toàn.",
                        "action": {"type": "FACT_BLOCKED", "reason": reason, "source": "instant_voice_learner"},
                    }
                try:
                    saved = self.teach_fact(fact, lang=target_lang)
                except ValueError as exc:
                    return {
                        "intent": "voice_teach_invalid",
                        "source": "instant_voice_learner",
                        "expression": "CONFUSED",
                        "text": str(exc),
                        "action": {"type": "FACT_INVALID", "source": "instant_voice_learner"},
                    }
                return {
                    "intent": "voice_fact_learned",
                    "source": "instant_voice_learner",
                    "expression": "PRAISING",
                    "text": f"Cảm ơn bạn đã cập nhật! Mình đã ghi nhớ ngay kiến thức mới: \"{saved['fact_text']}\". Từ lượt hỏi tiếp theo mình sẽ trả lời theo thông tin này ngay lập tức.",
                    "action": {"type": "FACT_LEARNED", "fact": saved, "source": "instant_voice_learner"},
                }
        return None


class NeuralTraceBuffer:
    """Thread-safe Glass-Box Explainable Decision Trace ring buffer."""

    def __init__(self, maxlen: int = 30):
        self._lock = threading.Lock()
        self._buf: collections.deque = collections.deque(maxlen=max(10, int(maxlen)))

    def record(
        self,
        *,
        turn_id: str,
        session_id: str,
        lang: str,
        intent: str,
        source: str,
        emotion: str,
        latency_ms: float,
        safety_ok: bool = True,
        user_preview: str = "",
    ) -> Dict[str, Any]:
        safe_lat = round(float(latency_ms), 2) if math.isfinite(float(latency_ms or 0.0)) else 0.0
        entry = {
            "turn_id": str(turn_id or ""),
            "session_id": str(session_id or ""),
            "time": datetime.now(VN_TZ).strftime("%H:%M:%S"),
            "lang": str(lang or "vi")[:2].upper(),
            "intent": str(intent or "conversational_reply"),
            "pipeline_stage": str(source or "lumi_core"),
            "emotion": str(emotion or "CALM_NEUTRAL"),
            "safety_status": "PASS" if safety_ok else "BLOCKED",
            "latency_ms": safe_lat,
            "user_preview": scrub_secrets(str(user_preview or ""))[:72],
        }
        with self._lock:
            self._buf.appendleft(entry)
        return entry

    def recent(self, limit: int = 12) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._buf)[: max(1, min(30, int(limit)))]


# ==============================================================================
# SINGLETON ACCESSORS FOR PRODUCTION RUNTIME (TEST-OVERRIDABLE)
# ==============================================================================

_SINGLETON_LOCK = threading.Lock()
_SYNESTHESIA_ENGINE: Optional[AffectiveSynesthesiaEngine] = None
_ROUTINE_ENGINE: Optional[EmbodiedRoutineEngine] = None
_MISSION_ORCHESTRATOR: Optional[AutonomousMissionOrchestrator] = None
_BRIDGE_ENGINE: Optional[LiveInterpreterBridge] = None
_VOICE_LEARNER: Optional[InstantVoiceLearner] = None
_NEURAL_TRACE: Optional[NeuralTraceBuffer] = None


def get_synesthesia_engine() -> AffectiveSynesthesiaEngine:
    global _SYNESTHESIA_ENGINE
    with _SINGLETON_LOCK:
        if _SYNESTHESIA_ENGINE is None:
            _SYNESTHESIA_ENGINE = AffectiveSynesthesiaEngine()
        return _SYNESTHESIA_ENGINE


def get_routine_engine(db_path: Optional[str] = None) -> EmbodiedRoutineEngine:
    global _ROUTINE_ENGINE
    if db_path:
        return EmbodiedRoutineEngine(db_path=db_path)
    with _SINGLETON_LOCK:
        if _ROUTINE_ENGINE is None:
            _ROUTINE_ENGINE = EmbodiedRoutineEngine()
        return _ROUTINE_ENGINE


def get_mission_orchestrator(db_path: Optional[str] = None) -> AutonomousMissionOrchestrator:
    global _MISSION_ORCHESTRATOR
    if db_path:
        return AutonomousMissionOrchestrator(db_path=db_path)
    with _SINGLETON_LOCK:
        if _MISSION_ORCHESTRATOR is None:
            _MISSION_ORCHESTRATOR = AutonomousMissionOrchestrator()
        return _MISSION_ORCHESTRATOR


def get_interpreter_bridge(db_path: Optional[str] = None) -> LiveInterpreterBridge:
    global _BRIDGE_ENGINE
    if db_path:
        return LiveInterpreterBridge(db_path=db_path)
    with _SINGLETON_LOCK:
        if _BRIDGE_ENGINE is None:
            _BRIDGE_ENGINE = LiveInterpreterBridge()
        return _BRIDGE_ENGINE


def get_voice_learner(db_path: Optional[str] = None) -> InstantVoiceLearner:
    global _VOICE_LEARNER
    if db_path:
        return InstantVoiceLearner(db_path=db_path)
    with _SINGLETON_LOCK:
        if _VOICE_LEARNER is None:
            _VOICE_LEARNER = InstantVoiceLearner()
        return _VOICE_LEARNER


def get_neural_trace_buffer() -> NeuralTraceBuffer:
    global _NEURAL_TRACE
    with _SINGLETON_LOCK:
        if _NEURAL_TRACE is None:
            _NEURAL_TRACE = NeuralTraceBuffer(maxlen=30)
        return _NEURAL_TRACE
