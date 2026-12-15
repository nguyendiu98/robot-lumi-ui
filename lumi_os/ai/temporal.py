#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Temporal & Calendar Reasoning Engine for Robot LUMI OS v10.0.
Giải quyết chính xác 100% các truy vấn thời gian hiện tại, ngày tương đối
("ngày này tuần sau", "3 ngày nữa", "thứ 6 tuần trước", "2 tiếng nữa"),
tra cứu thứ trong tuần của ngày cụ thể, và đếm ngược/khoảng cách ngày;
đồng thời CHẶN tuyệt đối việc cướp quyền câu hỏi lịch sử/sự kiện/giờ mở cửa.
"""
import calendar
import re
from datetime import datetime, date, timedelta, timezone
from typing import Optional

from lumi_os.ai.language import strip_accents


class TemporalDateTimeEngine:
    """Bộ suy luận Lịch & Thời gian thực chính xác (GMT+7 mặc định)."""

    VN_TZ = timezone(timedelta(hours=7))

    VN_WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    EN_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    ZH_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    KO_WEEKDAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
    JA_WEEKDAYS = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]

    EN_MONTHS = {
        "january": 1, "jan": 1,
        "february": 2, "feb": 2,
        "march": 3, "mar": 3,
        "april": 4, "apr": 4,
        "may": 5,
        "june": 6, "jun": 6,
        "july": 7, "jul": 7,
        "august": 8, "aug": 8,
        "september": 9, "sep": 9, "sept": 9,
        "october": 10, "oct": 10,
        "november": 11, "nov": 11,
        "december": 12, "dec": 12,
    }

    # Thứ tự ưu tiên dài -> ngắn để tránh khớp chồng lấn
    VN_WEEKDAY_PATTERNS = [
        (r"\bchu\s+nhat\b|\bcn\b", 6),
        (r"\bthu\s*(?:hai|2)\b|\bt2\b", 0),
        (r"\bthu\s*(?:ba|3)\b|\bt3\b", 1),
        (r"\bthu\s*(?:tu|bon|4)\b|\bt4\b", 2),
        (r"\bthu\s*(?:nam|5)\b|\bt5\b", 3),
        (r"\bthu\s*(?:sau|6)\b|\bt6\b", 4),
        (r"\bthu\s*(?:bay|7)\b|\bt7\b", 5),
    ]

    EN_WEEKDAY_PATTERNS = [
        (r"\bmonday\b|\bmon\b", 0),
        (r"\btuesday\b|\btue\b|\btues\b", 1),
        (r"\bwednesday\b|\bwed\b", 2),
        (r"\bthursday\b|\bthu\b|\bthur\b|\bthurs\b", 3),
        (r"\bfriday\b|\bfri\b", 4),
        (r"\bsaturday\b|\bsat\b", 5),
        (r"\bsunday\b|\bsun\b", 6),
    ]

    # Từ khóa cơ sở vật chất / giờ mở cửa / lịch học / sự kiện không phải đồng hồ hiện tại
    FACILITY_AND_SCHEDULE_KWS = (
        "mo cua", "dong cua", "thu vien", "canteen", "can tin", "cang tin", "nha an",
        "den may gio", "tu may gio", "hoat dong", "lam viec", "ky tuc xa", "ktx",
        "lich thi", "hoc phi", "khai giang", "tot nghiep", "dang ky", "nop ho so",
        "phong dao tao", "ctsv", "gio hoc", "ca hoc", "tiet hoc", "len lop", "tan hoc",
        "tan lam", "gio ngu", "lich chieu", "chieu phim", "chuyen bay", "tau hoa",
        "xe buyt", "xe bus", "tran dau", "lich thi dau", "lich kinh te", "kinh te",
        "menjin", "门禁", "宿舍", "开门", "关门", "图书馆", "食堂", "自习室",
        "open at", "close at", "opening hours", "closing time", "business hours",
        "dormitory", "library", "cafeteria",
    )

    # Từ khóa câu hỏi kiến thức lịch sử / ngày lễ / tiểu sử / phát hành sản phẩm
    FACTUAL_EVENT_DATE_KWS = (
        "sinh nam", "mat nam", "qua doi", "ra doi", "thanh lap", "doc lap", "giai phong",
        "chien thang", "chien tranh", "khoi nghia", "cach mang", "thong nhat",
        "dien bien phu", "bac ho", "ho chi minh", "nguyen ai quoc", "gia nhap",
        "phat minh", "kham pha", "len mat trang", "ra mat", "phat hanh", "cong bo",
        "khoi chieu", "xay dung", "khanh thanh", "vo dich", "world cup", "olympic",
        "sea games", "euro", "lich su", "quoc khanh", "giang sinh", "noel",
        "tet nguyen dan", "tet am", "tet co truyen", "trung thu", "le tinh nhan",
        "valentine", "quoc te phu nu", "phu nu viet nam", "nha giao", "gio to",
        "hung vuong", "sinh nhat", "ngay le", "ngay nghi", "nghi le",
        "iphone", "samsung", "windows", "android", "game", "phim", "anime",
        "bai hat", "ca khuc", "album", "born", "died", "founded", "released",
        "invented", "discovered", "independence", "christmas", "lunar new year",
        "birthday", "holiday",
    )

    # Múi giờ thế giới (IANA ZoneInfo nếu có tzdata, tự động dự phòng offset chuẩn UTC)
    WORLD_TIMEZONES = [
        (("tokyo", "osaka", "kyoto", "nhat ban", "nhat", "japan"), "Tokyo (Nhật Bản)", "Asia/Tokyo", 9.0),
        (("seoul", "busan", "han quoc", "korea"), "Seoul (Hàn Quốc)", "Asia/Seoul", 9.0),
        (("bac kinh", "thuong hai", "trung quoc", "beijing", "shanghai", "china"), "Bắc Kinh (Trung Quốc)", "Asia/Shanghai", 8.0),
        (("dai loan", "dai bac", "taipei", "taiwan"), "Đài Bắc (Đài Loan)", "Asia/Taipei", 8.0),
        (("hong kong", "hongkong"), "Hồng Kông", "Asia/Hong_Kong", 8.0),
        (("singapore",), "Singapore", "Asia/Singapore", 8.0),
        (("malaysia", "kuala lumpur"), "Kuala Lumpur (Malaysia)", "Asia/Kuala_Lumpur", 8.0),
        (("bangkok", "thai lan", "thailand"), "Bangkok (Thái Lan)", "Asia/Bangkok", 7.0),
        (("an do", "new delhi", "mumbai", "india"), "New Delhi (Ấn Độ)", "Asia/Kolkata", 5.5),
        (("dubai", "uae"), "Dubai (UAE)", "Asia/Dubai", 4.0),
        (("moscow", "matxcova", "nga", "russia"), "Moscow (Nga)", "Europe/Moscow", 3.0),
        (("paris", "phap", "france"), "Paris (Pháp)", "Europe/Paris", 1.0),
        (("berlin", "duc", "germany"), "Berlin (Đức)", "Europe/Berlin", 1.0),
        (("london", "luan don", "nuoc anh", "vuong quoc anh", "uk", "england"), "London (Anh)", "Europe/London", 0.0),
        (("new york", "washington", "bo dong my", "hoa ky", "nuoc my", "my", "usa", "us"), "New York (Mỹ - giờ Miền Đông)", "America/New_York", -5.0),
        (("california", "los angeles", "san francisco", "seattle"), "Los Angeles (Mỹ - giờ Thái Bình Dương)", "America/Los_Angeles", -8.0),
        (("sydney", "melbourne", "uc", "australia"), "Sydney (Úc)", "Australia/Sydney", 11.0),
    ]

    VN_LOCAL_PLACES = (
        "viet nam", "vn", "ha noi", "ho chi minh", "sai gon", "tphcm", "tp hcm",
        "da nang", "hai phong", "can tho", "hue", "da lat", "nha trang", "vietnam",
    )

    # Từ khóa thời tiết (để câu như "thời tiết ngày mai thế nào" chuyển sang LiveWeatherEngine)
    WEATHER_KWS = (
        "thoi tiet", "troi mua", "co mua khong", "troi nang", "nhiet do",
        "du bao thoi tiet", "weather", "rain", "forecast", "天气", "날씨", "天気",
    )

    @staticmethod
    def _parse_number_token(token: str) -> Optional[int]:
        """Chuyển số hoặc chữ số tiếng Việt/Anh thành int (giới hạn 1..3650)."""
        if not token:
            return None
        t = strip_accents(token.strip().lower())
        t = re.sub(r"\s+", " ", t)
        if re.fullmatch(r"\d+", t):
            val = int(t)
            return val if 0 <= val <= 36500 else None

        units = {
            "mot": 1, "one": 1, "a": 1, "an": 1,
            "hai": 2, "two": 2,
            "ba": 3, "three": 3,
            "bon": 4, "tu": 4, "four": 4,
            "nam": 5, "lam": 5, "five": 5,
            "sau": 6, "six": 6,
            "bay": 7, "seven": 7,
            "tam": 8, "eight": 8,
            "chin": 9, "nine": 9,
            "muoi": 10, "ten": 10,
            "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
            "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
            "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        }
        if t in units:
            return units[t]
        m_teen = re.fullmatch(r"muoi\s+(mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin)", t)
        if m_teen:
            return 10 + units[m_teen.group(1)]
        m_tens = re.fullmatch(r"(hai|ba|bon|tu|nam|sau|bay|tam|chin)\s+muoi(?:\s+(mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin))?", t)
        if m_tens:
            tens = units[m_tens.group(1)] * 10
            ones = units[m_tens.group(2)] if m_tens.group(2) else 0
            return tens + ones
        return None

    @staticmethod
    def _add_months(dt: datetime, delta_months: int) -> datetime:
        """Cộng/trừ số tháng dương lịch chuẩn, tự kẹp ngày cuối tháng (vd 31/1 + 1 tháng -> 28/2)."""
        total_months = (dt.year * 12 + (dt.month - 1)) + delta_months
        new_year, month_zero = divmod(total_months, 12)
        new_month = month_zero + 1
        max_day = calendar.monthrange(new_year, new_month)[1]
        new_day = min(dt.day, max_day)
        return dt.replace(year=new_year, month=new_month, day=new_day)

    @classmethod
    def _format_weekday(cls, dt_or_d, lang: str) -> str:
        idx = dt_or_d.weekday()
        mapping = {
            "vi": cls.VN_WEEKDAYS,
            "en": cls.EN_WEEKDAYS,
            "zh": cls.ZH_WEEKDAYS,
            "ko": cls.KO_WEEKDAYS,
            "ja": cls.JA_WEEKDAYS,
        }
        arr = mapping.get((lang or "vi").lower(), cls.VN_WEEKDAYS)
        return arr[idx]

    @classmethod
    def _format_full_date(cls, dt_or_d, lang: str) -> str:
        w = cls._format_weekday(dt_or_d, lang)
        lg = (lang or "vi").lower()
        if lg == "en":
            return f"{w}, {dt_or_d.strftime('%B')} {dt_or_d.day}, {dt_or_d.year}"
        if lg == "zh":
            return f"{dt_or_d.year}年{dt_or_d.month}月{dt_or_d.day}日（{w}）"
        if lg == "ko":
            return f"{dt_or_d.year}년 {dt_or_d.month}월 {dt_or_d.day}일 {w}"
        if lg == "ja":
            return f"{dt_or_d.year}年{dt_or_d.month}月{dt_or_d.day}日（{w}）"
        return f"{w}, ngày {dt_or_d.day} tháng {dt_or_d.month} năm {dt_or_d.year}"

    @classmethod
    def _is_non_clock_question(cls, lower: str, lower_no: str) -> bool:
        """Trả True nếu câu hỏi nói về thời tiết, lịch sử, ngày lễ, hay giờ mở cửa cơ sở."""
        if any(k in lower or k in lower_no for k in cls.WEATHER_KWS):
            return True
        if any(k in lower or k in lower_no for k in cls.FACILITY_AND_SCHEDULE_KWS):
            return True
        # Nếu có câu hỏi về sự kiện/lịch sử/ngày lễ VÀ không phải đếm ngược đến ngày số cụ thể
        if any(k in lower or k in lower_no for k in cls.FACTUAL_EVENT_DATE_KWS):
            has_countdown_numeric = bool(
                re.search(r"\b(?:con\s+(?:bao\s+nhieu|may)\s+ngay|how\s+many\s+days)\b", lower_no)
                and re.search(r"\b\d{1,2}[/-]\d{1,2}\b|\bngay\s+\d{1,2}\s+thang\s+\d{1,2}\b|\b\d{4}-\d{1,2}-\d{1,2}\b", lower_no)
            )
            if not has_countdown_numeric:
                return True
        return False

    @classmethod
    def _extract_explicit_dates(cls, lower_no: str, default_year: int) -> list:
        """
        Trích xuất các ngày cụ thể từ câu hỏi.
        Trả về list dict: {'day': d, 'month': m, 'year': y, 'year_explicit': bool, 'span': (s, e), 'invalid': bool, 'raw': str}
        """
        found = []
        used_spans = []

        def _overlaps(span):
            for a, b in used_spans:
                if not (span[1] <= a or span[0] >= b):
                    return True
            return False

        def _record(d: int, m: int, y: Optional[int], span: tuple, raw: str):
            if _overlaps(span):
                return
            year_explicit = y is not None
            yr = y if y is not None else default_year
            invalid = False
            try:
                date(yr, m, d)
            except ValueError:
                invalid = True
            used_spans.append(span)
            found.append({
                "day": d, "month": m, "year": yr,
                "year_explicit": year_explicit,
                "span": span, "invalid": invalid, "raw": raw,
            })

        # 1. ISO YYYY-MM-DD
        for m in re.finditer(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b", lower_no):
            _record(int(m.group(3)), int(m.group(2)), int(m.group(1)), m.span(), m.group(0))

        # 2. Tiếng Việt: "ngày D tháng M (năm Y)" hoặc "mùng D tháng M (năm Y)"
        for m in re.finditer(
            r"\b(?:ngay|mung|mong)?\s*(\d{1,2})\s+thang\s+(\d{1,2})(?:\s+nam\s+(\d{4}))?\b",
            lower_no,
        ):
            y = int(m.group(3)) if m.group(3) else None
            _record(int(m.group(1)), int(m.group(2)), y, m.span(), m.group(0))

        # 3. DD/MM/YYYY hoặc DD-MM-YYYY hoặc DD/MM (ưu tiên chuẩn Việt Nam DD/MM)
        for m in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?\b", lower_no):
            y = int(m.group(3)) if m.group(3) else None
            _record(int(m.group(1)), int(m.group(2)), y, m.span(), m.group(0))

        # 4. Tiếng Anh: "December 25, 2026" / "25 December 2026"
        month_alt = "|".join(sorted(cls.EN_MONTHS.keys(), key=len, reverse=True))
        for m in re.finditer(
            rf"\b({month_alt})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:[,\s]+(\d{{4}}))?\b",
            lower_no,
        ):
            y = int(m.group(3)) if m.group(3) else None
            _record(int(m.group(2)), cls.EN_MONTHS[m.group(1)], y, m.span(), m.group(0))

        for m in re.finditer(
            rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_alt})(?:[,\s]+(\d{{4}}))?\b",
            lower_no,
        ):
            y = int(m.group(3)) if m.group(3) else None
            _record(int(m.group(1)), cls.EN_MONTHS[m.group(2)], y, m.span(), m.group(0))

        found.sort(key=lambda item: item["span"][0])
        return found

    @classmethod
    def _build_result(cls, text: str, title: str, detail: str, meta: dict) -> dict:
        return {
            "text": text,
            "expression": "PRAISING",
            "intent": "temporal_datetime",
            "action": {
                "type": "INFO_CARD",
                "title": title,
                "detail": detail,
            },
            "temporal_meta": meta,
        }

    @classmethod
    def _try_relative_clock_offset(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý: '2 tiếng nữa là mấy giờ', '30 phút trước là mấy giờ', 'what time in 2 hours'."""
        asks_time = bool(re.search(
            r"\b(?:may\s+gio|gio\s+nao|luc\s+may\s+gio|what\s+time)\b", lower_no
        ))
        if not asks_time:
            return None

        # Kiểm tra nửa tiếng / half an hour
        m_half = re.search(
            r"\b(?:nua\s+(?:tieng|gio)|half\s+(?:an\s+)?hour)\s*(nua|sau|toi|truoc|ago)?\b",
            lower_no,
        )
        if m_half and (m_half.group(1) or "in half" in lower_no):
            direction = -1 if m_half.group(1) in ("truoc", "ago") else 1
            delta = timedelta(minutes=30 * direction)
            label_vi = "30 phút trước" if direction < 0 else "30 phút nữa"
            label_en = "30 minutes ago" if direction < 0 else "in 30 minutes"
        else:
            # Kết hợp giờ + phút: "1 tiếng 30 phút nữa"
            m_combo = re.search(
                r"\b(\d{1,2})\s*(?:tieng|gio|hours?|hrs?)\s*(\d{1,2})\s*(?:phut|minutes?|mins?)\s*(nua|sau|toi|truoc|ago)\b",
                lower_no,
            )
            if m_combo:
                h_val = int(m_combo.group(1))
                min_val = int(m_combo.group(2))
                direction = -1 if m_combo.group(3) in ("truoc", "ago") else 1
                delta = timedelta(hours=h_val * direction, minutes=min_val * direction)
                suffix = "trước" if direction < 0 else "nữa"
                label_vi = f"{h_val} giờ {min_val} phút {suffix}"
                label_en = f"{h_val}h {min_val}m ago" if direction < 0 else f"in {h_val}h {min_val}m"
            else:
                # Tiếng Việt: "2 tiếng nữa", "cách đây 3 giờ", "sau 45 phút nữa"
                num_pat = r"(\d{1,3}|mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|muoi(?:\s+(?:mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin))?)"
                m_vi_after = re.search(
                    rf"\b{num_pat}\s+(tieng|gio|phut)\s+(nua|sau|toi|truoc|cach\s+day)\b",
                    lower_no,
                )
                m_vi_prefix = re.search(
                    rf"\b(sau|cach\s+day)\s+{num_pat}\s+(tieng|gio|phut)\b",
                    lower_no,
                )
                m_en_in = re.search(
                    r"\bin\s+(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|a|an)\s+(hours?|hrs?|minutes?|mins?)\b",
                    lower_no,
                )
                m_en_ago = re.search(
                    r"\b(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|a|an)\s+(hours?|hrs?|minutes?|mins?)\s+ago\b",
                    lower_no,
                )

                val = None
                unit = None
                direction = 1
                if m_vi_after:
                    val = cls._parse_number_token(m_vi_after.group(1))
                    unit = m_vi_after.group(2)
                    direction = -1 if m_vi_after.group(3) in ("truoc", "cach day") else 1
                elif m_vi_prefix:
                    val = cls._parse_number_token(m_vi_prefix.group(2))
                    unit = m_vi_prefix.group(3)
                    direction = -1 if m_vi_prefix.group(1) == "cach day" else 1
                elif m_en_in:
                    val = cls._parse_number_token(m_en_in.group(1))
                    unit = "gio" if m_en_in.group(2).startswith("h") else "phut"
                    direction = 1
                elif m_en_ago:
                    val = cls._parse_number_token(m_en_ago.group(1))
                    unit = "gio" if m_en_ago.group(2).startswith("h") else "phut"
                    direction = -1

                if val is None or val <= 0 or val > 1000:
                    return None
                if unit in ("tieng", "gio"):
                    delta = timedelta(hours=val * direction)
                    u_vi = "tiếng"
                    u_en = "hour" if val == 1 else "hours"
                else:
                    delta = timedelta(minutes=val * direction)
                    u_vi = "phút"
                    u_en = "minute" if val == 1 else "minutes"
                label_vi = f"{val} {u_vi} {'trước' if direction < 0 else 'nữa'}"
                label_en = f"{val} {u_en} ago" if direction < 0 else f"in {val} {u_en}"

        target_dt = now + delta
        day_diff = (target_dt.date() - now.date()).days
        day_note_vi = ""
        day_note_en = ""
        if day_diff != 0:
            day_note_vi = f" ({cls._format_full_date(target_dt, 'vi')})"
            day_note_en = f" ({cls._format_full_date(target_dt, 'en')})"

        lg = (target_lang or "vi").lower()
        if lg == "en":
            txt = (
                f"It is currently {now.strftime('%I:%M %p')}, so {label_en} "
                f"it will be {target_dt.strftime('%I:%M %p')}{day_note_en}."
                if delta.total_seconds() >= 0 else
                f"It is currently {now.strftime('%I:%M %p')}, so {label_en} "
                f"it was {target_dt.strftime('%I:%M %p')}{day_note_en}."
            )
        else:
            verb = "sẽ là" if delta.total_seconds() >= 0 else "là"
            txt = (
                f"Bây giờ là {now.hour} giờ {now.minute:02d} phút, nên {label_vi} "
                f"{verb} {target_dt.hour} giờ {target_dt.minute:02d} phút{day_note_vi} bạn nhé!"
            )

        return cls._build_result(
            text=txt,
            title="Tính toán giờ giấc",
            detail=f"{label_vi.capitalize()}: {target_dt.hour:02d}:{target_dt.minute:02d} ({target_dt.day:02d}/{target_dt.month:02d}/{target_dt.year})",
            meta={
                "kind": "relative_clock",
                "offset_minutes": int(delta.total_seconds() // 60),
                "target_datetime": target_dt.isoformat(),
                "reference_datetime": now.isoformat(),
            },
        )

    @classmethod
    def _try_date_countdown_or_diff(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý đếm ngược / tính khoảng cách ngày giữa 2 mốc ngày."""
        asks_days_diff = bool(re.search(
            r"\b(?:con\s+(?:bao\s+nhieu|may)\s+ngay|bao\s+nhieu\s+ngay\s+(?:nua|tu)|may\s+ngay\s+nua|"
            r"cach\s+nhau\s+(?:bao\s+nhieu|may)\s+ngay|la\s+(?:bao\s+nhieu|may)\s+ngay|"
            r"how\s+many\s+days|days\s+(?:until|left|between|to))\b",
            lower_no,
        ))
        if not asks_days_diff:
            return None

        dates = cls._extract_explicit_dates(lower_no, now.year)
        if not dates:
            return None

        for item in dates:
            if item["invalid"]:
                return cls._build_result(
                    text=f"Ngày {item['day']}/{item['month']}/{item['year']} không tồn tại trên dương lịch, bạn kiểm tra lại giúp mình nhé!",
                    title="Kiểm tra ngày dương lịch",
                    detail=f"Ngày không hợp lệ: {item['raw']}",
                    meta={"kind": "invalid_date", "raw": item["raw"]},
                )

        lg = (target_lang or "vi").lower()
        if len(dates) >= 2:
            d1 = date(dates[0]["year"], dates[0]["month"], dates[0]["day"])
            d2 = date(dates[1]["year"], dates[1]["month"], dates[1]["day"])
            diff = abs((d2 - d1).days)
            if lg == "en":
                txt = f"There are {diff} days between {d1.strftime('%Y-%m-%d')} and {d2.strftime('%Y-%m-%d')}."
            else:
                txt = (
                    f"Từ ngày {d1.day}/{d1.month}/{d1.year} đến ngày {d2.day}/{d2.month}/{d2.year} "
                    f"là {diff} ngày bạn nhé!"
                )
            return cls._build_result(
                text=txt,
                title="Khoảng cách ngày",
                detail=f"{d1.strftime('%d/%m/%Y')} -> {d2.strftime('%d/%m/%Y')}: {diff} ngày",
                meta={"kind": "date_diff", "days": diff, "from_date": d1.isoformat(), "to_date": d2.isoformat()},
            )

        # 1 ngày cụ thể -> tính từ hôm nay
        item = dates[0]
        target_d = date(item["year"], item["month"], item["day"])
        today_d = now.date()
        is_countdown_forward = any(k in lower_no for k in ("con ", "nua", "den ", "toi ", "until", "left"))
        if not item["year_explicit"] and is_countdown_forward and target_d < today_d:
            # Nếu không ghi năm và ngày đó đã qua trong năm nay, tự động lấy năm kế tiếp
            try:
                target_d = date(now.year + 1, item["month"], item["day"])
            except ValueError:
                pass

        diff = (target_d - today_d).days
        target_full_vi = cls._format_full_date(target_d, "vi")
        target_full_en = cls._format_full_date(target_d, "en")

        if diff == 0:
            txt = (
                f"Today is {target_full_en}!"
                if lg == "en" else
                f"Hôm nay chính là {target_full_vi} rồi bạn nhé!"
            )
        elif diff > 0:
            txt = (
                f"There are {diff} days left from today until {target_full_en}."
                if lg == "en" else
                f"Từ hôm nay ({today_d.day}/{today_d.month}/{today_d.year}) đến {target_full_vi} còn {diff} ngày nữa bạn nhé!"
            )
        else:
            past = abs(diff)
            txt = (
                f"{target_full_en} was {past} days ago."
                if lg == "en" else
                f"{target_full_vi} đã qua cách đây {past} ngày rồi bạn nhé!"
            )

        return cls._build_result(
            text=txt,
            title="Đếm ngược ngày",
            detail=f"Hôm nay -> {target_d.strftime('%d/%m/%Y')}: {diff:+d} ngày",
            meta={"kind": "date_countdown", "days": diff, "target_date": target_d.isoformat(), "reference_date": today_d.isoformat()},
        )

    @classmethod
    def _try_explicit_date_weekday(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý: 'ngày 25/12/2026 là thứ mấy', 'what day of the week is 2026-12-25'."""
        asks_wd = bool(re.search(
            r"\b(?:thu\s+may|roi\s+vao\s+thu\s+may|la\s+thu\s+may|what\s+day(?:\s+of\s+the\s+week)?)\b",
            lower_no,
        ))
        if not asks_wd:
            return None

        dates = cls._extract_explicit_dates(lower_no, now.year)
        if not dates:
            return None

        item = dates[0]
        if item["invalid"]:
            return cls._build_result(
                text=f"Ngày {item['day']} tháng {item['month']} năm {item['year']} không tồn tại trên dương lịch, bạn kiểm tra lại giúp mình nhé!",
                title="Kiểm tra ngày dương lịch",
                detail=f"Ngày không hợp lệ: {item['raw']}",
                meta={"kind": "invalid_date", "raw": item["raw"]},
            )

        target_d = date(item["year"], item["month"], item["day"])
        lg = (target_lang or "vi").lower()
        w_vi = cls._format_weekday(target_d, "vi")
        w_en = cls._format_weekday(target_d, "en")
        if lg == "en":
            txt = f"{target_d.strftime('%B')} {target_d.day}, {target_d.year} is a {w_en}."
        elif lg == "zh":
            txt = f"{target_d.year}年{target_d.month}月{target_d.day}日是{cls._format_weekday(target_d, 'zh')}。"
        elif lg == "ko":
            txt = f"{target_d.year}년 {target_d.month}월 {target_d.day}일은 {cls._format_weekday(target_d, 'ko')}입니다."
        elif lg == "ja":
            txt = f"{target_d.year}年{target_d.month}月{target_d.day}日は{cls._format_weekday(target_d, 'ja')}です。"
        else:
            txt = f"Ngày {target_d.day} tháng {target_d.month} năm {target_d.year} rơi vào {w_vi} bạn nhé!"

        return cls._build_result(
            text=txt,
            title="Tra cứu thứ trong tuần",
            detail=f"{target_d.strftime('%d/%m/%Y')} -> {w_vi}",
            meta={
                "kind": "explicit_date_weekday",
                "target_date": target_d.isoformat(),
                "target_weekday": w_vi,
                "reference_date": now.date().isoformat(),
            },
        )

    @classmethod
    def _try_named_weekday_offset(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý: 'thứ 6 tuần sau là ngày bao nhiêu', 'chủ nhật tuần này', 'next Monday'."""
        asks_date = bool(re.search(
            r"\b(?:ngay\s+bao\s+nhieu|ngay\s+may|la\s+ngay|what\s+date|which\s+date|date\s+is|date\s+was)\b",
            lower_no,
        ))
        if not asks_date:
            return None

        target_wd = None
        for pat, wd in cls.VN_WEEKDAY_PATTERNS + cls.EN_WEEKDAY_PATTERNS:
            if re.search(pat, lower_no):
                target_wd = wd
                break
        if target_wd is None:
            return None

        today_d = now.date()
        monday_this_week = today_d - timedelta(days=today_d.weekday())

        # Xác định tuần mục tiêu
        if any(p in lower_no for p in ("tuan sau nua", "tuan toi nua", "2 tuan nua", "hai tuan nua")):
            target_d = monday_this_week + timedelta(days=14 + target_wd)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tuần sau nữa"
            ref_en = f"{cls.EN_WEEKDAYS[target_wd]} in two weeks"
        elif any(p in lower_no for p in ("tuan sau", "tuan toi", "tuan ke tiep", "next week")):
            target_d = monday_this_week + timedelta(days=7 + target_wd)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tuần sau"
            ref_en = f"next {cls.EN_WEEKDAYS[target_wd]}"
        elif any(p in lower_no for p in ("tuan truoc", "tuan roi", "tuan vua roi", "tuan qua", "last week")):
            target_d = monday_this_week - timedelta(days=7) + timedelta(days=target_wd)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tuần trước"
            ref_en = f"last {cls.EN_WEEKDAYS[target_wd]}"
        elif any(p in lower_no for p in ("tuan nay", "this week")):
            target_d = monday_this_week + timedelta(days=target_wd)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tuần này"
            ref_en = f"this {cls.EN_WEEKDAYS[target_wd]}"
        elif re.search(r"\bnext\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)\b", lower_no):
            delta = (target_wd - today_d.weekday()) % 7
            if delta == 0:
                delta = 7
            target_d = today_d + timedelta(days=delta)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tới"
            ref_en = f"next {cls.EN_WEEKDAYS[target_wd]}"
        elif re.search(r"\blast\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)\b", lower_no):
            delta = (today_d.weekday() - target_wd) % 7
            if delta == 0:
                delta = 7
            target_d = today_d - timedelta(days=delta)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} vừa rồi"
            ref_en = f"last {cls.EN_WEEKDAYS[target_wd]}"
        elif any(p in lower_no for p in ("vua roi", "vua qua", "truoc do")):
            delta = (today_d.weekday() - target_wd) % 7
            if delta == 0:
                delta = 7
            target_d = today_d - timedelta(days=delta)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} vừa rồi"
            ref_en = f"last {cls.EN_WEEKDAYS[target_wd]}"
        elif any(p in lower_no for p in ("toi", "sap toi", "nay")):
            if "nay" in lower_no and "toi" not in lower_no:
                target_d = monday_this_week + timedelta(days=target_wd)
                ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tuần này"
                ref_en = f"this {cls.EN_WEEKDAYS[target_wd]}"
            else:
                delta = (target_wd - today_d.weekday()) % 7
                if delta == 0:
                    delta = 7
                target_d = today_d + timedelta(days=delta)
                ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tới"
                ref_en = f"upcoming {cls.EN_WEEKDAYS[target_wd]}"
        else:
            # Mặc định lấy thứ X sắp tới gần nhất (hoặc hôm nay nếu trùng thứ)
            delta = (target_wd - today_d.weekday()) % 7
            target_d = today_d + timedelta(days=delta)
            ref_vi = f"{cls.VN_WEEKDAYS[target_wd]} tới"
            ref_en = f"this {cls.EN_WEEKDAYS[target_wd]}"

        offset_days = (target_d - today_d).days
        lg = (target_lang or "vi").lower()
        if lg == "en":
            verb = "is" if offset_days >= 0 else "was"
            txt = f"Today is {cls._format_full_date(today_d, 'en')}, so {ref_en} {verb} {cls._format_full_date(target_d, 'en')}."
        else:
            verb = "sẽ là" if offset_days > 0 else ("là" if offset_days == 0 else "là")
            txt = (
                f"Hôm nay là {cls._format_weekday(today_d, 'vi')}, ngày {today_d.day}/{today_d.month}/{today_d.year}, "
                f"nên {ref_vi} {verb} {cls._format_full_date(target_d, 'vi')} bạn nhé!"
            )

        return cls._build_result(
            text=txt,
            title="Tính toán ngày theo thứ",
            detail=f"{ref_vi}: {target_d.strftime('%d/%m/%Y')} ({offset_days:+d} ngày)",
            meta={
                "kind": "named_weekday_offset",
                "offset_days": offset_days,
                "target_date": target_d.isoformat(),
                "target_weekday": cls._format_weekday(target_d, "vi"),
                "reference_date": today_d.isoformat(),
            },
        )

    @classmethod
    def _try_relative_date_offset(cls, lower: str, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """
        Xử lý toàn bộ câu hỏi ngày tương đối:
        - 'ngày này tuần sau là ngày bao nhiêu' (+7 ngày)
        - 'ngày mai', 'ngày kia/mốt', 'hôm qua', 'hôm kia'
        - 'N ngày/tuần/tháng/năm nữa/sau/tới/trước/cách đây'
        - 'tháng sau/trước', 'năm sau/ngoái'
        """
        asks_calendar = (
            bool(re.search(
                r"\b(?:ngay\s+bao\s+nhieu|ngay\s+may|thu\s+may|thang\s+may|thang\s+bao\s+nhieu|"
                r"nam\s+bao\s+nhieu|nam\s+nao|la\s+ngay|la\s+thu|la\s+thang|la\s+nam|"
                r"what\s+date|what\s+day|which\s+day|what\s+month|what\s+year)\b",
                lower_no,
            ))
            or any(k in lower for k in ("几号", "哪天", "星期几", "周几", "며칠", "몇 일", "무슨 요일", "何日", "何曜日"))
        )
        if not asks_calendar:
            return None

        target_dt = None
        label_vi = ""
        label_en = ""
        granularity = "date"  # date | month | year

        num_pat = (
            r"(\d{1,4}|mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|"
            r"muoi(?:\s+(?:mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin))?|"
            r"hai\s+muoi(?:\s+(?:mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin))?|"
            r"ba\s+muoi|one|two|three|four|five|six|seven|eight|nine|ten|"
            r"eleven|twelve|fourteen|fifteen|twenty|thirty|a|an)"
        )

        # 1. N ngày/tuần/tháng/năm nữa / sau / tới / trước / cách đây
        m_after = re.search(
            rf"\b{num_pat}\s+(ngay|tuan|thang|nam|days?|weeks?|months?|years?)\s+"
            rf"(nua|sau|toi|ke\s+tiep|truoc|cach\s+day|vua\s+roi|ago|later|from\s+now|from\s+today)\b",
            lower_no,
        )
        m_prefix = re.search(
            rf"\b(sau|cach\s+day|lui\s+lai|tien\s+them|cong\s+them|in)\s+{num_pat}\s+"
            rf"(ngay|tuan|thang|nam|days?|weeks?|months?|years?)\b",
            lower_no,
        )

        if m_after:
            n_val = cls._parse_number_token(m_after.group(1))
            unit_raw = m_after.group(2)
            dir_raw = m_after.group(3)
            direction = -1 if dir_raw in ("truoc", "cach day", "vua roi", "ago") else 1
        elif m_prefix:
            dir_raw = m_prefix.group(1)
            n_val = cls._parse_number_token(m_prefix.group(2))
            unit_raw = m_prefix.group(3)
            direction = -1 if dir_raw in ("cach day", "lui lai") else 1
        else:
            n_val = None
            unit_raw = None
            direction = 1

        if n_val is not None and n_val > 0:
            if unit_raw.startswith(("ngay", "day")):
                if n_val <= 36500:
                    target_dt = now + timedelta(days=n_val * direction)
                    label_vi = f"{n_val} ngày {'trước' if direction < 0 else 'nữa'}"
                    label_en = f"{n_val} day{'s' if n_val != 1 else ''} {'ago' if direction < 0 else 'from today'}"
            elif unit_raw.startswith(("tuan", "week")):
                if n_val <= 5200:
                    target_dt = now + timedelta(days=7 * n_val * direction)
                    label_vi = f"{n_val} tuần {'trước' if direction < 0 else 'nữa'}"
                    label_en = f"{n_val} week{'s' if n_val != 1 else ''} {'ago' if direction < 0 else 'from today'}"
            elif unit_raw.startswith(("thang", "month")):
                if n_val <= 1200:
                    target_dt = cls._add_months(now, n_val * direction)
                    label_vi = f"{n_val} tháng {'trước' if direction < 0 else 'nữa'}"
                    label_en = f"{n_val} month{'s' if n_val != 1 else ''} {'ago' if direction < 0 else 'from today'}"
            elif unit_raw.startswith(("nam", "year")):
                if n_val <= 100:
                    target_dt = cls._add_months(now, 12 * n_val * direction)
                    label_vi = f"{n_val} năm {'trước' if direction < 0 else 'nữa'}"
                    label_en = f"{n_val} year{'s' if n_val != 1 else ''} {'ago' if direction < 0 else 'from today'}"

        # 2. Cụm tuần sau / tuần tới / tuần trước (5 ngôn ngữ VI/EN/ZH/KO/JA — kể cả "ngày này tuần sau")
        if target_dt is None:
            if any(p in lower_no for p in ("tuan sau nua", "tuan toi nua")) or any(k in lower for k in ("下下周", "다다음 주", "다다음주", "再来週")):
                target_dt = now + timedelta(days=14)
                label_vi = "ngày này hai tuần nữa"
                label_en = "two weeks from today"
            elif any(p in lower_no for p in ("ngay nay tuan sau", "hom nay tuan sau", "ngay nay tuan toi", "tuan sau", "tuan toi", "next week")) or any(k in lower for k in ("下周", "下星期", "다음 주", "다음주", "来週")):
                target_dt = now + timedelta(days=7)
                label_vi = "ngày này tuần sau"
                label_en = "this day next week"
            elif any(p in lower_no for p in ("ngay nay tuan truoc", "hom nay tuan truoc", "tuan truoc", "tuan roi", "tuan vua roi", "last week")) or any(k in lower for k in ("上周", "上星期", "지난 주", "지난주", "先週")):
                target_dt = now - timedelta(days=7)
                label_vi = "ngày này tuần trước"
                label_en = "this day last week"

        # 3. Ngày kia / ngày mốt / ngày mai / hôm qua / hôm kia (khử đồng âm có dấu cho mai/mốt/kia)
        if target_dt is None:
            has_day_after_tomorrow = (
                any(p in lower_no for p in ("ngay kia", "ngay mot", "day after tomorrow"))
                or bool(re.search(r"\bmốt\b", lower))
                or any(k in lower for k in ("后天", "모레", "明後日"))
            )
            has_day_before_yesterday = (
                any(p in lower_no for p in ("hom kia", "day before yesterday"))
                or any(k in lower for k in ("前天", "그제", "一昨日"))
            )
            has_tomorrow = (
                any(p in lower_no for p in ("ngay mai", "tomorrow"))
                or (bool(re.search(r"\bmai\b", lower)) and not bool(re.search(r"\b(?:mãi|mái|mại|mải|hoa\s+mai)\b", lower)))
                or any(k in lower for k in ("明天", "내일", "明日"))
            )
            has_yesterday = (
                any(p in lower_no for p in ("hom qua", "ngay hom qua", "yesterday"))
                or any(k in lower for k in ("昨天", "어제", "昨日"))
            )

            if has_day_after_tomorrow:
                target_dt = now + timedelta(days=2)
                label_vi = "ngày kia"
                label_en = "the day after tomorrow"
            elif has_day_before_yesterday:
                target_dt = now - timedelta(days=2)
                label_vi = "hôm kia"
                label_en = "the day before yesterday"
            elif has_tomorrow:
                target_dt = now + timedelta(days=1)
                label_vi = "ngày mai"
                label_en = "tomorrow"
            elif has_yesterday:
                target_dt = now - timedelta(days=1)
                label_vi = "hôm qua"
                label_en = "yesterday"

        # 4. Tháng sau / tháng trước / năm sau / năm ngoái (5 ngôn ngữ VI/EN/ZH/KO/JA)
        if target_dt is None:
            asks_cjk_day = any(k in lower for k in ("几号", "哪天", "며칠", "何日", "今日", "今天", "오늘"))
            if any(p in lower_no for p in ("ngay nay thang sau", "thang sau", "thang toi", "next month")) or any(k in lower for k in ("下个月", "下月", "다음 달", "다음달", "来月")):
                target_dt = cls._add_months(now, 1)
                label_vi = "ngày này tháng sau" if ("ngay" in lower_no or "thu may" in lower_no or asks_cjk_day) else "tháng sau"
                label_en = "this day next month" if ("day" in lower_no or "date" in lower_no or asks_cjk_day) else "next month"
                granularity = "date" if ("ngay" in lower_no or "thu may" in lower_no or "date" in lower_no or "day" in lower_no or asks_cjk_day) else "month"
            elif any(p in lower_no for p in ("ngay nay thang truoc", "thang truoc", "last month")) or any(k in lower for k in ("上个月", "上月", "지난 달", "지난달", "先月")):
                target_dt = cls._add_months(now, -1)
                label_vi = "ngày này tháng trước" if ("ngay" in lower_no or "thu may" in lower_no or asks_cjk_day) else "tháng trước"
                label_en = "this day last month" if ("day" in lower_no or "date" in lower_no or asks_cjk_day) else "last month"
                granularity = "date" if ("ngay" in lower_no or "thu may" in lower_no or "date" in lower_no or "day" in lower_no or asks_cjk_day) else "month"
            elif any(p in lower_no for p in ("ngay nay nam sau", "nam sau", "nam toi", "next year")) or any(k in lower for k in ("明年", "내년", "来年")):
                target_dt = cls._add_months(now, 12)
                label_vi = "ngày này năm sau" if ("ngay" in lower_no or "thu may" in lower_no or asks_cjk_day) else "năm sau"
                label_en = "this day next year" if ("day" in lower_no or "date" in lower_no or asks_cjk_day) else "next year"
                granularity = "date" if ("ngay" in lower_no or "thu may" in lower_no or "date" in lower_no or "day" in lower_no or asks_cjk_day) else "year"
            elif any(p in lower_no for p in ("ngay nay nam ngoai", "ngay nay nam truoc", "nam ngoai", "nam truoc", "last year")) or any(k in lower for k in ("去年", "작년", "昨年")):
                target_dt = cls._add_months(now, -12)
                label_vi = "ngày này năm ngoái" if ("ngay" in lower_no or "thu may" in lower_no or asks_cjk_day) else "năm ngoái"
                label_en = "this day last year" if ("day" in lower_no or "date" in lower_no or asks_cjk_day) else "last year"
                granularity = "date" if ("ngay" in lower_no or "thu may" in lower_no or "date" in lower_no or "day" in lower_no or asks_cjk_day) else "year"

        if target_dt is None:
            return None

        offset_days = (target_dt.date() - now.date()).days
        lg = (target_lang or "vi").lower()

        if granularity == "month":
            if lg == "en":
                txt = f"{label_en.capitalize()} is {target_dt.strftime('%B')} {target_dt.year}."
            else:
                verb = "là" if offset_days <= 0 else "sẽ là"
                txt = f"Hiện tại là tháng {now.month}/{now.year}, nên {label_vi} {verb} tháng {target_dt.month} năm {target_dt.year} bạn nhé!"
            detail = f"{label_vi.capitalize()}: Tháng {target_dt.month}/{target_dt.year}"
        elif granularity == "year":
            if lg == "en":
                txt = f"{label_en.capitalize()} is {target_dt.year}."
            else:
                verb = "là" if offset_days <= 0 else "sẽ là"
                txt = f"Hiện tại là năm {now.year}, nên {label_vi} {verb} năm {target_dt.year} bạn nhé!"
            detail = f"{label_vi.capitalize()}: Năm {target_dt.year}"
        else:
            if lg == "en":
                verb = "will be" if offset_days > 0 else ("is" if offset_days == 0 else "was")
                txt = f"Today is {cls._format_full_date(now, 'en')}, so {label_en} {verb} {cls._format_full_date(target_dt, 'en')}."
            elif lg == "zh":
                txt = f"今天是{cls._format_full_date(now, 'zh')}，所对应目标日期是{cls._format_full_date(target_dt, 'zh')}。"
            elif lg == "ko":
                txt = f"오늘은 {cls._format_full_date(now, 'ko')}이며, 요청하신 날짜는 {cls._format_full_date(target_dt, 'ko')}입니다."
            elif lg == "ja":
                txt = f"今日は{cls._format_full_date(now, 'ja')}なので、該当する日は{cls._format_full_date(target_dt, 'ja')}です。"
            else:
                verb = "sẽ là" if offset_days > 0 else "là"
                txt = (
                    f"Hôm nay là {cls._format_weekday(now, 'vi')}, ngày {now.day}/{now.month}/{now.year}, "
                    f"nên {label_vi} {verb} {cls._format_full_date(target_dt, 'vi')} bạn nhé!"
                )
            detail = f"{label_vi.capitalize()}: {cls._format_weekday(target_dt, 'vi')}, {target_dt.day:02d}/{target_dt.month:02d}/{target_dt.year} ({offset_days:+d} ngày)"

        return cls._build_result(
            text=txt,
            title="Tính toán ngày & thời gian",
            detail=detail,
            meta={
                "kind": "relative_date",
                "offset_days": offset_days,
                "target_date": target_dt.date().isoformat(),
                "target_weekday": cls._format_weekday(target_dt, "vi"),
                "reference_date": now.date().isoformat(),
            },
        )

    @classmethod
    def _try_world_clock(cls, lower: str, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Tính chính xác giờ quốc tế 5 ngôn ngữ khi hỏi 'bây giờ ở Tokyo/Mỹ/London là mấy giờ?' / '东京现在几点' / '도쿄 지금 몇 시' / '東京は今何時'."""
        asks_time = (
            bool(re.search(r"\b(?:may\s+gio|gio\s+nao|gio\s+hien\s+tai|what\s+time|current\s+time|time\s+in)\b", lower_no))
            or any(k in lower for k in ("几点", "现在几点", "몇 시", "何時"))
        )
        if not asks_time:
            return None
        # Nếu đang hỏi giờ tại Việt Nam -> nhường cho _try_current_datetime
        if any(re.search(rf"\b{re.escape(vp)}\b", lower_no) for vp in cls.VN_LOCAL_PLACES):
            return None

        # Khử trường hợp "mỹ" bị nhầm sang "mỹ phẩm", "mỹ thuật", "mỹ nhân"
        if re.search(r"\bmy\s+(?:pham|thuat|nhan|vi|mieu)\b", lower_no):
            return None

        cjk_city_map = [
            (("东京", "東京", "도쿄", "日本", "일본"), "Tokyo (Nhật Bản)", "Asia/Tokyo", 9.0),
            (("首尔", "서울", "ソウル", "韩国", "한국", "韓国"), "Seoul (Hàn Quốc)", "Asia/Seoul", 9.0),
            (("北京", "上海", "베이징", "中国", "중국"), "Bắc Kinh (Trung Quốc)", "Asia/Shanghai", 8.0),
            (("伦敦", "런던", "ロンドン"), "London (Anh)", "Europe/London", 0.0),
            (("纽约", "뉴욕", "ニューヨーク"), "New York (Mỹ - giờ Miền Đông)", "America/New_York", -5.0),
            (("巴黎", "파리", "パリ"), "Paris (Pháp)", "Europe/Paris", 1.0),
            (("悉尼", "시드니", "シドニー"), "Sydney (Úc)", "Australia/Sydney", 11.0),
        ]

        matched_tz = None
        for cjk_keys, label_vi, iana_name, fallback_offset in cjk_city_map:
            if any(ck in lower for ck in cjk_keys):
                matched_tz = (label_vi, iana_name, fallback_offset)
                break
        if not matched_tz:
            for aliases, label_vi, iana_name, fallback_offset in cls.WORLD_TIMEZONES:
                for al in aliases:
                    if re.search(rf"\b{re.escape(al)}\b", lower_no):
                        if len(al) <= 4 and " " not in al:
                            if not re.search(rf"\b(?:o|tai|ben|cua|in|gio)\s+{re.escape(al)}\b", lower_no):
                                continue
                        matched_tz = (label_vi, iana_name, fallback_offset)
                        break
                if matched_tz:
                    break

        if not matched_tz:
            return None

        label_vi, iana_name, fallback_offset = matched_tz
        target_tz = timezone(timedelta(hours=fallback_offset))
        try:
            from zoneinfo import ZoneInfo
            target_tz = ZoneInfo(iana_name)
        except Exception:
            pass

        world_dt = now.astimezone(target_tz)
        offset_sec = world_dt.utcoffset().total_seconds() if world_dt.utcoffset() else fallback_offset * 3600
        off_h = offset_sec / 3600.0
        utc_tag = f"UTC{off_h:+.1f}".replace(".0", "")
        lg = (target_lang or "vi").lower()
        if lg == "en":
            txt = (
                f"In {label_vi}, it is currently {world_dt.strftime('%I:%M %p')} on "
                f"{cls._format_full_date(world_dt, 'en')} ({utc_tag})."
            )
        elif lg == "zh":
            txt = f"{label_vi}现在是{world_dt.hour}点{world_dt.minute:02d}分，{cls._format_full_date(world_dt, 'zh')}（{utc_tag}）。"
        elif lg == "ko":
            txt = f"{label_vi}의 현재 시각은 {world_dt.hour}시 {world_dt.minute:02d}분이며, {cls._format_full_date(world_dt, 'ko')} ({utc_tag})입니다."
        elif lg == "ja":
            txt = f"{label_vi}の現在時刻は{world_dt.hour}時{world_dt.minute:02d}分、{cls._format_full_date(world_dt, 'ja')}（{utc_tag}）です。"
        else:
            txt = (
                f"Bây giờ tại {label_vi} là {world_dt.hour} giờ {world_dt.minute:02d} phút, "
                f"{cls._format_full_date(world_dt, 'vi')} ({utc_tag}) bạn nhé!"
            )
        return cls._build_result(
            text=txt,
            title=f"Giờ quốc tế - {label_vi}",
            detail=f"{label_vi}: {world_dt.hour:02d}:{world_dt.minute:02d} | {world_dt.strftime('%d/%m/%Y')} ({utc_tag})",
            meta={
                "kind": "world_clock",
                "city": label_vi,
                "iana": iana_name,
                "target_datetime": world_dt.isoformat(),
                "reference_datetime": now.isoformat(),
            },
        )

    @classmethod
    def _try_weekend_query(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý 'cuối tuần này / cuối tuần sau / cuối tuần trước là ngày bao nhiêu?'."""
        if not any(p in lower_no for p in ("cuoi tuan", "this weekend", "next weekend", "last weekend")):
            return None
        asks_date = bool(re.search(r"\b(?:ngay\s+bao\s+nhieu|ngay\s+may|la\s+ngay|what\s+date|when\s+is)\b", lower_no))
        if not asks_date:
            return None

        today_d = now.date()
        monday_this_week = today_d - timedelta(days=today_d.weekday())
        if any(p in lower_no for p in ("cuoi tuan sau", "cuoi tuan toi", "next weekend")):
            sat = monday_this_week + timedelta(days=12)
            label_vi, label_en = "cuối tuần sau", "next weekend"
        elif any(p in lower_no for p in ("cuoi tuan truoc", "cuoi tuan roi", "last weekend")):
            sat = monday_this_week - timedelta(days=2)
            label_vi, label_en = "cuối tuần trước", "last weekend"
        else:
            sat = monday_this_week + timedelta(days=5)
            label_vi, label_en = "cuối tuần này", "this weekend"
        sun = sat + timedelta(days=1)

        lg = (target_lang or "vi").lower()
        if lg == "en":
            txt = f"{label_en.capitalize()} is Saturday {sat.strftime('%B')} {sat.day} and Sunday {sun.strftime('%B')} {sun.day}, {sun.year}."
        else:
            txt = (
                f"{label_vi.capitalize()} rơi vào Thứ Bảy ngày {sat.day}/{sat.month}/{sat.year} "
                f"và Chủ Nhật ngày {sun.day}/{sun.month}/{sun.year} bạn nhé!"
            )
        return cls._build_result(
            text=txt,
            title="Lịch cuối tuần",
            detail=f"{label_vi.capitalize()}: T7 {sat.strftime('%d/%m/%Y')} & CN {sun.strftime('%d/%m/%Y')}",
            meta={
                "kind": "weekend_dates",
                "saturday": sat.isoformat(),
                "sunday": sun.isoformat(),
                "reference_date": today_d.isoformat(),
            },
        )

    @classmethod
    def _try_calendar_fact(cls, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý: 'tháng 2 năm 2028 có bao nhiêu ngày?', 'năm 2028 có phải năm nhuận không?'."""
        lg = (target_lang or "vi").lower()

        # 1. Kiểm tra năm nhuận
        if any(p in lower_no for p in ("nam nhuan", "leap year")):
            m_yr = re.search(r"\b(\d{4})\b", lower_no)
            if m_yr:
                yr = int(m_yr.group(1))
            elif any(p in lower_no for p in ("nam sau", "nam toi", "next year")):
                yr = now.year + 1
            elif any(p in lower_no for p in ("nam ngoai", "nam truoc", "last year")):
                yr = now.year - 1
            elif any(p in lower_no for p in ("nam nay", "this year")):
                yr = now.year
            else:
                return None
            if yr < 1 or yr > 9999:
                return None
            is_lp = calendar.isleap(yr)
            days_yr = 366 if is_lp else 365
            if lg == "en":
                txt = f"Yes, {yr} is a leap year with 366 days (February has 29 days)." if is_lp else f"No, {yr} is not a leap year; it has 365 days (February has 28 days)."
            else:
                txt = (
                    f"Đúng rồi, năm {yr} là năm nhuận nên có 366 ngày (tháng 2 có 29 ngày) bạn nhé!"
                    if is_lp else
                    f"Không phải bạn nhé, năm {yr} là năm thường có 365 ngày (tháng 2 có 28 ngày)."
                )
            return cls._build_result(
                text=txt,
                title=f"Kiểm tra năm nhuận {yr}",
                detail=f"Năm {yr}: {'Năm nhuận (366 ngày)' if is_lp else 'Năm thường (365 ngày)'}",
                meta={"kind": "leap_year", "year": yr, "is_leap": is_lp, "days": days_yr},
            )

        # 2. Số ngày trong một tháng cụ thể
        asks_days_in_month = bool(re.search(
            r"\b(?:co\s+(?:bao\s+nhieu|may)\s+ngay|bao\s+nhieu\s+ngay|how\s+many\s+days\s+in)\b",
            lower_no,
        ))
        if asks_days_in_month:
            m_vi = re.search(r"\bthang\s+(\d{1,2})(?:\s+nam\s+(\d{4}))?\b", lower_no)
            m_en = re.search(
                r"\b(" + "|".join(sorted(cls.EN_MONTHS.keys(), key=len, reverse=True)) + r")(?:\s+(\d{4}))?\b",
                lower_no,
            )
            month_num = None
            yr_num = now.year
            if m_vi:
                month_num = int(m_vi.group(1))
                if m_vi.group(2):
                    yr_num = int(m_vi.group(2))
            elif m_en:
                month_num = cls.EN_MONTHS[m_en.group(1)]
                if m_en.group(2):
                    yr_num = int(m_en.group(2))
            elif "thang nay" in lower_no or "this month" in lower_no:
                month_num = now.month
            elif "thang sau" in lower_no or "thang toi" in lower_no or "next month" in lower_no:
                nxt = cls._add_months(now, 1)
                month_num, yr_num = nxt.month, nxt.year
            elif "thang truoc" in lower_no or "last month" in lower_no:
                prv = cls._add_months(now, -1)
                month_num, yr_num = prv.month, prv.year

            if month_num is not None and 1 <= month_num <= 12 and 1 <= yr_num <= 9999:
                days_cnt = calendar.monthrange(yr_num, month_num)[1]
                if lg == "en":
                    m_name = date(yr_num, month_num, 1).strftime("%B")
                    txt = f"{m_name} {yr_num} has {days_cnt} days."
                else:
                    txt = f"Tháng {month_num} năm {yr_num} có {days_cnt} ngày bạn nhé!"
                return cls._build_result(
                    text=txt,
                    title="Số ngày trong tháng",
                    detail=f"Tháng {month_num}/{yr_num}: {days_cnt} ngày",
                    meta={"kind": "days_in_month", "year": yr_num, "month": month_num, "days": days_cnt},
                )

        # 3. Tuần thứ mấy trong năm (ISO Week) & Ngày thứ bao nhiêu trong năm (Day-of-Year)
        if any(p in lower_no for p in ("tuan thu may", "week number", "what week of the year", "which week of the year")):
            iso_yr, iso_wk, iso_wd = now.isocalendar()
            if lg == "en":
                txt = f"Today ({cls._format_full_date(now, 'en')}) is ISO Week {iso_wk} of {iso_yr}."
            else:
                txt = f"Hôm nay ({now.day}/{now.month}/{now.year}) đang là tuần thứ {iso_wk} của năm {iso_yr} (theo chuẩn lịch ISO) bạn nhé!"
            return cls._build_result(
                text=txt,
                title=f"Tuần thứ {iso_wk}/{iso_yr}",
                detail=f"ISO Week {iso_wk} / {iso_yr} (ngày thứ {iso_wd} trong tuần)",
                meta={"kind": "iso_week", "iso_year": iso_yr, "iso_week": iso_wk, "iso_weekday": iso_wd},
            )

        if any(p in lower_no for p in ("ngay thu bao nhieu trong nam", "ngay thu may trong nam", "day of the year", "day of year")):
            doy = now.timetuple().tm_yday
            total_days = 366 if calendar.isleap(now.year) else 365
            rem_days = total_days - doy
            if lg == "en":
                txt = f"Today is day {doy} of {now.year}, with {rem_days} days remaining in the year."
            else:
                txt = f"Hôm nay là ngày thứ {doy}/{total_days} của năm {now.year} (còn {rem_days} ngày nữa là hết năm) bạn nhé!"
            return cls._build_result(
                text=txt,
                title=f"Ngày thứ {doy}/{total_days}",
                detail=f"Đã qua {doy} ngày, còn {rem_days} ngày trong năm {now.year}",
                meta={"kind": "day_of_year", "day_of_year": doy, "total_days": total_days, "remaining_days": rem_days},
            )

        return None

    @classmethod
    def _try_current_datetime(cls, lower: str, lower_no: str, target_lang: str, now: datetime) -> Optional[dict]:
        """Xử lý câu hỏi ngày/thứ/tháng/năm/giờ HIỆN TẠI (chặt chẽ, không bắt nhầm câu hỏi lịch sử hay múi giờ nước ngoài lạ)."""
        # Nếu câu hỏi hỏi giờ ở một địa điểm cụ thể không phải Việt Nam (và chưa khớp WORLD_TIMEZONES) -> trả None để LLM xử lý
        if re.search(r"\b(?:may\s+gio|what\s+time)\b", lower_no):
            m_loc = re.search(r"\b(?:o|tai|ben|in)\s+([a-z]{2,}(?:\s+[a-z]{2,})?)\b", lower_no)
            if m_loc:
                loc_cand = m_loc.group(1).strip()
                non_place_words = {"day", "nha", "truong", "viet nam", "vn", "ha noi", "sai gon", "da nang", "hien tai", "luc nay", "bay gio"}
                if loc_cand not in non_place_words and not any(vp in loc_cand for vp in cls.VN_LOCAL_PLACES):
                    return None
        has_present_anchor = any(a in lower_no or a in lower for a in (
            "hom nay", "bay gio", "hien tai", "hien gio", "luc nay", "gio roi", "gio hien tai",
            "nam nay", "thang nay", "nay ", "today", "now", "current", "right now",
            "今天", "现在", "오늘", "지금", "今日", "今",
        ))
        word_count = len(lower_no.split())

        # Các cụm chắc chắn hỏi thời gian hiện tại (không cần anchor dài)
        strict_clock_phrases = (
            "may gio roi", "bay gio may gio", "bay gio la may gio", "gio hien tai",
            "hom nay ngay bao nhieu", "hom nay la ngay bao nhieu", "hom nay ngay may",
            "hom nay la ngay may", "hom nay thu may", "hom nay la thu may",
            "nay thu may", "nay ngay bao nhieu", "nay ngay may",
            "nam nay nam bao nhieu", "nam nay la nam bao nhieu", "nam nay nam nao",
            "thang nay thang may", "thang nay la thang may",
            "what time is it", "what's the time", "whats the time", "current time",
            "what day is it", "what day is today", "what date is today", "what is today's date",
            "what is the date today", "today's date", "what year is it", "what month is it",
            "今天几号", "今天星期几", "现在几点", "几点了",
            "오늘 며칠", "오늘 무슨 요일", "지금 몇 시", "몇 시예요",
            "今日は何日", "今日は何曜日", "今何時", "何時ですか",
        )
        is_current = any(p in lower_no or p in lower for p in strict_clock_phrases)

        # Các cụm ngắn gọn hỏi ngày/giờ ("ngày bao nhiêu", "thứ mấy rồi", "mấy giờ", "what time", "what day")
        if not is_current:
            short_clock_phrases = (
                "ngay bao nhieu", "ngay may", "thu may", "may gio", "gio roi",
                "what day", "what date", "what time", "几号", "星期几", "며칠", "何日", "何曜日", "几点", "몇 시", "何時",
            )
            if any(p in lower_no or p in lower for p in short_clock_phrases):
                if has_present_anchor or word_count <= 6:
                    # Nếu câu có ngày cụ thể hoặc chứa từ hỏi lịch sử/sự kiện lạ không có anchor hiện tại -> bỏ qua
                    if not cls._extract_explicit_dates(lower_no, now.year):
                        is_current = True

        # Câu hỏi năm/tháng hiện tại chỉ chấp nhận khi có từ neo hiện tại ("năm nay", "hiện tại", "bây giờ")
        if not is_current:
            if any(p in lower_no for p in ("nam bao nhieu", "nam nao", "thang may", "thang bao nhieu")):
                if has_present_anchor:
                    is_current = True

        if not is_current:
            return None

        w_vi = cls._format_weekday(now, "vi")
        w_en = cls._format_weekday(now, "en")
        w_zh = cls._format_weekday(now, "zh")
        w_ko = cls._format_weekday(now, "ko")
        w_ja = cls._format_weekday(now, "ja")

        time_str_vi = (
            f"Hôm nay là {w_vi}, ngày {now.day} tháng {now.month} năm {now.year}. "
            f"Bây giờ là {now.hour} giờ {now.minute:02d} phút (giờ Việt Nam) bạn nhé!"
        )
        time_str_en = (
            f"Today is {w_en}, {now.strftime('%B')} {now.day}, {now.year}. "
            f"The current local time is {now.strftime('%I:%M %p')}."
        )
        time_str_zh = f"今天是{now.year}年{now.month}月{now.day}日，{w_zh}。现在是{now.hour}点{now.minute:02d}分。"
        time_str_ko = f"오늘은 {now.year}년 {now.month}월 {now.day}일 {w_ko}입니다. 지금 시각은 {now.hour}시 {now.minute:02d}분입니다."
        time_str_ja = f"今日は{now.year}年{now.month}月{now.day}日（{w_ja}）です。現在の時刻は{now.hour}時{now.minute:02d}分です。"

        replies = {"vi": time_str_vi, "en": time_str_en, "zh": time_str_zh, "ko": time_str_ko, "ja": time_str_ja}
        lg = (target_lang or "vi").lower()
        return cls._build_result(
            text=replies.get(lg, time_str_vi),
            title="Thời gian thực",
            detail=f"{w_vi}, {now.day:02d}/{now.month:02d}/{now.year} | {now.hour:02d}:{now.minute:02d} (GMT+7)",
            meta={
                "kind": "current_datetime",
                "offset_days": 0,
                "target_date": now.date().isoformat(),
                "target_weekday": w_vi,
                "reference_date": now.date().isoformat(),
            },
        )

    @classmethod
    def resolve(cls, user_text: str, target_lang: str = "vi", now: Optional[datetime] = None) -> Optional[dict]:
        """Giải quyết câu hỏi ngày/giờ/lịch tương đối hoặc hiện tại. Trả None nếu không thuộc phạm vi đồng hồ/lịch."""
        raw = (user_text or "").strip()
        if not raw:
            return None
        lower = raw.lower()
        lower_no = strip_accents(lower)

        if cls._is_non_clock_question(lower, lower_no):
            return None

        ref_now = now if now is not None else datetime.now(cls.VN_TZ)

        # Thứ tự ưu tiên: Giờ quốc tế & Cụ thể & Tương đối TRƯỚC, Hiện tại SAU
        for resolver in (
            lambda: cls._try_world_clock(lower, lower_no, target_lang, ref_now),
            lambda: cls._try_calendar_fact(lower_no, target_lang, ref_now),
            lambda: cls._try_weekend_query(lower_no, target_lang, ref_now),
            lambda: cls._try_relative_clock_offset(lower_no, target_lang, ref_now),
            lambda: cls._try_date_countdown_or_diff(lower_no, target_lang, ref_now),
            lambda: cls._try_explicit_date_weekday(lower_no, target_lang, ref_now),
            lambda: cls._try_named_weekday_offset(lower_no, target_lang, ref_now),
            lambda: cls._try_relative_date_offset(lower, lower_no, target_lang, ref_now),
            lambda: cls._try_current_datetime(lower, lower_no, target_lang, ref_now),
        ):
            res = resolver()
            if res is not None:
                return res
        return None

    @classmethod
    def is_temporal_query(cls, user_text: str, now: Optional[datetime] = None) -> bool:
        """Kiểm tra chặt chẽ xem câu hỏi có được giải quyết chính xác bởi TemporalDateTimeEngine hay không."""
        return cls.resolve(user_text, target_lang="vi", now=now) is not None
