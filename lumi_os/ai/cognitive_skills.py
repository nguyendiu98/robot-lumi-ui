#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/cognitive_skills.py
Hyper-Dimensional Cognitive Utilities, Multi-Turn Ellipsis/Chaining &
Multi-Intent Composer for Robot LUMI OS v10.0.

Covers:
- VN Currency & Financial Mental Math (150k + 85k, 2.5 triệu / 5, discount %, tip %, compound interest)
- Factorial & Percentage Change math
- BMI & Asian Health Classification Calculator
- Date-to-Date Arithmetic, Exact Age & Vietnamese 12-Zodiac, Major VN & Lunar Tet Holidays (2026-2030)
- International Timezone Meeting Converter ("14h Việt Nam là mấy giờ ở Nhật/Mỹ/Hàn/Anh?")
- Smart Pomodoro Focus Timer (built on ReminderTimerManager)
- Random Decision Helper (coin flip, dice roll, pick from options, random number range)
- Multi-Turn Ellipsis & Arithmetic Chaining ("cộng thêm 50 nữa", "còn ở Tokyo?", "còn ở Đà Nẵng?", "còn 7.2?")
- Safe Multi-Intent Compound Splitter ("tắt nhạc và cho biết mấy giờ rồi", "hẹn giờ 5 phút rồi mở nhạc nhẹ")
- Self-Referential Meta-Inspector & Persistent Persona Style Switcher
"""
import math
import random
import re
from datetime import date, datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

VN_TZ = timezone(timedelta(hours=7))


class CognitiveSkillsEngine:
    """Deterministic hyper-cognitive skill module & multi-turn reasoning helper."""

    # Lunar New Year (Mùng 1 Tết Nguyên Đán) exact solar calendar dates 2026–2030
    LUNAR_TET_DATES = {
        2026: date(2026, 2, 17),
        2027: date(2027, 2, 6),
        2028: date(2028, 1, 26),
        2029: date(2029, 2, 13),
        2030: date(2030, 2, 3),
    }

    ZODIAC_VI = ["Thân (Khỉ)", "Dậu (Gà)", "Tuất (Chó)", "Hợi (Lợn)", "Tý (Chuột)", "Sửu (Trâu)",
                 "Dần (Hổ)", "Mão (Mèo)", "Thìn (Rồng)", "Tỵ (Rắn)", "Ngọ (Ngựa)", "Mùi (Dê)"]

    CITY_TZ_OFFSETS = {
        "viet nam": (7, "Việt Nam"), "ha noi": (7, "Việt Nam"), "sai gon": (7, "Việt Nam"), "vn": (7, "Việt Nam"),
        "nhat": (9, "Nhật Bản (Tokyo)"), "nhat ban": (9, "Nhật Bản (Tokyo)"), "tokyo": (9, "Tokyo"),
        "han": (9, "Hàn Quốc (Seoul)"), "han quoc": (9, "Hàn Quốc (Seoul)"), "seoul": (9, "Seoul"),
        "trung quoc": (8, "Trung Quốc (Bắc Kinh)"), "bac kinh": (8, "Bắc Kinh"), "singapore": (8, "Singapore"),
        "my": (-5, "Mỹ (New York EST)"), "new york": (-5, "New York"), "california": (-8, "California (PST)"),
        "los angeles": (-8, "Los Angeles"),
        "anh": (0, "Anh (London)"), "london": (0, "London"),
        "phap": (1, "Pháp (Paris)"), "paris": (1, "Paris"), "duc": (1, "Đức (Berlin)"),
        "uc": (10, "Úc (Sydney)"), "sydney": (10, "Sydney"),
        "thai lan": (7, "Thái Lan"), "an do": (5.5, "Ấn Độ"),
    }

    @staticmethod
    def _fmt_vnd(val: float) -> str:
        if abs(val) >= 1_000_000 and abs(val % 1_000_000) < 1e-6:
            return f"{int(round(val / 1_000_000)):,} triệu".replace(",", ".")
        if abs(val - round(val)) < 1e-6:
            return f"{int(round(val)):,}".replace(",", ".")
        return f"{val:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")

    # ------------------------------------------------------------------
    # 1. BMI & Health Calculator (#23)
    # ------------------------------------------------------------------
    @classmethod
    def _try_bmi(cls, lower_no: str, lang: str) -> dict:
        if "bmi" not in lower_no and not (
            any(k in lower_no for k in ("cao ", "chieu cao")) and any(k in lower_no for k in ("nang ", "can nang"))
        ):
            return None

        # Direct BMI classification ("BMI 23.5 có bình thường không?")
        m_direct = re.search(r"\bbmi\s*(?:la|=|:)?\s*(\d+(?:[.,]\d+)?)\b", lower_no)
        bmi = None
        h_cm = None
        w_kg = None

        # Parse height (1m70, 1.70m, 170cm) and weight (65kg, 65 cân)
        m_hm = re.search(r"\b1\s*m\s*(\d{2})\b", lower_no)
        m_hdec = re.search(r"\b(1[.,]\d{1,2}|2[.,]\d{1,2})\s*m\b", lower_no)
        m_hcm = re.search(r"\b(1\d{2}|2[0-3]\d)\s*cm\b", lower_no)
        m_w = re.search(r"\b(\d{2,3}(?:[.,]\d+)?)\s*(?:kg|ky|ki|can)\b", lower_no)

        if m_hm:
            h_cm = 100.0 + float(m_hm.group(1))
        elif m_hdec:
            h_cm = float(m_hdec.group(1).replace(",", ".")) * 100.0
        elif m_hcm:
            h_cm = float(m_hcm.group(1))
        if m_w:
            w_kg = float(m_w.group(1).replace(",", "."))

        if h_cm and w_kg and 80 <= h_cm <= 250 and 15 <= w_kg <= 300:
            h_m = h_cm / 100.0
            bmi = w_kg / (h_m * h_m)
        elif m_direct:
            val = float(m_direct.group(1).replace(",", "."))
            if 5.0 <= val <= 80.0:
                bmi = val

        if bmi is None:
            return None

        # WHO Asia-Pacific (IDI & WPRO) standard used in Vietnam
        if bmi < 18.5:
            cat_vi, cat_en = "Thiếu cân (gầy)", "Underweight"
        elif bmi < 23.0:
            cat_vi, cat_en = "Bình thường (cân đối lý tưởng chuẩn châu Á)", "Normal (ideal Asian range)"
        elif bmi < 25.0:
            cat_vi, cat_en = "Thừa cân nhẹ (tiền béo phì chuẩn châu Á)", "Overweight (Asian threshold)"
        elif bmi < 30.0:
            cat_vi, cat_en = "Béo phì độ I", "Obese Class I"
        else:
            cat_vi, cat_en = "Béo phì độ II", "Obese Class II"

        bmi_r = round(bmi, 1)
        if lang == "en":
            prefix = f"For {int(round(h_cm))} cm and {w_kg:g} kg, your " if (h_cm and w_kg) else "A "
            reply = f"{prefix}BMI is {bmi_r} — classified as {cat_en} (WHO Asia-Pacific scale)."
        else:
            prefix = f"Với chiều cao {int(round(h_cm))} cm và cân nặng {w_kg:g} kg, chỉ số " if (h_cm and w_kg) else "Chỉ số "
            reply = f"{prefix}BMI là {bmi_r}, thuộc mức {cat_vi}. (Lưu ý: BMI là chỉ số tham khảo nhanh, chưa tách riêng tỷ lệ cơ và mỡ.)"

        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": "cognitive_bmi",
            "source": "cognitive_skills_engine",
            "action": {"type": "INFO_CARD", "tool": "bmi_calculator", "bmi": bmi_r, "category": cat_vi},
        }

    # ------------------------------------------------------------------
    # 2. Random Decision Helper (#28: Coin / Dice / Picker / Range)
    # ------------------------------------------------------------------
    @classmethod
    def _try_random_helper(cls, user_text: str, lower_no: str, lang: str) -> dict:
        if any(k in lower_no for k in ("tung dong xu", "nem dong xu", "flip a coin", "toss a coin", "sap hay ngua")):
            side_vi = random.choice(["Mặt SẤP", "Mặt NGỬA"])
            side_en = "HEADS" if "NGỬA" in side_vi else "TAILS"
            reply = f"Kết quả tung đồng xu: {side_en}!" if lang == "en" else f"Tung đồng xu xong rồi — kết quả ra: {side_vi} nhé!"
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "cognitive_random_coin",
                "source": "cognitive_skills_engine",
                "action": {"type": "RANDOM_DECISION", "kind": "coin", "result": side_vi},
            }

        if any(k in lower_no for k in ("gieo xuc xac", "tung xuc xac", "do xuc xac", "roll a dice", "roll dice")):
            val = random.randint(1, 6)
            reply = f"You rolled a {val}!" if lang == "en" else f"Kết quả gieo xúc xắc 6 mặt ra đúng số {val} bạn nhé!"
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "cognitive_random_dice",
                "source": "cognitive_skills_engine",
                "action": {"type": "RANDOM_DECISION", "kind": "dice", "result": val},
            }

        m_rng = re.search(r"(?:random|chon\s+ngau\s+nhien|so\s+ngau\s+nhien).*?(?:tu|from)\s*(-?\d+)\s*(?:den|toi|to|-)\s*(-?\d+)", lower_no)
        if m_rng:
            a, b = int(m_rng.group(1)), int(m_rng.group(2))
            lo, hi = min(a, b), max(a, b)
            if hi - lo <= 1_000_000_000:
                val = random.randint(lo, hi)
                reply = f"Random number between {lo} and {hi}: {val}." if lang == "en" else f"Số ngẫu nhiên từ {lo} đến {hi} mình chọn là: {val}!"
                return {
                    "text": reply,
                    "expression": "HAPPY",
                    "intent": "cognitive_random_number",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "RANDOM_DECISION", "kind": "range", "result": val, "lo": lo, "hi": hi},
                }

        m_pick = re.search(
            r"(?:chọn\s+ngẫu\s+nhiên|chon\s+ngau\s+nhien|chọn\s+giúp\s+(?:tôi|mình|em)|chon\s+giup\s+(?:toi|minh|em)|pick\s+(?:randomly\s+)?(?:between|from))\s*(?:giua|giữa|trong|:)?\s*(.+)",
            user_text,
            re.I,
        )
        if m_pick:
            raw_opts = m_pick.group(1).strip(" ?.!")
            opts = [o.strip(" .,?!") for o in re.split(r"\s*(?:,|/|;|\bhay\b|\bhoặc\b|\bhoac\b|\bor\b)\s*", raw_opts) if o.strip(" .,?!")]
            if len(opts) >= 2:
                chosen = random.choice(opts)
                reply = (
                    f"Out of {', '.join(opts)}, I pick: {chosen}!"
                    if lang == "en" else
                    f"Trong {len(opts)} lựa chọn đó, vũ trụ gọi tên: {chosen}! Chốt kèo này luôn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "cognitive_random_choice",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "RANDOM_DECISION", "kind": "choice", "result": chosen, "options": opts},
                }
        return None

    # ------------------------------------------------------------------
    # 3. Date Arithmetic, Exact Age/Zodiac & Lunar Tet / Holidays (#24, #26)
    # ------------------------------------------------------------------
    @classmethod
    def _try_date_age_holidays(cls, lower_no: str, lang: str, now_dt: datetime) -> dict:
        today = now_dt.date()

        # Exact age & Vietnamese 12-Zodiac ("sinh năm 2004 năm nay bao nhiêu tuổi?")
        m_age = re.search(r"(?:sinh\s+nam|born\s+in)\s*(\d{4}).*?(?:bao\s+nhieu\s+tuoi|may\s+tuoi|how\s+old|tuoi\s+gi|con\s+gi)", lower_no)
        if m_age:
            byear = int(m_age.group(1))
            if 1900 <= byear <= today.year:
                age = today.year - byear
                zodiac = cls.ZODIAC_VI[byear % 12]
                if lang == "en":
                    reply = f"Someone born in {byear} turns {age} in {today.year} (Vietnamese Zodiac: {zodiac})."
                else:
                    reply = f"Người sinh năm {byear} tính đến năm {today.year} là {age} tuổi (tuổi âm {age + 1}), cầm tinh con {zodiac} bạn nhé!"
                return {
                    "text": reply,
                    "expression": "HAPPY",
                    "intent": "cognitive_age_zodiac",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "birth_year": byear, "age": age, "zodiac": zodiac},
                }

        # Days between two explicit dates ("từ 1/1/2026 đến 7/12/2026 là bao nhiêu ngày?")
        m_diff = re.search(r"(?:tu|from)\s*(\d{1,2})[/-](\d{1,2})[/-](\d{4})\s*(?:den|toi|to|-)\s*(\d{1,2})[/-](\d{1,2})[/-](\d{4})", lower_no)
        if m_diff and any(k in lower_no for k in ("bao nhieu ngay", "may ngay", "cach nhau", "how many days", "days between")):
            try:
                d1 = date(int(m_diff.group(3)), int(m_diff.group(2)), int(m_diff.group(1)))
                d2 = date(int(m_diff.group(6)), int(m_diff.group(5)), int(m_diff.group(4)))
                delta = abs((d2 - d1).days)
                weeks, rem_d = divmod(delta, 7)
                if lang == "en":
                    reply = f"There are {delta} days ({weeks} weeks and {rem_d} days) between {d1.strftime('%d/%m/%Y')} and {d2.strftime('%d/%m/%Y')}."
                else:
                    reply = f"Từ ngày {d1.strftime('%d/%m/%Y')} đến ngày {d2.strftime('%d/%m/%Y')} cách nhau đúng {delta} ngày (tức {weeks} tuần lẻ {rem_d} ngày)."
                return {
                    "text": reply,
                    "expression": "HAPPY",
                    "intent": "cognitive_date_diff",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "days": delta, "weeks": weeks},
                }
            except ValueError:
                pass

        # Lunar Tet date lookup & countdowns ("Tết Nguyên Đán 2027 là ngày nào", "còn bao nhiêu ngày đến Noel / Tết")
        if any(k in lower_no for k in ("tet nguyen dan", "tet am lich", "mung 1 tet", "lunar new year")):
            m_yr = re.search(r"\b(202[6-9]|2030)\b", lower_no)
            yr = int(m_yr.group(1)) if m_yr else (today.year if cls.LUNAR_TET_DATES.get(today.year, today) >= today else today.year + 1)
            tet_d = cls.LUNAR_TET_DATES.get(yr)
            if tet_d:
                diff = (tet_d - today).days
                if diff > 0:
                    tail = f" (còn {diff} ngày nữa tính từ hôm nay)" if lang != "en" else f" ({diff} days from today)"
                elif diff == 0:
                    tail = " — chúc mừng năm mới, chính là hôm nay!" if lang != "en" else " — happy Lunar New Year, that's today!"
                else:
                    tail = f" (đã qua {-diff} ngày)" if lang != "en" else f" ({-diff} days ago)"
                reply = (
                    f"Lunar New Year {yr} falls on {tet_d.strftime('%d/%m/%Y')}{tail}."
                    if lang == "en" else
                    f"Mùng 1 Tết Nguyên Đán năm {yr} rơi vào ngày dương lịch {tet_d.day} tháng {tet_d.month} năm {tet_d.year}{tail}."
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "cognitive_lunar_tet",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "tet_year": yr, "date": tet_d.isoformat(), "days_remaining": diff},
                }

        if any(k in lower_no for k in ("con bao nhieu ngay", "bao nhieu ngay nua", "con may ngay", "may ngay nua", "dem nguoc", "days until", "countdown to")):
            holidays = [
                (("noel", "giang sinh", "christmas"), (12, 25), "Lễ Giáng sinh (Noel)"),
                (("tet duong", "nam moi", "new year"), (1, 1), "Tết Dương lịch"),
                (("quoc khanh", "2/9", "2-9"), (9, 2), "Quốc khánh 2/9"),
                (("30/4", "30-4", "giai phong"), (4, 30), "Ngày 30/4"),
                (("valentine", "14/2"), (2, 14), "Lễ Tình nhân 14/2"),
                (("quoc te phu nu", "8/3"), (3, 8), "Quốc tế Phụ nữ 8/3"),
                (("nha giao", "20/11"), (11, 20), "Ngày Nhà giáo Việt Nam 20/11"),
            ]
            for keys, (mo, dy), h_name in holidays:
                if any(k in lower_no for k in keys):
                    target = date(today.year, mo, dy)
                    if target < today:
                        target = date(today.year + 1, mo, dy)
                    diff = (target - today).days
                    reply = (
                        f"There are {diff} days left until {h_name} ({target.strftime('%d/%m/%Y')})."
                        if lang == "en" else
                        f"Tính từ hôm nay còn đúng {diff} ngày nữa là tới {h_name} (ngày {target.day}/{target.month}/{target.year}) bạn nhé!"
                    )
                    return {
                        "text": reply,
                        "expression": "HAPPY",
                        "intent": "cognitive_holiday_countdown",
                        "source": "cognitive_skills_engine",
                        "action": {"type": "INFO_CARD", "holiday": h_name, "days_remaining": diff},
                    }
        return None

    # ------------------------------------------------------------------
    # 4. International Timezone Meeting Converter (#30)
    # ------------------------------------------------------------------
    @classmethod
    def _try_timezone_convert(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("may gio o", "what time in", "la may gio ben", "doi mui gio", "gio viet nam")):
            return None
        m_t = re.search(r"\b(\d{1,2})\s*(?:h|gio|:)\s*(\d{1,2})?\s*(am|pm|sang|chieu|toi)?\b", lower_no)
        if not m_t:
            return None
        hr = int(m_t.group(1))
        mn = int(m_t.group(2)) if m_t.group(2) else 0
        ampm = (m_t.group(3) or "").strip()
        if ampm in ("pm", "chieu", "toi") and 1 <= hr <= 11:
            hr += 12
        elif ampm in ("am", "sang") and hr == 12:
            hr = 0
        if not (0 <= hr <= 23 and 0 <= mn <= 59):
            return None

        # Find source and destination cities in order of appearance
        found = []
        for key in sorted(cls.CITY_TZ_OFFSETS.keys(), key=len, reverse=True):
            pos = lower_no.find(key)
            if pos != -1:
                off, label = cls.CITY_TZ_OFFSETS[key]
                if not any(abs(pos - f[0]) < 4 or f[2] == label for f in found):
                    found.append((pos, off, label))
        found.sort(key=lambda x: x[0])
        if len(found) < 2:
            if len(found) == 1 and found[0][2] != "Việt Nam":
                src_off, src_lbl = 7, "Việt Nam"
                dst_off, dst_lbl = found[0][1], found[0][2]
            else:
                return None
        else:
            src_off, src_lbl = found[0][1], found[0][2]
            dst_off, dst_lbl = found[1][1], found[1][2]

        total_min = int(round((hr * 60 + mn) + (dst_off - src_off) * 60))
        day_shift = 0
        while total_min >= 1440:
            total_min -= 1440
            day_shift += 1
        while total_min < 0:
            total_min += 1440
            day_shift -= 1
        dh, dm = divmod(total_min, 60)
        shift_vi = " ngày hôm sau" if day_shift > 0 else (" ngày hôm trước" if day_shift < 0 else " cùng ngày")
        shift_en = " next day" if day_shift > 0 else (" previous day" if day_shift < 0 else " same day")
        if lang == "en":
            reply = f"{hr:02d}:{mn:02d} in {src_lbl} is {dh:02d}:{dm:02d}{shift_en} in {dst_lbl}."
        else:
            reply = f"{hr:02d}:{mn:02d} giờ {src_lbl} tương ứng với {dh:02d}:{dm:02d}{shift_vi} tại {dst_lbl} bạn nhé!"
        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": "cognitive_timezone_convert",
            "source": "cognitive_skills_engine",
            "action": {"type": "INFO_CARD", "src": src_lbl, "dst": dst_lbl, "result_time": f"{dh:02d}:{dm:02d}"},
        }

    # ------------------------------------------------------------------
    # 5. Financial / Currency Mental Math, Factorial & Compound Interest (#21, #22, #29)
    # ------------------------------------------------------------------
    @classmethod
    def _try_financial_and_advanced_math(cls, lower_no: str, lang: str, session=None) -> dict:
        # 5a. Factorial ("giai thừa của 5", "5!")
        m_fact = re.search(r"(?:giai\s+thua\s+(?:cua\s+)?(\d{1,2})\b|\b(\d{1,2})!)", lower_no)
        if m_fact:
            n = int(m_fact.group(1) or m_fact.group(2))
            if 0 <= n <= 20:
                val = math.factorial(n)
                if session is not None:
                    session.last_math_result = float(val)
                reply = f"{n}! = {val:,}".replace(",", ".") if lang == "en" else f"Giai thừa {n}! bằng {val:,} bạn nhé!".replace(",", ".")
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_factorial",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "result": val},
                }

        # 5b. Compound interest ("gửi 100 triệu lãi 6%/năm sau 3 năm")
        m_ci = re.search(
            r"(\d+(?:[.,]\d+)?)\s*(trieu|tr|ty|k)?\s*.*?lai(?:\s+suat)?\s*(\d+(?:[.,]\d+)?)\s*%.*?(\d+(?:[.,]\d+)?)\s*nam",
            lower_no,
        )
        if m_ci:
            p = float(m_ci.group(1).replace(",", "."))
            unit = (m_ci.group(2) or "").strip()
            mult = 1_000_000.0 if unit in ("trieu", "tr") else (1_000_000_000.0 if unit == "ty" else (1000.0 if unit == "k" else 1.0))
            rate = float(m_ci.group(3).replace(",", ".")) / 100.0
            years = float(m_ci.group(4).replace(",", "."))
            if 0 < p and 0 <= rate <= 1.0 and 0 < years <= 100:
                principal = p * mult
                final_amt = principal * ((1.0 + rate) ** years)
                profit = final_amt - principal
                if session is not None:
                    session.last_math_result = round(final_amt, 2)
                reply = (
                    f"Với vốn gốc {cls._fmt_vnd(principal)}, lãi kép {rate*100:g}%/năm sau {years:g} năm: "
                    f"tổng nhận về khoảng {cls._fmt_vnd(round(final_amt))} (tiền lãi khoảng {cls._fmt_vnd(round(profit))})."
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_compound_interest",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "final_amount": round(final_amt, 2), "profit": round(profit, 2)},
                }

        # 5c. Percentage change ("tăng từ 80 lên 100 là bao nhiêu phần trăm?")
        m_pch = re.search(r"(?:tang|giam|thay\s+doi)\s+tu\s+(\d+(?:[.,]\d+)?)\s*(?:len|xuong|den)\s+(\d+(?:[.,]\d+)?)", lower_no)
        if m_pch and any(k in lower_no for k in ("phan tram", "%")):
            v1 = float(m_pch.group(1).replace(",", "."))
            v2 = float(m_pch.group(2).replace(",", "."))
            if v1 != 0:
                pct = ((v2 - v1) / abs(v1)) * 100.0
                if session is not None:
                    session.last_math_result = round(pct, 2)
                dir_vi = "tăng" if pct >= 0 else "giảm"
                reply = f"Từ {v1:g} đến {v2:g} là {dir_vi} {abs(pct):.2f}% bạn nhé!".replace(".00%", "%")
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_percent_change",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "percent_change": round(pct, 2)},
                }

        # 5d. Discount / tip ("100k giảm giá 20% còn bao nhiêu", "tip 10% cho 450k")
        m_disc = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|nghin|trieu|tr)?\s*(?:giam\s+gia|sale|discount|giam)\s*(\d+(?:[.,]\d+)?)\s*%", lower_no)
        if m_disc:
            base = float(m_disc.group(1).replace(",", "."))
            u = m_disc.group(2) or ""
            mult = 1000.0 if u in ("k", "nghin") else (1_000_000.0 if u in ("trieu", "tr") else 1.0)
            pct = float(m_disc.group(3).replace(",", "."))
            if 0 <= pct <= 100:
                total = base * mult
                saved = total * pct / 100.0
                final_v = total - saved
                if session is not None:
                    session.last_math_result = final_v
                reply = f"{cls._fmt_vnd(total)} giảm {pct:g}% sẽ được bớt {cls._fmt_vnd(saved)}, chỉ còn {cls._fmt_vnd(final_v)} nhé!"
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_discount",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "final_price": final_v, "saved": saved},
                }

        # 5e. Vietnamese k/triệu quick mental arithmetic ("150k + 85k", "2.5 triệu chia 5")
        if re.search(r"\d\s*(?:k|trieu|tr)\b", lower_no) and any(op in lower_no for op in ("+", "-", "*", "/", "cong", "tru", "nhan", "chia")):
            norm_expr = re.sub(r"(\d),(\d)", r"\1.\2", lower_no)
            norm_expr = re.sub(r"(\d+(?:\.\d+)?)\s*k\b", lambda m: str(float(m.group(1)) * 1000), norm_expr)
            norm_expr = re.sub(r"(\d+(?:\.\d+)?)\s*(?:trieu|tr)\b", lambda m: str(float(m.group(1)) * 1_000_000), norm_expr)
            norm_expr = re.sub(r"\bcong\b", "+", norm_expr)
            norm_expr = re.sub(r"\btru\b", "-", norm_expr)
            norm_expr = re.sub(r"\bnhan\b", "*", norm_expr)
            norm_expr = re.sub(r"\bchia(?:\s+cho)?\b", "/", norm_expr)
            m_clean = re.search(r"(\d+(?:\.\d+)?(?:\s*[\+\-\*/]\s*\d+(?:\.\d+)?)+)", norm_expr)
            if m_clean:
                try:
                    import ast, operator
                    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
                    def _ev(node):
                        if isinstance(node, ast.Expression): return _ev(node.body)
                        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return float(node.value)
                        if isinstance(node, ast.BinOp) and type(node.op) in ops: return ops[type(node.op)](_ev(node.left), _ev(node.right))
                        raise ValueError("unsafe")
                    val = _ev(ast.parse(m_clean.group(1), mode="eval"))
                    if math.isfinite(val):
                        if session is not None:
                            session.last_math_result = val
                        reply = f"Kết quả tính nhanh là {cls._fmt_vnd(val)} bạn nhé!"
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "math_vn_currency",
                            "source": "cognitive_skills_engine",
                            "action": {"type": "INFO_CARD", "result": val},
                        }
                except Exception:
                    pass
        return None

    # ------------------------------------------------------------------
    # 5B. Scientific, Engineering, Number-Theory & Statistics Engine (#131-#137)
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_quad_coeffs(expr: str):
        """Parse ax^2 + bx + c = 0 (supports x², x^2, spaces, optional signs, optional = d)."""
        s = str(expr or "").lower().replace("²", "^2").replace("−", "-").replace("–", "-")
        s = re.sub(r"\s+", "", s)
        m_eq = re.search(r"([+\-]?(?:\d*(?:\.\d+)?)?x\^2[+\-0-9\.x]*(?:=[+\-0-9\.x]+)?)", s)
        if not m_eq:
            return None
        eq_str = m_eq.group(1)
        if "=" in eq_str:
            lhs, rhs = eq_str.split("=", 1)
        else:
            lhs, rhs = eq_str, "0"

        def _collect(side: str):
            a_v, b_v, c_v = 0.0, 0.0, 0.0
            tokens = re.findall(r"[+-]?[^+-]+", side)
            for tok in tokens:
                if not tok:
                    continue
                if "x^2" in tok:
                    coef = tok.replace("x^2", "")
                    a_v += 1.0 if coef in ("", "+") else (-1.0 if coef == "-" else float(coef))
                elif "x" in tok:
                    coef = tok.replace("x", "")
                    b_v += 1.0 if coef in ("", "+") else (-1.0 if coef == "-" else float(coef))
                else:
                    c_v += float(tok)
            return a_v, b_v, c_v

        try:
            la, lb, lc = _collect(lhs)
            ra, rb, rc = _collect(rhs)
        except ValueError:
            return None
        a, b, c = la - ra, lb - rb, lc - rc
        if abs(a) < 1e-12:
            return None
        return a, b, c

    @staticmethod
    def _factorize_int(n: int) -> list:
        factors = []
        d = 2
        rem = abs(int(n))
        while d * d <= rem:
            while rem % d == 0:
                factors.append(d)
                rem //= d
            d += 1 if d == 2 else 2
        if rem > 1:
            factors.append(rem)
        return factors

    @classmethod
    def _try_scientific_and_engineering_math(cls, user_text: str, lower_no: str, lang: str, session=None) -> dict:
        # A. Quadratic equation solver ("giải phương trình x^2 - 5x + 6 = 0")
        if ("x^2" in lower_no or "x²" in user_text.lower()) and any(
            k in lower_no for k in ("giai phuong trinh", "phuong trinh", "tim nghiem", "solve", "=")
        ):
            coeffs = cls._parse_quad_coeffs(user_text)
            if coeffs is not None:
                a, b, c = coeffs
                delta = b * b - 4.0 * a * c
                if delta > 1e-12:
                    sq = math.sqrt(delta)
                    x1 = (-b + sq) / (2.0 * a)
                    x2 = (-b - sq) / (2.0 * a)
                    if session is not None:
                        session.last_math_result = round(x1, 6)
                    r1 = f"{x1:g}" if abs(x1 - round(x1)) < 1e-9 else f"{x1:.4f}".rstrip("0").rstrip(".")
                    r2 = f"{x2:g}" if abs(x2 - round(x2)) < 1e-9 else f"{x2:.4f}".rstrip("0").rstrip(".")
                    reply = (
                        f"Quadratic equation ({a:g}x^2 + {b:g}x + {c:g} = 0): discriminant Δ = {delta:g} > 0, two real roots x1 = {r1} and x2 = {r2}."
                        if lang == "en" else
                        f"Phương trình bậc hai ({a:g}x² + {b:g}x + {c:g} = 0) có Δ = {delta:g} > 0, nên có 2 nghiệm thực phân biệt: x₁ = {r1} và x₂ = {r2} bạn nhé!"
                    )
                    roots_out = [round(x1, 6), round(x2, 6)]
                elif abs(delta) <= 1e-12:
                    x0 = -b / (2.0 * a)
                    if session is not None:
                        session.last_math_result = round(x0, 6)
                    r0 = f"{x0:g}" if abs(x0 - round(x0)) < 1e-9 else f"{x0:.4f}".rstrip("0").rstrip(".")
                    reply = (
                        f"Quadratic equation has Δ = 0, giving one double real root x = {r0}."
                        if lang == "en" else
                        f"Phương trình bậc hai có Δ = 0, nên có nghiệm kép duy nhất x₁ = x₂ = {r0} bạn nhé!"
                    )
                    roots_out = [round(x0, 6)]
                else:
                    real_p = -b / (2.0 * a)
                    imag_p = math.sqrt(-delta) / abs(2.0 * a)
                    reply = (
                        f"Quadratic equation has Δ = {delta:g} < 0 (no real roots); complex roots are {real_p:.4g} ± {imag_p:.4g}i."
                        if lang == "en" else
                        f"Phương trình bậc hai có Δ = {delta:g} < 0 nên vô nghiệm thực; hai nghiệm phức là {real_p:.4g} ± {imag_p:.4g}i bạn nhé!"
                    )
                    roots_out = []
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_quadratic",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "a": a, "b": b, "c": c, "delta": round(delta, 6), "roots": roots_out},
                }

        # B. Prime check & prime factorization ("97 có phải số nguyên tố không", "phân tích thừa số nguyên tố 360")
        if any(k in lower_no for k in ("so nguyen to", "thua so nguyen to", "prime number", "is prime", "prime factor")):
            m_n = re.search(r"\b(\d{1,10})\b", lower_no)
            if m_n:
                n_val = int(m_n.group(1))
                if n_val <= 1:
                    reply = f"Số {n_val} không phải là số nguyên tố bạn nhé (số nguyên tố nhỏ nhất là 2)."
                    return {"text": reply, "expression": "SPEAKING", "intent": "math_prime", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "n": n_val, "is_prime": False}}
                factors = cls._factorize_int(n_val)
                is_p = (len(factors) == 1 and factors[0] == n_val)
                if "thua so" in lower_no or "prime factor" in lower_no:
                    from collections import Counter
                    counts = Counter(factors)
                    expr_str = " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(counts.items()))
                    reply = (
                        f"Prime factorization of {n_val}: {n_val} = {expr_str}."
                        if lang == "en" else
                        f"Phân tích thừa số nguyên tố của {n_val}: {n_val} = {expr_str} bạn nhé!"
                    )
                elif is_p:
                    reply = (
                        f"Yes! {n_val} is a prime number."
                        if lang == "en" else
                        f"Đúng rồi! {n_val} là số nguyên tố vì chỉ chia hết cho 1 và chính nó."
                    )
                else:
                    expr_str = " × ".join(str(p) for p in factors)
                    reply = (
                        f"No, {n_val} is composite ({n_val} = {expr_str})."
                        if lang == "en" else
                        f"Không nhé! {n_val} là hợp số, phân tích ra thừa số nguyên tố là {n_val} = {expr_str}."
                    )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_prime",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "n": n_val, "is_prime": is_p, "factors": factors},
                }

        # C. GCD & LCM ("ước chung lớn nhất của 48 và 18", "bội chung nhỏ nhất của 12 và 18")
        is_gcd = any(k in lower_no for k in ("uoc chung lon nhat", "ucln", "gcd"))
        is_lcm = any(k in lower_no for k in ("boi chung nho nhat", "bcnn", "lcm"))
        if is_gcd or is_lcm:
            nums = [int(x) for x in re.findall(r"\b\d{1,9}\b", lower_no)]
            if len(nums) >= 2:
                g_val = nums[0]
                l_val = nums[0]
                for v in nums[1:8]:
                    g_val = math.gcd(g_val, v)
                    l_val = abs(l_val * v) // math.gcd(l_val, v) if (l_val and v) else 0
                nums_s = ", ".join(str(x) for x in nums[:8])
                if is_gcd and is_lcm:
                    reply = f"Với các số ({nums_s}): ƯCLN = {g_val} và BCNN = {l_val} bạn nhé!"
                    res_num = g_val
                elif is_gcd:
                    reply = f"Greatest common divisor of ({nums_s}) is {g_val}." if lang == "en" else f"Ước chung lớn nhất (ƯCLN) của ({nums_s}) là {g_val} bạn nhé!"
                    res_num = g_val
                else:
                    reply = f"Least common multiple of ({nums_s}) is {l_val}." if lang == "en" else f"Bội chung nhỏ nhất (BCNN) của ({nums_s}) là {l_val} bạn nhé!"
                    res_num = l_val
                if session is not None:
                    session.last_math_result = float(res_num)
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_gcd_lcm",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "gcd": g_val, "lcm": l_val},
                }

        # D. Number Base Conversions (binary / hex / octal <-> decimal)
        if any(k in lower_no for k in ("nhi phan", "he 2", "binary", "thap luc phan", "he 16", "hex", "0x", "bat phan", "he 8", "octal")):
            # Hex/Binary -> Decimal
            m_hex = re.search(r"\b0x([0-9a-f]{1,12})\b", lower_no)
            if m_hex and any(k in lower_no for k in ("thap phan", "he 10", "decimal", "sang")):
                val = int(m_hex.group(1), 16)
                if session is not None:
                    session.last_math_result = float(val)
                reply = f"Số thập lục phân 0x{m_hex.group(1).upper()} đổi sang hệ thập phân là {val} (nhị phân: {bin(val)[2:]}) bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "math_base_convert", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "decimal": val}}

            m_bin = re.search(r"\b([01]{3,32})\s*(?:nhi phan|he 2|binary)\s*(?:sang|ra|to)\s*(?:thap phan|he 10|decimal|hex|he 16)", lower_no)
            if m_bin:
                val = int(m_bin.group(1), 2)
                if session is not None:
                    session.last_math_result = float(val)
                reply = f"Số nhị phân {m_bin.group(1)}₂ tương đương {val} ở hệ thập phân (hệ 16: 0x{val:X}) bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "math_base_convert", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "decimal": val, "hex": f"0x{val:X}"}}

            # Decimal -> Binary / Hex / Octal
            m_dec = re.search(r"\b(\d{1,12})\b", lower_no)
            if m_dec and any(k in lower_no for k in ("doi", "chuyen", "sang", "convert", "to")):
                val = int(m_dec.group(1))
                b_str, h_str, o_str = bin(val)[2:], f"0x{val:X}", oct(val)[2:]
                reply = (
                    f"{val} in base conversions -> Binary: {b_str}, Hexadecimal: {h_str}, Octal: {o_str}."
                    if lang == "en" else
                    f"Chuyển đổi số {val}: Nhị phân (hệ 2) = {b_str} | Thập lục phân (hệ 16) = {h_str} | Bát phân (hệ 8) = {o_str} bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_base_convert",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "decimal": val, "binary": b_str, "hex": h_str, "octal": o_str},
                }

        # E. Descriptive Statistics ("trung bình của 7, 8.5, 9, 6.5", "độ lệch chuẩn của 10, 20, 30, 40")
        if any(k in lower_no for k in ("trung binh cua", "trung binh cong cua", "trung vi cua", "do lech chuan cua", "average of", "mean of", "median of", "std dev of")):
            nums = [float(x.replace(",", ".")) for x in re.findall(r"-?\d+(?:\.\d+)?", lower_no)]
            if len(nums) >= 2:
                n = len(nums)
                mean_v = sum(nums) / n
                sorted_n = sorted(nums)
                med_v = sorted_n[n // 2] if n % 2 == 1 else (sorted_n[n // 2 - 1] + sorted_n[n // 2]) / 2.0
                var_v = sum((x - mean_v) ** 2 for x in nums) / n
                std_v = math.sqrt(var_v)
                if session is not None:
                    session.last_math_result = round(mean_v, 4)
                reply = (
                    f"Statistics for {n} numbers: Mean = {mean_v:.4g}, Median = {med_v:.4g}, Min = {min(nums):g}, Max = {max(nums):g}, Population Std Dev = {std_v:.4g}."
                    if lang == "en" else
                    f"Thống kê dãy {n} số: Trung bình cộng = {mean_v:.4g} | Trung vị = {med_v:.4g} | Nhỏ nhất = {min(nums):g} | Lớn nhất = {max(nums):g} | Độ lệch chuẩn = {std_v:.4g} bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "math_statistics",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "count": n, "mean": round(mean_v, 4), "median": round(med_v, 4), "std_dev": round(std_v, 4)},
                }

        # F. Ohm's Law & Electrical Power quick solver ("tính dòng điện khi U = 12V và R = 4 ohm")
        if any(k in lower_no for k in ("dinh luat om", "ohm", "dong dien", "dien ap", "dien tro", "cong suat dien")):
            m_u = re.search(r"\bu\s*=\s*(\d+(?:\.\d+)?)", lower_no)
            m_i = re.search(r"\bi\s*=\s*(\d+(?:\.\d+)?)", lower_no)
            m_r = re.search(r"\br\s*=\s*(\d+(?:\.\d+)?)", lower_no)
            u_v = float(m_u.group(1)) if m_u else None
            i_v = float(m_i.group(1)) if m_i else None
            r_v = float(m_r.group(1)) if m_r else None
            if u_v is not None and r_v is not None and r_v > 0 and i_v is None:
                i_calc = u_v / r_v
                p_calc = u_v * i_calc
                if session is not None:
                    session.last_math_result = round(i_calc, 4)
                reply = f"Theo Định luật Ôm (I = U / R): với U = {u_v:g}V và R = {r_v:g}Ω thì cường độ dòng điện I = {i_calc:.4g}A, công suất tiêu thụ P = {p_calc:.4g}W bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "physics_ohm", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "I": round(i_calc, 4), "P": round(p_calc, 4)}}
            if i_v is not None and r_v is not None and u_v is None:
                u_calc = i_v * r_v
                p_calc = u_calc * i_v
                if session is not None:
                    session.last_math_result = round(u_calc, 4)
                reply = f"Theo Định luật Ôm (U = I × R): với I = {i_v:g}A và R = {r_v:g}Ω thì hiệu điện thế U = {u_calc:.4g}V, công suất P = {p_calc:.4g}W bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "physics_ohm", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "U": round(u_calc, 4), "P": round(p_calc, 4)}}
            if u_v is not None and i_v is not None and i_v > 0 and r_v is None:
                r_calc = u_v / i_v
                p_calc = u_v * i_v
                if session is not None:
                    session.last_math_result = round(p_calc, 4)
                reply = f"Với U = {u_v:g}V và I = {i_v:g}A: công suất điện P = U × I = {p_calc:.4g}W và điện trở tương đương R = U / I = {r_calc:.4g}Ω bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "physics_ohm", "source": "cognitive_skills_engine", "action": {"type": "INFO_CARD", "P": round(p_calc, 4), "R": round(r_calc, 4)}}
        return None

    # ------------------------------------------------------------------
    # 6. Smart Pomodoro Focus Timer (#27)
    # ------------------------------------------------------------------
    @classmethod
    def _try_pomodoro(cls, lower_no: str, lang: str, reminder_manager=None, session_id: str = "default_session", study_tracker=None) -> dict:
        if not any(k in lower_no for k in ("pomodoro", "tap trung 25 phut", "hoc tap trung 25", "bat che do tap trung")):
            return None
        # Do not hijack conceptual/informational questions ("Pomodoro là gì?", "hoạt động thế nào?") into starting a timer
        if any(q in lower_no for q in ("la gi", "hoat dong the nao", "nhu the nao", "what is", "how does", "giai thich")):
            return None
        mins = 25
        m_min = re.search(r"(\d{1,2})\s*phut", lower_no)
        if m_min and 5 <= int(m_min.group(1)) <= 90:
            mins = int(m_min.group(1))
        rem_item = None
        if reminder_manager is not None:
            try:
                now_ts = datetime.now(VN_TZ).timestamp()
                rem_item = reminder_manager.create_reminder(
                    label=f"Phiên Pomodoro tập trung ({mins} phút) — đến giờ nghỉ 5 phút!",
                    trigger_at=now_ts + mins * 60,
                    kind="timer",
                    duration_sec=mins * 60,
                    session_id=session_id,
                    lang=lang,
                    now_ts=now_ts,
                )
            except Exception:
                rem_item = None
        if study_tracker is not None:
            try:
                study_tracker.log_activity("pomodoro", topic=f"Pomodoro {mins}m", minutes=float(mins))
            except Exception:
                pass
        reply = (
            f"Pomodoro focus session started for {mins} minutes! I will alert you when it is time for a 5-minute break."
            if lang == "en" else
            f"Đã bật phiên tập trung Pomodoro {mins} phút! Bạn cứ tập trung làm việc, hết {mins} phút mình sẽ nhắc bạn nghỉ giải lao 5 phút nhé."
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "cognitive_pomodoro",
            "source": "cognitive_skills_engine",
            "action": {"type": "REMINDER_CREATED", "tool": "pomodoro", "minutes": mins, "reminder": rem_item},
        }

    # ------------------------------------------------------------------
    # 7. Multi-Turn Ellipsis & Arithmetic Chaining (#11, #12)
    # ------------------------------------------------------------------
    @classmethod
    def resolve_ellipsis_or_chain(cls, user_text: str, session, target_lang: str = "vi") -> dict:
        if not user_text or session is None:
            return None
        lower_no = strip_accents(user_text.lower().strip())
        lang = (target_lang or "vi")[:2]

        # #12: Arithmetic chaining on session.last_math_result ("cộng thêm 50 nữa", "chia 2 đi", "nhân 3 lên")
        last_num = getattr(session, "last_math_result", None)
        if last_num is not None and isinstance(last_num, (int, float)) and math.isfinite(last_num):
            m_chain = re.match(
                r"^(?:roi\s+|tiep\s+|hay\s+)?(cong(?:\s+them)?|tru(?:\s+di)?|nhan(?:\s+voi)?|chia(?:\s+cho)?|\+|\-|\*|/)\s*(-?\d+(?:[.,]\d+)?)\s*(?:nua|len|di|nhe|nha)?$",
                lower_no,
            )
            if m_chain:
                op_raw = m_chain.group(1)
                rhs = float(m_chain.group(2).replace(",", "."))
                if op_raw.startswith(("cong", "+")):
                    new_v, sym = last_num + rhs, "+"
                elif op_raw.startswith(("tru", "-")):
                    new_v, sym = last_num - rhs, "-"
                elif op_raw.startswith(("nhan", "*")):
                    new_v, sym = last_num * rhs, "×"
                else:
                    if rhs == 0:
                        return {
                            "text": "Không thể chia cho 0 bạn nhé!",
                            "expression": "CONFUSED",
                            "intent": "math_chain_div_zero",
                            "source": "cognitive_skills_engine",
                        }
                    new_v, sym = last_num / rhs, "÷"
                session.last_math_result = new_v
                res_s = int(round(new_v)) if abs(new_v - round(new_v)) < 1e-9 else round(new_v, 4)
                prev_s = int(round(last_num)) if abs(last_num - round(last_num)) < 1e-9 else round(last_num, 4)
                rhs_s = int(round(rhs)) if abs(rhs - round(rhs)) < 1e-9 else rhs
                return {
                    "text": f"Lấy kết quả trước {prev_s} {sym} {rhs_s} bằng {res_s} bạn nhé!",
                    "expression": "PRAISING",
                    "intent": "math_chained",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "INFO_CARD", "prev": prev_s, "result": res_s},
                }

        # #11: Ellipsis follow-ups ("còn ở Tokyo thì sao?", "còn Đà Nẵng?", "còn 7.2 thì sao?")
        m_el = re.match(r"^(?:con|the\s+con|vay\s+con|what\s+about|how\s+about)\s+(?:o\s+|tai\s+|diem\s+|in\s+)?(.+?)(?:\s+thi\s+sao|\s+sao|\s*\?)?$", lower_no)
        if not m_el:
            return None
        subject = m_el.group(1).strip(" ?.!,'\"")
        last_dom = getattr(session, "last_domain", "") or ""
        if not subject or not last_dom:
            return None

        if last_dom == "world_clock":
            from lumi_os.ai.temporal import TemporalDateTimeEngine
            res = TemporalDateTimeEngine.resolve(f"bây giờ ở {subject} là mấy giờ", target_lang=lang)
            if res is not None:
                return res

        if last_dom == "gpa":
            m_num = re.search(r"(\d+(?:[.,]\d+)?)", subject)
            if m_num:
                from lumi_os.ai.utilities import SmartConverterEngine
                sc = float(m_num.group(1).replace(",", "."))
                q = f"điểm {sc} hệ 10 sang hệ 4 là bao nhiêu?" if sc > 4.0 else f"GPA {sc} xếp loại gì?"
                res = SmartConverterEngine.resolve(q, target_lang=lang)
                if res is not None:
                    return res

        if last_dom == "unit_convert":
            m_num = re.search(r"(-?\d+(?:[.,]\d+)?)", subject)
            last_units = getattr(session, "last_convert_units", None)
            if m_num and isinstance(last_units, tuple) and len(last_units) == 2:
                from lumi_os.ai.utilities import SmartConverterEngine
                res = SmartConverterEngine.resolve(f"{m_num.group(1)} {last_units[0]} sang {last_units[1]}", target_lang=lang)
                if res is not None:
                    return res

        if last_dom == "weather":
            from lumi_os.ai.tools import LiveWeatherEngine
            if any(city in subject for city in LiveWeatherEngine.LOCATIONS):
                w = LiveWeatherEngine.fetch_weather(subject, target_lang=lang)
                if w and w.get("status") == "SUCCESS":
                    return {
                        "text": w.get("text") or f"Thời tiết tại {w.get('city', subject)} đã được cập nhật.",
                        "expression": "HAPPY",
                        "intent": "weather_ellipsis",
                        "source": "cognitive_skills_engine",
                        "action": w.get("action") or {"type": "INFO_CARD", "title": f"Thời tiết {w.get('city', subject)}"},
                        "weather_data": w.get("data"),
                    }
        return None

    # ------------------------------------------------------------------
    # 8. Self-Referential Meta-Inspector & Persona Style Switch (#17, #20)
    # ------------------------------------------------------------------
    @classmethod
    def _try_meta_self_and_persona(cls, lower_no: str, lang: str, session=None) -> dict:
        # #20: Explicit persistent persona style switch
        persona_map = [
            (("phong cach hai huoc", "noi hai huoc hon", "vui tinh hon", "ban than di dom"), "witty_friend", "Bạn thân dí dỏm"),
            (("phong cach chuyen gia", "phan tich sau hon", "chuyen sau hon"), "sharp_expert", "Chuyên gia sắc sảo"),
            (("phong cach am ap", "nhe nhang hon", "tam su hon"), "warm_companion", "Đồng hành ấm áp"),
            (("phong cach ngan gon", "noi gon lai", "di thang vao van de"), "concise_direct", "Ngắn gọn dứt khoát"),
            (("phong cach tu nhien", "tu thich ung", "bot may moc"), "adaptive", "Tự thích ứng thông minh"),
        ]
        for cues, p_key, p_label in persona_map:
            if any(c in lower_no for c in cues):
                if session is not None:
                    session.persona_style = p_key
                return {
                    "text": f"Chốt luôn! Mình đã chuyển sang phong cách '{p_label}' cho toàn bộ cuộc trò chuyện này rồi nhé.",
                    "expression": "HAPPY",
                    "intent": "persona_style_switched",
                    "source": "cognitive_skills_engine",
                    "action": {"type": "PERSONA_CHANGED", "persona_style": p_key, "label": p_label},
                }

        # #17: Honest self-inspection of last tool / active AI model
        if any(k in lower_no for k in ("vua dung cong cu gi", "dung cong cu nao", "ban dang dung model ai nao", "model nao vay", "which model are you")):
            import os
            last_act = getattr(session, "last_action", None) if session is not None else None
            last_tool = (last_act.get("tool") or last_act.get("type") or "suy luận trực tiếp") if isinstance(last_act, dict) else "suy luận nội bộ"
            gem_m = os.environ.get("GEMINI_MODEL", "models/gemini-4-hydrogen")
            oai_m = os.environ.get("LLM_MODEL", "gpt-4o-mini")
            reply = (
                f"Mình vừa xử lý bằng phân hệ '{last_tool}'. Hệ thống hiện cấu hình chuỗi mô hình AI linh hoạt (Gemini: {gem_m}, OpenAI/Proxy: {oai_m}) kết hợp các động cơ chuyên biệt cục bộ (Thời gian thực, Toán AST, Quy đổi, Hẹn giờ, Bộ nhớ, 5 ngôn ngữ)."
            )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "meta_self_inspect",
                "source": "cognitive_skills_engine",
                "action": {"type": "INFO_CARD", "last_tool": last_tool},
            }
        return None

    # ------------------------------------------------------------------
    # Unified Dispatcher
    # ------------------------------------------------------------------
    @classmethod
    def can_handle(cls, user_text: str, session=None) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        return cls.execute(user_text, target_lang="vi", session=session, dry_run=True) is not None

    @classmethod
    def execute(cls, user_text: str, target_lang: str = "vi", session=None, reminder_manager=None, now_dt: datetime = None, dry_run: bool = False, study_tracker=None) -> dict:
        if not user_text or not isinstance(user_text, str):
            return None
        lower_no = strip_accents(user_text.lower().strip())
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        now_ref = now_dt or datetime.now(VN_TZ)

        # Order: Meta/Persona -> Ellipsis/Math-Chain -> Pomodoro -> Random -> BMI -> Dates/Holidays -> TZ -> Scientific/Engineering -> Financial Math
        res = cls._try_meta_self_and_persona(lower_no, lang, session=None if dry_run else session)
        if res is not None:
            return res

        if not dry_run:
            res = cls.resolve_ellipsis_or_chain(user_text, session=session, target_lang=lang)
            if res is not None:
                return res
        else:
            # Lightweight check for ellipsis/chain without mutating session
            if session is not None and (
                (getattr(session, "last_math_result", None) is not None and re.match(r"^(?:roi\s+|tiep\s+|hay\s+)?(?:cong|tru|nhan|chia|\+|\-|\*|/)", lower_no))
                or (getattr(session, "last_domain", "") and re.match(r"^(?:con|the\s+con|vay\s+con|what\s+about|how\s+about)\s+", lower_no))
            ):
                return {"dry_run": True}

        res = cls._try_pomodoro(
            lower_no, lang,
            reminder_manager=None if dry_run else reminder_manager,
            session_id=getattr(session, "session_id", "default_session") if session is not None else "default_session",
            study_tracker=None if dry_run else study_tracker,
        )
        if res is not None:
            return res

        res = cls._try_random_helper(user_text, lower_no, lang)
        if res is not None:
            return res

        res = cls._try_bmi(lower_no, lang)
        if res is not None:
            return res

        res = cls._try_date_age_holidays(lower_no, lang, now_ref)
        if res is not None:
            return res

        res = cls._try_timezone_convert(lower_no, lang)
        if res is not None:
            return res

        res = cls._try_scientific_and_engineering_math(user_text, lower_no, lang, session=None if dry_run else session)
        if res is not None:
            return res

        res = cls._try_financial_and_advanced_math(lower_no, lang, session=None if dry_run else session)
        if res is not None:
            return res

        return None

    # ------------------------------------------------------------------
    # Safe Multi-Intent Compound Splitter (#15)
    # ------------------------------------------------------------------
    @classmethod
    def split_compound_intents(cls, user_text: str) -> list:
        """
        Tách an toàn câu ghép 2 hành động độc lập (vd: 'tắt nhạc và cho biết mấy giờ rồi',
        'hẹn giờ 5 phút rồi mở nhạc nhẹ') thành tối đa 2 vế con khi cả 2 vế đều có động từ/ý định rõ ràng.
        """
        if not user_text or len(user_text) > 220:
            return []
        parts = re.split(r"\s+(?:và|va|rồi|roi|xong\s+rồi|xong\s+roi|sau\s+đó|sau\s+do|and\s+then|and)\s+", user_text.strip(), maxsplit=1, flags=re.I)
        if len(parts) != 2:
            return []
        p1, p2 = parts[0].strip(" ,."), parts[1].strip(" ,.")
        if len(p1.split()) < 2 or len(p2.split()) < 2:
            return []
        action_cues = (
            "tat nhac", "dung nhac", "mo nhac", "bat nhac", "mo bai", "nho nhac", "to nhac",
            "hen gio", "dem nguoc", "nhac toi", "may gio", "ngay may", "thu may",
            "ghi nho", "doi ", "tinh ", "pomodoro", "stop music", "set a timer", "what time",
        )
        p1_no, p2_no = strip_accents(p1.lower()), strip_accents(p2.lower())
        if any(c in p1_no for c in action_cues) and any(c in p2_no for c in action_cues):
            return [p1, p2]
        return []
