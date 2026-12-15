#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/utilities.py
Smart Unit & Academic GPA Converter + Persistent Personal User Memory (LUMI OS v10.0).

Capabilities:
1. SmartConverterEngine:
   - Exact deterministic conversions across 7 physical dimensions:
     length, mass/weight, temperature, digital storage, speed, volume, and time.
   - Vietnamese Higher-Education / HPC Credit-System GPA 10.0 <-> 4.0 Scale
     & Academic Classification (Thông tư 08/2021/TT-BGDĐT).
   - Strict non-hijacking guards (never intercepts weather, robot motion, or dynamic FX).
2. UserMemoryStore:
   - SQLite-persisted personal memory across sessions/restarts (WAL mode, thread-safe).
   - Built-in secret/PII blocker (refuses passwords, API keys, tokens, card numbers).
   - Natural VI/EN voice commands (remember, recall, forget) + LLM prompt context injection.
"""
import math
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

try:
    from lumi_os.runtime.security import scrub_secrets
except ImportError:
    def scrub_secrets(text, extra_secrets=None):
        return str(text or "")


VN_TZ = timezone(timedelta(hours=7))


def _fmt_num(val: float) -> str:
    """Format a conversion number cleanly without trailing noise."""
    if not math.isfinite(val):
        return "0"
    if abs(val - round(val)) < 1e-9:
        return f"{int(round(val)):,}".replace(",", ".")
    abs_v = abs(val)
    if abs_v >= 1000:
        s = f"{val:,.2f}".rstrip("0").rstrip(".")
        return s.replace(",", "_").replace(".", ",").replace("_", ".")
    if abs_v >= 1:
        return f"{val:.4f}".rstrip("0").rstrip(".")
    return f"{val:.6f}".rstrip("0").rstrip(".")


class SmartConverterEngine:
    """Exact deterministic physical unit & Vietnamese University GPA converter."""

    # (dimension, base_factor, display_vi, display_en)
    # Note: 'temp' uses dedicated affine conversion.
    UNIT_SPECS = {
        # Length (base: meter)
        "km": ("length", 1000.0, "km", "km"),
        "kilometer": ("length", 1000.0, "km", "km"),
        "kilometers": ("length", 1000.0, "km", "km"),
        "kilomet": ("length", 1000.0, "km", "km"),
        "cay so": ("length", 1000.0, "km", "km"),
        "m": ("length", 1.0, "mét", "m"),
        "met": ("length", 1.0, "mét", "m"),
        "meter": ("length", 1.0, "mét", "m"),
        "meters": ("length", 1.0, "mét", "m"),
        "dm": ("length", 0.1, "dm", "dm"),
        "cm": ("length", 0.01, "cm", "cm"),
        "centimet": ("length", 0.01, "cm", "cm"),
        "centimeter": ("length", 0.01, "cm", "cm"),
        "centimeters": ("length", 0.01, "cm", "cm"),
        "mm": ("length", 0.001, "mm", "mm"),
        "milimet": ("length", 0.001, "mm", "mm"),
        "millimeter": ("length", 0.001, "mm", "mm"),
        "millimeters": ("length", 0.001, "mm", "mm"),
        "inch": ("length", 0.0254, "inch", "inch"),
        "inches": ("length", 0.0254, "inch", "inches"),
        "in": ("length", 0.0254, "inch", "inch"),
        "ft": ("length", 0.3048, "feet", "ft"),
        "foot": ("length", 0.3048, "feet", "ft"),
        "feet": ("length", 0.3048, "feet", "ft"),
        "yd": ("length", 0.9144, "yard", "yd"),
        "yard": ("length", 0.9144, "yard", "yd"),
        "yards": ("length", 0.9144, "yard", "yd"),
        "mile": ("length", 1609.344, "dặm", "mile"),
        "miles": ("length", 1609.344, "dặm", "miles"),
        "dam": ("length", 1609.344, "dặm", "mile"),

        # Mass / Weight (base: gram)
        "tan": ("mass", 1_000_000.0, "tấn", "tonne"),
        "tonne": ("mass", 1_000_000.0, "tấn", "tonne"),
        "tonnes": ("mass", 1_000_000.0, "tấn", "tonnes"),
        "ta": ("mass", 100_000.0, "tạ", "quintal"),
        "yen": ("mass", 10_000.0, "yến", "10 kg"),
        "kg": ("mass", 1000.0, "kg", "kg"),
        "kilogram": ("mass", 1000.0, "kg", "kg"),
        "kilograms": ("mass", 1000.0, "kg", "kg"),
        "kilogam": ("mass", 1000.0, "kg", "kg"),
        "can": ("mass", 1000.0, "kg", "kg"),
        "lang": ("mass", 100.0, "lạng", "100g"),
        "g": ("mass", 1.0, "gram", "g"),
        "gam": ("mass", 1.0, "gram", "g"),
        "gram": ("mass", 1.0, "gram", "g"),
        "grams": ("mass", 1.0, "gram", "g"),
        "mg": ("mass", 0.001, "mg", "mg"),
        "miligram": ("mass", 0.001, "mg", "mg"),
        "lb": ("mass", 453.59237, "pound", "lb"),
        "lbs": ("mass", 453.59237, "pound", "lbs"),
        "pound": ("mass", 453.59237, "pound", "lb"),
        "pounds": ("mass", 453.59237, "pound", "lbs"),
        "oz": ("mass", 28.349523125, "ounce", "oz"),
        "ounce": ("mass", 28.349523125, "ounce", "oz"),
        "ounces": ("mass", 28.349523125, "ounce", "oz"),

        # Temperature (affine)
        "do c": ("temp", 1.0, "độ C", "°C"),
        "c": ("temp", 1.0, "độ C", "°C"),
        "celsius": ("temp", 1.0, "độ C", "°C"),
        "do f": ("temp", 2.0, "độ F", "°F"),
        "f": ("temp", 2.0, "độ F", "°F"),
        "fahrenheit": ("temp", 2.0, "độ F", "°F"),
        "do k": ("temp", 3.0, "Kelvin", "K"),
        "k": ("temp", 3.0, "Kelvin", "K"),
        "kelvin": ("temp", 3.0, "Kelvin", "K"),

        # Digital Storage (base: byte, 1024 binary convention)
        "byte": ("data", 1.0, "byte", "B"),
        "bytes": ("data", 1.0, "byte", "B"),
        "kb": ("data", 1024.0, "KB", "KB"),
        "kilobyte": ("data", 1024.0, "KB", "KB"),
        "mb": ("data", 1024.0 ** 2, "MB", "MB"),
        "megabyte": ("data", 1024.0 ** 2, "MB", "MB"),
        "gb": ("data", 1024.0 ** 3, "GB", "GB"),
        "gigabyte": ("data", 1024.0 ** 3, "GB", "GB"),
        "tb": ("data", 1024.0 ** 4, "TB", "TB"),
        "terabyte": ("data", 1024.0 ** 4, "TB", "TB"),

        # Speed (base: m/s)
        "m/s": ("speed", 1.0, "m/s", "m/s"),
        "mps": ("speed", 1.0, "m/s", "m/s"),
        "km/h": ("speed", 1.0 / 3.6, "km/h", "km/h"),
        "kmh": ("speed", 1.0 / 3.6, "km/h", "km/h"),
        "kph": ("speed", 1.0 / 3.6, "km/h", "km/h"),
        "mph": ("speed", 0.44704, "mph", "mph"),
        "knot": ("speed", 0.514444444, "hải lý/giờ", "knot"),
        "knots": ("speed", 0.514444444, "hải lý/giờ", "knots"),

        # Volume (base: liter)
        "m3": ("volume", 1000.0, "mét khối", "m³"),
        "met khoi": ("volume", 1000.0, "mét khối", "m³"),
        "l": ("volume", 1.0, "lít", "L"),
        "lit": ("volume", 1.0, "lít", "L"),
        "liter": ("volume", 1.0, "lít", "L"),
        "liters": ("volume", 1.0, "lít", "L"),
        "ml": ("volume", 0.001, "ml", "mL"),
        "mililit": ("volume", 0.001, "ml", "mL"),
        "milliliter": ("volume", 0.001, "ml", "mL"),
        "gallon": ("volume", 3.785411784, "gallon", "gallon"),
        "gallons": ("volume", 3.785411784, "gallon", "gallons"),
        "gal": ("volume", 3.785411784, "gallon", "gal"),

        # Area (base: square meter)
        "m2": ("area", 1.0, "m²", "m²"),
        "met vuong": ("area", 1.0, "m²", "m²"),
        "km2": ("area", 1_000_000.0, "km²", "km²"),
        "ha": ("area", 10_000.0, "hecta", "ha"),
        "hecta": ("area", 10_000.0, "hecta", "ha"),
        "hectare": ("area", 10_000.0, "hecta", "ha"),
        "ft2": ("area", 0.09290304, "ft²", "ft²"),
        "sao bac bo": ("area", 360.0, "sào Bắc Bộ", "sào Bắc Bộ"),
        "mau bac bo": ("area", 3600.0, "mẫu Bắc Bộ", "mẫu Bắc Bộ"),

        # Time (base: second)
        "tuan": ("time", 604800.0, "tuần", "week"),
        "week": ("time", 604800.0, "tuần", "week"),
        "weeks": ("time", 604800.0, "tuần", "weeks"),
        "ngay": ("time", 86400.0, "ngày", "day"),
        "day": ("time", 86400.0, "ngày", "day"),
        "days": ("time", 86400.0, "ngày", "days"),
        "gio": ("time", 3600.0, "giờ", "hour"),
        "tieng": ("time", 3600.0, "giờ", "hour"),
        "hour": ("time", 3600.0, "giờ", "hour"),
        "hours": ("time", 3600.0, "giờ", "hours"),
        "phut": ("time", 60.0, "phút", "minute"),
        "minute": ("time", 60.0, "phút", "minute"),
        "minutes": ("time", 60.0, "phút", "minutes"),
        "giay": ("time", 1.0, "giây", "second"),
        "second": ("time", 1.0, "giây", "second"),
        "seconds": ("time", 1.0, "giây", "seconds"),
    }

    _CURRENCY_GUARD = (
        "usd", "vnd", "eur", "jpy", "krw", "cny", "gbp", "btc", "eth",
        "do la", "trieu dong", "nghin dong", "ty gia", "ngoai te", "yen nhat", "nhan dan te",
    )

    _NON_CONVERT_GUARDS = (
        "thoi tiet", "du bao", "troi mua", "troi nang",
        "tien len", "lui lai", "quay trai", "quay phai", "di thang",
        "hen gio", "dem nguoc", "nhac toi", "bao thuc",
    )

    # Sorted longest-first so multi-word units ("km/h", "do c", "met khoi") match before "m"/"c"
    _UNIT_ALT = "|".join(re.escape(k) for k in sorted(UNIT_SPECS.keys(), key=len, reverse=True))
    _UNIT_CONV_RE = re.compile(
        rf"(?:doi|chuyen\s+doi|quy\s+doi|tinh|convert)?\s*"
        rf"(-?\d+(?:[.,]\d+)?)\s*°?\s*({_UNIT_ALT})\s+"
        rf"(?:sang|ra|thanh|doi\s+ra|doi\s+sang|bang\s+bao\s+nhieu|la\s+bao\s+nhieu|bang\s+may|to|in|into|=)\s*°?\s*({_UNIT_ALT})(?![a-z0-9/])",
        re.IGNORECASE,
    )

    @classmethod
    def _convert_temperature(cls, value: float, src_key: str, dst_key: str) -> float:
        src_t = cls.UNIT_SPECS[src_key][1]
        dst_t = cls.UNIT_SPECS[dst_key][1]
        # Convert to Celsius first
        if src_t == 1.0:
            c = value
        elif src_t == 2.0:
            c = (value - 32.0) * 5.0 / 9.0
        else:
            c = value - 273.15
        # Convert from Celsius to target
        if dst_t == 1.0:
            return c
        if dst_t == 2.0:
            return c * 9.0 / 5.0 + 32.0
        return c + 273.15

    @classmethod
    def convert_gpa_10_to_4(cls, score_10: float) -> dict:
        s = float(score_10)
        if s >= 9.0:
            return {"gpa4": 4.0, "letter": "A+", "rank_vi": "Xuất sắc", "rank_en": "Excellent"}
        if s >= 8.5:
            return {"gpa4": 4.0, "letter": "A", "rank_vi": "Giỏi", "rank_en": "Very Good"}
        if s >= 8.0:
            return {"gpa4": 3.5, "letter": "B+", "rank_vi": "Giỏi", "rank_en": "Good (B+)"}
        if s >= 7.0:
            return {"gpa4": 3.0, "letter": "B", "rank_vi": "Khá", "rank_en": "Good"}
        if s >= 6.5:
            return {"gpa4": 2.5, "letter": "C+", "rank_vi": "Khá / Trung bình khá", "rank_en": "Above Average"}
        if s >= 5.5:
            return {"gpa4": 2.0, "letter": "C", "rank_vi": "Trung bình", "rank_en": "Average"}
        if s >= 5.0:
            return {"gpa4": 1.5, "letter": "D+", "rank_vi": "Trung bình yếu", "rank_en": "Below Average"}
        if s >= 4.0:
            return {"gpa4": 1.0, "letter": "D", "rank_vi": "Trung bình yếu (Đạt)", "rank_en": "Pass"}
        return {"gpa4": 0.0, "letter": "F", "rank_vi": "Kém (Không đạt)", "rank_en": "Fail"}

    @classmethod
    def classify_gpa_4(cls, gpa4: float) -> dict:
        g = float(gpa4)
        if g >= 3.60:
            return {"rank_vi": "Xuất sắc", "rank_en": "Excellent (Summa Cum Laude)", "approx_10": "9.0 - 10.0"}
        if g >= 3.20:
            return {"rank_vi": "Giỏi", "rank_en": "Very Good (Magna Cum Laude)", "approx_10": "8.0 - 8.9"}
        if g >= 2.50:
            return {"rank_vi": "Khá", "rank_en": "Good", "approx_10": "7.0 - 7.9"}
        if g >= 2.00:
            return {"rank_vi": "Trung bình", "rank_en": "Average", "approx_10": "5.5 - 6.9"}
        return {"rank_vi": "Yếu / Kém (chưa đạt chuẩn tốt nghiệp)", "rank_en": "Below graduation threshold", "approx_10": "< 5.5"}

    @classmethod
    def _try_resolve_gpa(cls, user_text: str, lower_no: str, lang: str) -> dict:
        has_gpa_cue = any(k in lower_no for k in ("gpa", "he 4", "thang 4", "he 10", "thang 10", "4.0 scale", "xep loai"))
        if not has_gpa_cue:
            return None
        if not any(k in lower_no for k in ("gpa", "diem", "hoc luc", "tot nghiep", "he 4", "thang 4", "he 10", "thang 10", "4.0")):
            return None

        # Ignore numbers that are literally the scale label ("he 10", "he 4", "thang 4", "thang 10", "4.0 scale")
        scrubbed = re.sub(r"\b(?:he|thang|scale)\s*(?:10(?:\.0)?|4(?:\.0)?)\b", " ", lower_no)
        scrubbed = re.sub(r"\b(?:10(?:\.0)?|4(?:\.0)?)\s*(?:scale)\b", " ", scrubbed)
        nums = re.findall(r"\b(\d+(?:[.,]\d+)?)\b", scrubbed)
        if not nums:
            return None
        try:
            score = float(nums[0].replace(",", "."))
        except ValueError:
            return None

        is_to_4 = any(k in lower_no for k in ("sang he 4", "ra he 4", "sang thang 4", "ra thang 4", "he 10 sang", "thang 10 sang", "to 4.0", "to 4 scale"))
        is_gpa4_rank = (
            ("gpa" in lower_no or "he 4" in lower_no or "thang 4" in lower_no)
            and any(k in lower_no for k in ("xep loai", "loai gi", "hoc luc", "tot nghiep", "rank", "classification"))
            and not is_to_4
        )

        if is_to_4 or (score > 4.0 and score <= 10.0):
            if score < 0.0 or score > 10.0:
                return None
            info = cls.convert_gpa_10_to_4(score)
            if lang == "en":
                reply = (
                    f"On the Vietnamese credit scale, {score:.2f}/10 converts to GPA {info['gpa4']:.1f}/4.0 "
                    f"(Letter grade {info['letter']} - {info['rank_en']})."
                )
            else:
                reply = (
                    f"Theo quy chuẩn tín chỉ hiện hành, điểm {score:g} hệ 10 quy đổi sang hệ 4 là "
                    f"{info['gpa4']:.1f} (điểm chữ {info['letter']}, mức {info['rank_vi']})."
                )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "gpa_conversion",
                "source": "smart_converter_engine",
                "action": {
                    "type": "CONVERSION_CARD",
                    "tool": "smart_converter",
                    "category": "gpa_10_to_4",
                    "input_score": score,
                    **info,
                },
            }

        if is_gpa4_rank and 0.0 <= score <= 4.0:
            info = cls.classify_gpa_4(score)
            if lang == "en":
                reply = (
                    f"A GPA of {score:.2f}/4.0 is classified as {info['rank_en']} "
                    f"(roughly {info['approx_10']} on the 10-point scale)."
                )
            else:
                reply = (
                    f"Điểm tích lũy GPA {score:.2f}/4.0 đạt xếp loại {info['rank_vi']} "
                    f"(tương đương khoảng {info['approx_10']} trên thang điểm 10)."
                )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "gpa_classification",
                "source": "smart_converter_engine",
                "action": {
                    "type": "CONVERSION_CARD",
                    "tool": "smart_converter",
                    "category": "gpa_4_rank",
                    "input_gpa": score,
                    **info,
                },
            }

        return None

    @classmethod
    def is_conversion_query(cls, user_text: str) -> bool:
        return cls.resolve(user_text, target_lang="vi") is not None

    @classmethod
    def resolve(cls, user_text: str, target_lang: str = "vi") -> dict:
        if not user_text or not isinstance(user_text, str):
            return None
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"

        if any(g in lower_no for g in cls._NON_CONVERT_GUARDS):
            return None
        if any(re.search(rf"(?<![a-z]){re.escape(c)}(?![a-z])", lower_no) for c in cls._CURRENCY_GUARD):
            return None

        # 1. Academic GPA conversion / classification
        gpa_res = cls._try_resolve_gpa(user_text, lower_no, lang)
        if gpa_res is not None:
            return gpa_res

        # 1b. Compound Imperial Height ("5 feet 8 inch sang cm", "5ft 10in to cm")
        m_ftin = re.search(r"(\d+)\s*(?:feet|foot|ft)\s*(\d+(?:[.,]\d+)?)\s*(?:inch|inches|in)\s*(?:sang|ra|bang\s+bao\s+nhieu|to|in)\s*(cm|m|met)\b", lower_no)
        if m_ftin:
            ft_v = float(m_ftin.group(1))
            in_v = float(m_ftin.group(2).replace(",", "."))
            dst_u = m_ftin.group(3)
            cm_total = (ft_v * 12.0 + in_v) * 2.54
            out_v = cm_total / 100.0 if dst_u in ("m", "met") else cm_total
            out_lbl = "mét" if dst_u in ("m", "met") else "cm"
            reply = (
                f"{int(ft_v)} ft {in_v:g} in equals {_fmt_num(out_v)} {out_lbl}."
                if lang == "en" else
                f"{int(ft_v)} feet {in_v:g} inch bằng {_fmt_num(out_v)} {out_lbl} bạn nhé!"
            )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "unit_convert_length",
                "source": "smart_converter_engine",
                "action": {"type": "CONVERSION_CARD", "category": "length", "output_value": round(out_v, 4), "output_unit": dst_u},
            }

        # 2. Physical unit conversion
        m = cls._UNIT_CONV_RE.search(lower_no)
        if not m:
            return None

        raw_val, src_raw, dst_raw = m.group(1), m.group(2).lower().strip(), m.group(3).lower().strip()
        # Extra guard against short single-letter units matching normal Vietnamese words (e.g. "10 c sang f" vs "10 độ C sang độ F")
        if src_raw in ("c", "f", "k") and "°" not in user_text and "do " not in lower_no and "celsius" not in lower_no and "fahrenheit" not in lower_no:
            return None
        if src_raw == "in" and not any(k in lower_no for k in ("cm", "mm", "m", "ft", "feet", "inch")):
            return None

        src_spec = cls.UNIT_SPECS.get(src_raw)
        dst_spec = cls.UNIT_SPECS.get(dst_raw)
        if not src_spec or not dst_spec:
            return None

        src_dim, src_factor, src_vi, src_en = src_spec
        dst_dim, dst_factor, dst_vi, dst_en = dst_spec
        if src_dim != dst_dim:
            return None

        try:
            val = float(raw_val.replace(",", "."))
        except ValueError:
            return None
        if not math.isfinite(val):
            return None

        if src_dim == "temp":
            result = cls._convert_temperature(val, src_raw, dst_raw)
        else:
            result = (val * src_factor) / dst_factor

        val_str = _fmt_num(val)
        res_str = _fmt_num(result)
        if lang == "en":
            reply = f"{val_str} {src_en} equals {res_str} {dst_en}."
        else:
            reply = f"{val_str} {src_vi} bằng {res_str} {dst_vi} bạn nhé!"

        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": f"unit_convert_{src_dim}",
            "source": "smart_converter_engine",
            "action": {
                "type": "CONVERSION_CARD",
                "tool": "smart_converter",
                "category": src_dim,
                "input_value": val,
                "input_unit": src_raw,
                "output_value": round(result, 6),
                "output_unit": dst_raw,
            },
        }


class UserMemoryStore:
    """Thread-safe SQLite-persisted Personal User Memory with Secret/PII Guard."""

    MAX_FACTS_PER_PROFILE = 64

    _SENSITIVE_MARKERS = (
        "mat khau", "password", "passcode", "pin code", "ma pin",
        "api key", "apikey", "secret key", "access token", "bearer ",
        "cccd", "cmnd", "so the tin dung", "credit card", "cvv", "tai khoan ngan hang",
        "aiza", "sk-", "ghp_", "xoxb-", "ya29.",
    )

    def __init__(self, db_path: str = None):
        self._lock = threading.RLock()
        if db_path:
            self.db_path = db_path
        else:
            from lumi_os.paths import DB_PATH
            self.db_path = DB_PATH
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _init_schema(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS UserMemory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        profile_id TEXT NOT NULL DEFAULT 'default',
                        mem_key TEXT NOT NULL,
                        mem_value TEXT NOT NULL,
                        category TEXT NOT NULL DEFAULT 'fact',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        UNIQUE(profile_id, mem_key)
                    )
                    """
                )
                conn.commit()
            finally:
                conn.close()

    @classmethod
    def contains_sensitive_secret(cls, text: str) -> bool:
        if not text:
            return False
        low = str(text).lower()
        low_no = strip_accents(low)
        if any(m in low or m in low_no for m in cls._SENSITIVE_MARKERS):
            return True
        if scrub_secrets(str(text)) != str(text):
            return True
        # Reject 12+ consecutive digits (national ID / credit card numbers)
        if re.search(r"\b\d{12,19}\b", re.sub(r"[\s\-]", "", low)):
            return True
        return False

    def save_memory(self, mem_key: str, mem_value: str, category: str = "fact", profile_id: str = "default") -> dict:
        key = re.sub(r"[^a-z0-9_:\-]", "_", str(mem_key or "").strip().lower())[:64]
        val = str(mem_value or "").strip()[:240]
        if not key or not val:
            raise ValueError("Thiếu khóa hoặc nội dung cần ghi nhớ.")
        if self.contains_sensitive_secret(f"{key} {val}"):
            raise PermissionError(
                "Vì an toàn bảo mật, mình không lưu mật khẩu, API key, số thẻ hay thông tin nhạy cảm vào bộ nhớ cá nhân nhé!"
            )
        clean_val = scrub_secrets(val)
        now_iso = datetime.now(VN_TZ).isoformat(timespec="seconds")
        pid = str(profile_id or "default").strip()[:64] or "default"
        cat = str(category or "fact").strip().lower()[:32] or "fact"

        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO UserMemory (profile_id, mem_key, mem_value, category, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, mem_key) DO UPDATE SET
                        mem_value = excluded.mem_value,
                        category = excluded.category,
                        updated_at = excluded.updated_at
                    """,
                    (pid, key, clean_val, cat, now_iso, now_iso),
                )
                # Enforce bounded capacity per profile
                cnt = conn.execute(
                    "SELECT COUNT(*) FROM UserMemory WHERE profile_id = ?", (pid,)
                ).fetchone()[0]
                if cnt > self.MAX_FACTS_PER_PROFILE:
                    excess = cnt - self.MAX_FACTS_PER_PROFILE
                    conn.execute(
                        """
                        DELETE FROM UserMemory WHERE id IN (
                            SELECT id FROM UserMemory WHERE profile_id = ?
                            ORDER BY updated_at ASC LIMIT ?
                        )
                        """,
                        (pid, excess),
                    )
                conn.commit()
                row = conn.execute(
                    "SELECT * FROM UserMemory WHERE profile_id = ? AND mem_key = ?", (pid, key)
                ).fetchone()
                return dict(row) if row else {}
            finally:
                conn.close()

    def list_memories(self, profile_id: str = "default") -> list:
        pid = str(profile_id or "default").strip()[:64] or "default"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM UserMemory WHERE profile_id = ? ORDER BY updated_at DESC",
                    (pid,),
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def get_memory(self, mem_key: str, profile_id: str = "default") -> dict:
        pid = str(profile_id or "default").strip()[:64] or "default"
        key = str(mem_key or "").strip().lower()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM UserMemory WHERE profile_id = ? AND mem_key = ?",
                    (pid, key),
                ).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def delete_memory(self, mem_key: str = None, memory_id: int = None, clear_all: bool = False, profile_id: str = "default") -> int:
        pid = str(profile_id or "default").strip()[:64] or "default"
        with self._lock:
            conn = self._connect()
            try:
                if clear_all:
                    cur = conn.execute("DELETE FROM UserMemory WHERE profile_id = ?", (pid,))
                elif memory_id is not None:
                    cur = conn.execute(
                        "DELETE FROM UserMemory WHERE profile_id = ? AND id = ?", (pid, int(memory_id))
                    )
                elif mem_key:
                    cur = conn.execute(
                        "DELETE FROM UserMemory WHERE profile_id = ? AND mem_key = ?",
                        (pid, str(mem_key).strip().lower()),
                    )
                else:
                    return 0
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()

    def build_prompt_context(self, profile_id: str = "default", max_items: int = 8) -> str:
        """Build a compact, sanitized context block for Live LLM system prompt injection."""
        items = self.list_memories(profile_id=profile_id)[:max(1, int(max_items or 8))]
        if not items:
            return ""
        labels = {
            "user_name": "Tên người dùng",
            "major": "Ngành học / nghề nghiệp",
            "favorite_music": "Âm nhạc yêu thích",
            "hobby": "Sở thích",
            "hometown": "Quê quán / nơi ở",
        }
        lines = []
        for it in items:
            k = it.get("mem_key", "")
            v = scrub_secrets(str(it.get("mem_value", ""))).strip()
            if not v:
                continue
            lbl = labels.get(k, "Ghi chú cá nhân")
            lines.append(f"- {lbl}: {v}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Natural Voice Command Parsing & Execution (VI & EN)
    # ------------------------------------------------------------------

    @classmethod
    def parse_voice_command(cls, user_text: str) -> dict:
        if not user_text or not isinstance(user_text, str):
            return None
        raw = user_text.strip()
        lower = raw.lower()
        lower_no = strip_accents(lower)

        # Avoid hijacking questions about Lumi's own name ("bạn tên là gì", "robot tên gì")
        if any(p in lower_no for p in ("ban ten la gi", "ban ten gi", "robot ten gi", "lumi ten gi", "what is your name")):
            return None

        # 1. FORGET / CLEAR
        if any(p in lower_no for p in (
            "quen het ghi nho", "xoa het ghi nho", "xoa toan bo ghi nho", "xoa tri nho ca nhan",
            "quen het ve toi", "quen het ve minh", "forget everything about me", "clear my memory", "erase my memory",
        )):
            return {"action": "clear_all"}

        if any(p in lower_no for p in ("quen ten toi", "quen ten minh", "xoa ten toi", "forget my name")):
            return {"action": "delete_key", "key": "user_name"}

        # 2. RECALL NAME
        if any(p in lower_no for p in (
            "toi ten la gi", "toi ten gi", "minh ten la gi", "minh ten gi",
            "ten cua toi la gi", "ten minh la gi", "ban nho ten toi khong", "ban nho ten minh khong",
            "what is my name", "do you remember my name", "who am i",
        )):
            return {"action": "recall_name"}

        # 3. RECALL ALL MEMORIES
        if any(p in lower_no for p in (
            "ban nho gi ve toi", "ban nho gi ve minh", "lumi nho gi ve toi", "lumi nho gi ve minh",
            "xem ghi nho", "bo nho ca nhan", "danh sach ghi nho", "ban da ghi nho gi",
            "what do you remember about me", "show my memory", "list my memories",
        )):
            return {"action": "recall_all"}

        # 4. SAVE NAME
        m_name_vi = re.search(
            r"(?:ghi\s+nho|nho\s+(?:giup\s+(?:toi|minh)|dum\s+minh)?|hay\s+nho)\s+(?:rang\s+|la\s+)?(?:ten\s+(?:cua\s+)?(?:toi|minh|em)\s+la|(?:toi|minh|em)\s+ten\s+(?:la)?)\s+([^\.,!?\n]{1,40})",
            lower_no,
        )
        m_name_en = re.search(r"remember\s+(?:that\s+)?my\s+name\s+is\s+([^\.,!?\n]{1,40})", lower)
        if m_name_vi or m_name_en:
            # Extract original casing from raw text
            m_orig = re.search(
                r"(?:tên\s+(?:của\s+)?(?:tôi|mình|em)\s+là|(?:tôi|mình|em)\s+tên\s+(?:là)?|ten\s+(?:cua\s+)?(?:toi|minh|em)\s+la|(?:toi|minh|em)\s+ten\s+(?:la)?|my\s+name\s+is)\s+([^\.,!?\n]{1,40})",
                raw,
                re.IGNORECASE,
            )
            name_val = (m_orig.group(1) if m_orig else (m_name_vi or m_name_en).group(1)).strip()
            name_val = re.sub(r"\s+(?:nhé|nhe|nha|nhá|đi|di|giúp\s+mình|giúp\s+tôi)$", "", name_val, flags=re.IGNORECASE).strip()
            if name_val:
                return {"action": "save", "key": "user_name", "value": name_val, "category": "identity"}

        # 5. SAVE GENERAL FACT / PREFERENCE
        m_rem = re.match(
            r"^(?:lumi\s+(?:ơi|oi)[,\s]*)?(?:hãy\s+|hay\s+)?(?:ghi\s+nhớ|ghi\s+nho|nhớ\s+giúp\s+(?:tôi|toi|mình|minh)|nho\s+giup\s+(?:toi|minh)|hãy\s+nhớ|hay\s+nho|remember)\s*(?:rằng|rang|là|la|that|:)?\s+(.{3,220})$",
            raw,
            re.IGNORECASE,
        )
        if m_rem:
            fact_val = m_rem.group(1).strip(" .,!?")
            fact_val = re.sub(r"\s+(?:nhé|nhe|nha|nhá)$", "", fact_val, flags=re.IGNORECASE).strip()
            if not fact_val:
                return None
            fact_no = strip_accents(fact_val.lower())
            if any(k in fact_no for k in ("nganh ", "hoc nganh", "chuyen nganh", "major")):
                key, cat = "major", "study"
            elif any(k in fact_no for k in ("thich nghe nhac", "nhac yeu thich", "favorite music", "like music")):
                key, cat = "favorite_music", "preference"
            elif any(k in fact_no for k in ("thich ", "so thich", "like ", "love ", "hobby")):
                key, cat = "hobby", "preference"
            elif any(k in fact_no for k in ("que o", "song o", "den tu", "hometown", "from ")):
                key, cat = "hometown", "identity"
            else:
                slug = re.sub(r"[^a-z0-9]+", "_", fact_no).strip("_")[:32] or "item"
                key, cat = f"note:{slug}", "note"
            return {"action": "save", "key": key, "value": fact_val, "category": cat}

        return None

    @classmethod
    def is_memory_command(cls, user_text: str) -> bool:
        return cls.parse_voice_command(user_text) is not None

    def execute_voice_command(self, user_text: str, target_lang: str = "vi", profile_id: str = "default") -> dict:
        parsed = self.parse_voice_command(user_text)
        if not parsed:
            return None
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        act = parsed["action"]

        if act == "save":
            try:
                saved = self.save_memory(
                    mem_key=parsed["key"],
                    mem_value=parsed["value"],
                    category=parsed.get("category", "fact"),
                    profile_id=profile_id,
                )
            except PermissionError as exc:
                return {
                    "text": str(exc),
                    "expression": "CONFUSED",
                    "intent": "memory_blocked_secret",
                    "source": "user_memory_store",
                    "action": {"type": "MEMORY_BLOCKED", "tool": "user_memory", "status": "BLOCKED_SECRET"},
                }
            except ValueError as exc:
                return {
                    "text": str(exc),
                    "expression": "CONFUSED",
                    "intent": "memory_invalid",
                    "source": "user_memory_store",
                    "action": {"type": "MEMORY_ERROR", "tool": "user_memory", "status": "INVALID"},
                }
            if parsed["key"] == "user_name":
                reply = (
                    f"Got it! I will remember that your name is {saved['mem_value']}."
                    if lang == "en" else
                    f"Mình đã ghi nhớ rồi nhé, rất vui được trò chuyện cùng {saved['mem_value']}!"
                )
            else:
                reply = (
                    f"Noted! I saved this to your personal memory: {saved['mem_value']}."
                    if lang == "en" else
                    f"Mình đã ghi nhớ vào bộ nhớ cá nhân rồi nhé: {saved['mem_value']}."
                )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "memory_saved",
                "source": "user_memory_store",
                "action": {"type": "MEMORY_SAVED", "tool": "user_memory", "status": "SAVED", "item": saved},
            }

        if act == "recall_name":
            row = self.get_memory("user_name", profile_id=profile_id)
            if row and row.get("mem_value"):
                reply = (
                    f"Your name is {row['mem_value']}!"
                    if lang == "en" else
                    f"Mình nhớ chứ! Bạn tên là {row['mem_value']} đúng không nào?"
                )
            else:
                reply = (
                    "I don't know your name yet. You can say 'remember my name is ...' so I can remember it!"
                    if lang == "en" else
                    "Mình chưa được bạn cho biết tên đâu. Bạn có thể nói 'ghi nhớ tên tôi là ...' để mình lưu lại nhé!"
                )
            return {
                "text": reply,
                "expression": "HAPPY" if row else "CONFUSED",
                "intent": "memory_recall_name",
                "source": "user_memory_store",
                "action": {"type": "MEMORY_RECALL", "tool": "user_memory", "found": bool(row), "item": row},
            }

        if act == "recall_all":
            items = self.list_memories(profile_id=profile_id)
            if not items:
                reply = (
                    "I don't have any personal memories saved for you yet."
                    if lang == "en" else
                    "Hiện mình chưa lưu ghi nhớ cá nhân nào về bạn. Bạn có thể nói 'ghi nhớ tên tôi là ...' bất cứ lúc nào nhé!"
                )
            else:
                vals = [str(it.get("mem_value", "")) for it in items[:8]]
                if lang == "en":
                    reply = f"Here is what I remember about you ({len(items)} items): " + "; ".join(vals) + "."
                else:
                    reply = f"Mình đang lưu {len(items)} ghi nhớ cá nhân về bạn: " + "; ".join(vals) + "."
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "memory_recall_all",
                "source": "user_memory_store",
                "action": {"type": "MEMORY_LIST", "tool": "user_memory", "items": items, "count": len(items)},
            }

        if act == "delete_key":
            cnt = self.delete_memory(mem_key=parsed["key"], profile_id=profile_id)
            reply = (
                "Done, I have forgotten that information."
                if lang == "en" else
                ("Mình đã xóa ghi nhớ đó rồi nhé." if cnt else "Mình hiện chưa lưu thông tin đó.")
            )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "memory_deleted",
                "source": "user_memory_store",
                "action": {"type": "MEMORY_DELETED", "tool": "user_memory", "deleted_count": cnt},
            }

        if act == "clear_all":
            cnt = self.delete_memory(clear_all=True, profile_id=profile_id)
            reply = (
                f"Cleared all {cnt} personal memory entries."
                if lang == "en" else
                f"Mình đã xóa toàn bộ {cnt} mục trong bộ nhớ cá nhân về bạn rồi nhé."
            )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "memory_cleared",
                "source": "user_memory_store",
                "action": {"type": "MEMORY_CLEARED", "tool": "user_memory", "deleted_count": cnt},
            }

        return None


_DEFAULT_MEMORY_STORE = None
_DEFAULT_MEMORY_LOCK = threading.Lock()


def get_user_memory_store(db_path: str = None) -> UserMemoryStore:
    global _DEFAULT_MEMORY_STORE
    if db_path is not None:
        return UserMemoryStore(db_path=db_path)
    with _DEFAULT_MEMORY_LOCK:
        if _DEFAULT_MEMORY_STORE is None:
            _DEFAULT_MEMORY_STORE = UserMemoryStore()
        return _DEFAULT_MEMORY_STORE
