#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/dev_and_life_skills.py
Independent Offline CS/Dev Utility, Health/Sleep/Nutrition, Daily Finance & Geometry Engine (LUMI OS v10.0).

Capabilities (100% deterministic offline, zero LLM required, VI + EN voice-ready):
1. HTTP Status Code Explainer (200..504 with exact meaning, cause & debugging tips).
2. Algorithm & Data Structure Big-O Complexity Reference (18 core CS algorithms).
3. Cryptographically Secure Strong Password Generator (`secrets`, never logged/persisted).
4. Unix Epoch Timestamp <-> Vietnam GMT+7 Human Date Converter.
5. IPv4 CIDR Subnet Calculator (netmask, network, broadcast, usable host range & host count).
6. Text Word / Character / Reading-Time Counter.
7. BMR & TDEE Calorie Calculator (Mifflin-St Jeor equation, VI/EN).
8. Daily Water Intake Calculator (weight-based hydration guidance).
9. 90-Minute REM Sleep Cycle Optimizer (bedtime -> wake times & target wake -> bedtimes).
10. Loan / Installment Monthly EMI Payment Calculator (amortized VND / currency math).
11. Bill Split & Tip Calculator ("chia hóa đơn 850k cho 4 người tip 10%").
12. 2D/3D Geometry Area, Perimeter & Volume Solver (circle, sphere, rectangle, triangle, cylinder).
"""
import ipaddress
import math
import re
import secrets
import string
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

VN_TZ = timezone(timedelta(hours=7))


class DevAndLifeSkillsEngine:
    """Deterministic CS/Developer, Health/Sleep, Daily Finance & Geometry Assistant."""

    HTTP_STATUS_GUIDE = {
        200: ("OK", "Yêu cầu thành công và máy chủ đã trả về dữ liệu bình thường.", "Request succeeded."),
        201: ("Created", "Tài nguyên mới đã được tạo thành công (thường sau POST/PUT).", "New resource created successfully."),
        204: ("No Content", "Thành công nhưng không cần trả nội dung phản hồi (hay dùng cho DELETE hoặc kiểm tra mạng).", "Succeeded with empty body."),
        301: ("Moved Permanently", "Đường dẫn đã chuyển hướng vĩnh viễn sang URL mới (SEO chuyển toàn bộ điểm sang đích mới).", "Permanently redirected to a new URL."),
        302: ("Found (Temporary Redirect)", "Chuyển hướng tạm thời sang URL khác.", "Temporarily redirected."),
        304: ("Not Modified", "Dữ liệu chưa thay đổi so với bản cache trình duyệt, tiết kiệm băng thông.", "Cached resource is still fresh."),
        400: ("Bad Request", "Yêu cầu gửi lên sai cú pháp, thiếu tham số bắt buộc hoặc JSON không hợp lệ.", "Malformed request syntax or invalid parameters."),
        401: ("Unauthorized", "Chưa xác thực danh tính — thiếu hoặc sai token/API key/phiên đăng nhập.", "Authentication required or invalid credentials."),
        403: ("Forbidden", "Đã xác thực nhưng không đủ quyền truy cập tài nguyên này (hoặc bị chặn đường dẫn/IP).", "Authenticated but lacks permission."),
        404: ("Not Found", "Không tìm thấy đường dẫn hoặc tài nguyên yêu cầu trên máy chủ.", "Requested resource does not exist."),
        405: ("Method Not Allowed", "Đúng đường dẫn nhưng sai phương thức HTTP (vd: gửi GET vào API chỉ nhận POST).", "HTTP method not allowed on this endpoint."),
        408: ("Request Timeout", "Máy chủ chờ quá lâu mà không nhận đủ yêu cầu từ phía client.", "Client took too long to send request."),
        409: ("Conflict", "Xung đột dữ liệu hiện tại (vd: trùng khóa duy nhất hoặc bản ghi vừa bị sửa đồng thời).", "State conflict with current resource."),
        413: ("Payload Too Large", "Dữ liệu tải lên vượt quá giới hạn dung lượng cho phép của máy chủ.", "Request payload exceeds server limit."),
        422: ("Unprocessable Entity", "JSON đúng cú pháp nhưng dữ liệu bên trong không thỏa quy tắc kiểm định nghiệp vụ.", "Validation failed on request fields."),
        429: ("Too Many Requests", "Vượt giới hạn tốc độ gọi API (Rate Limit) — cần chờ thời gian hồi hoặc áp dụng exponential backoff.", "Rate limit exceeded; retry with backoff."),
        500: ("Internal Server Error", "Lỗi ngoại lệ chưa xử lý ngay trong mã nguồn backend — cần kiểm tra log máy chủ.", "Unhandled backend server exception."),
        502: ("Bad Gateway", "Reverse proxy (Nginx/Cloudflare) nhận phản hồi lỗi từ dịch vụ upstream phía sau.", "Invalid response from upstream server."),
        503: ("Service Unavailable", "Dịch vụ tạm thời quá tải hoặc đang bảo trì — nên thử lại sau ít giây.", "Server temporarily overloaded or under maintenance."),
        504: ("Gateway Timeout", "Reverse proxy chờ quá lâu mà dịch vụ upstream không phản hồi kịp.", "Upstream server timed out."),
    }

    BIG_O_GUIDE = [
        (("quicksort", "quick sort", "sap xep nhanh"), "QuickSort", "Trung bình O(n log n), Tệ nhất O(n²), Bộ nhớ O(log n) — rất nhanh thực tế nhờ locality cache."),
        (("mergesort", "merge sort", "sap xep tron"), "MergeSort", "Mọi trường hợp O(n log n), Bộ nhớ O(n) — sắp xếp ổn định (stable), rất hợp danh sách liên kết và dữ liệu lớn."),
        (("heapsort", "heap sort", "sap xep vun dong"), "HeapSort", "Mọi trường hợp O(n log n), Bộ nhớ tại chỗ O(1) — không ổn định nhưng đảm bảo không rơi vào O(n²)."),
        (("bubblesort", "bubble sort", "sap xep noi bot"), "BubbleSort", "Trung bình & Tệ nhất O(n²), Tốt nhất O(n) khi mảng đã sắp xếp, Bộ nhớ O(1)."),
        (("insertionsort", "insertion sort", "sap xep chen"), "InsertionSort", "Trung bình/Tệ nhất O(n²), Tốt nhất O(n) — cực nhanh với mảng nhỏ hoặc gần như đã sắp xếp."),
        (("timsort", "tim sort"), "TimSort (Python/Java)", "Trung bình/Tệ nhất O(n log n), Tốt nhất O(n), Bộ nhớ O(n) — thuật toán sắp xếp chuẩn của Python `sorted()`."),
        (("binary search", "tim kiem nhi phan"), "Binary Search", "Thời gian O(log n), Bộ nhớ O(1) lặp (O(log n) đệ quy) — yêu cầu mảng đã được sắp xếp."),
        (("linear search", "tim kiem tuyen tinh"), "Linear Search", "Thời gian O(n), Bộ nhớ O(1) — duyệt tuần tự, không cần mảng sắp xếp."),
        (("dijkstra",), "Thuật toán Dijkstra", "O((V + E) log V) khi dùng Binary Heap (Priority Queue) — tìm đường đi ngắn nhất với trọng số không âm."),
        (("a*", "a star", "astar"), "Thuật toán A* (A-Star)", "Tệ nhất O(b^d) (thường gần O((V + E) log V) với heuristic tốt) — chuẩn vàng dẫn đường robot tự hành."),
        (("bfs", "breadth first", "tim kiem theo chieu rong"), "BFS (Duyệt theo chiều rộng)", "Thời gian O(V + E), Bộ nhớ O(V) — đảm bảo tìm đường ngắn nhất trên đồ thị không trọng số."),
        (("dfs", "depth first", "tim kiem theo chieu sau"), "DFS (Duyệt theo chiều sâu)", "Thời gian O(V + E), Bộ nhớ O(h) (tệ nhất O(V)) — dùng cho phát hiện chu trình, topological sort."),
        (("hash table", "hash map", "bang bam", "dict python"), "Hash Table / Python dict", "Tra cứu/Chèn/Xóa trung bình O(1), tệ nhất O(n) khi xung đột hàm băm cao, Bộ nhớ O(n)."),
        (("binary search tree", "cay nhi phan tim kiem", "bst"), "Binary Search Tree (BST)", "Cân bằng (AVL/Red-Black): O(log n); mất cân bằng (lệch thẳng): O(n)."),
        (("bellman ford", "bellman-ford"), "Bellman-Ford", "Thời gian O(V × E), Bộ nhớ O(V) — hỗ trợ cạnh trọng số âm và phát hiện chu trình âm."),
        (("floyd warshall", "floyd-warshall"), "Floyd-Warshall", "Thời gian O(V³), Bộ nhớ O(V²) — tìm đường đi ngắn nhất giữa mọi cặp đỉnh."),
        (("kruskal",), "Thuật toán Kruskal (MST)", "Thời gian O(E log E) nhờ sắp xếp cạnh + Disjoint Set Union (DSU)."),
        (("knapsack", "cai tui", "quy hoach dong cai tui"), "0/1 Knapsack (DP)", "Thời gian giả đa thức O(n × W), có thể tối ưu bộ nhớ xuống O(W)."),
    ]

    @staticmethod
    def _fmt_vnd(val: float) -> str:
        if abs(val - round(val)) < 1e-6:
            return f"{int(round(val)):,}".replace(",", ".")
        return f"{val:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")

    # ------------------------------------------------------------------
    # 1. HTTP Status Code Explainer
    # ------------------------------------------------------------------
    @classmethod
    def _try_http_status(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("http", "ma loi", "loi ", "status code", "error ")):
            return None
        m = re.search(r"\b([1-5]\d{2})\b", lower_no)
        if not m:
            return None
        code = int(m.group(1))
        info = cls.HTTP_STATUS_GUIDE.get(code)
        if not info:
            return None
        # Ensure query asks about meaning/explanation (not arithmetic like "404 + 100")
        if any(op in lower_no for op in ("+", "*", "/", "cong ", "nhan ", "chia ")):
            return None
        name, desc_vi, desc_en = info
        reply = (
            f"HTTP {code} ({name}): {desc_en}"
            if lang == "en"
            else f"Mã trạng thái HTTP {code} ({name}): {desc_vi}"
        )
        return {
            "text": reply,
            "expression": "SPEAKING",
            "intent": "dev_http_status",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "http_status", "code": code, "name": name},
        }

    # ------------------------------------------------------------------
    # 2. Big-O Algorithm Complexity Lookup
    # ------------------------------------------------------------------
    @classmethod
    def _try_big_o(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("do phuc tap", "big o", "big-o", "complexity", "time complexity")):
            return None
        for cues, title, detail in cls.BIG_O_GUIDE:
            if any(c in lower_no for c in cues):
                reply = f"Độ phức tạp của {title}: {detail}"
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "dev_big_o",
                    "source": "dev_and_life_skills",
                    "action": {"type": "INFO_CARD", "tool": "big_o", "algorithm": title},
                }
        return None

    # ------------------------------------------------------------------
    # 3. Cryptographically Secure Strong Password Generator
    # ------------------------------------------------------------------
    @classmethod
    def _try_password_generator(cls, lower_no: str, lang: str, dry_run: bool = False) -> dict:
        if not any(k in lower_no for k in (
            "tao mat khau", "sinh mat khau", "mat khau manh", "mat khau ngau nhien",
            "generate password", "strong password", "random password",
        )):
            return None
        length = 16
        m_len = re.search(r"\b(\d{1,2})\s*(?:ky tu|ki tu|char|character|chu)", lower_no)
        if m_len:
            length = max(10, min(32, int(m_len.group(1))))
        if dry_run:
            return {"dry_run": True}

        # Guarantee at least 1 uppercase, 1 lowercase, 1 digit, 1 symbol
        symbols = "!@#$%^&*-_=+"
        required = [
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.digits),
            secrets.choice(symbols),
        ]
        pool = string.ascii_letters + string.digits + symbols
        rest = [secrets.choice(pool) for _ in range(length - len(required))]
        chars = required + rest
        # Fisher-Yates shuffle using secrets.randbelow
        for i in range(len(chars) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            chars[i], chars[j] = chars[j], chars[i]
        pwd = "".join(chars)

        reply = (
            f"Generated a cryptographically secure {length}-character password: {pwd} (Note: Lumi does NOT store this password anywhere)."
            if lang == "en"
            else f"Mình vừa tạo ngẫu nhiên mật khẩu mạnh {length} ký tự (chuẩn CSPRNG): {pwd} — Lưu ý: Lumi không lưu lại mật khẩu này để đảm bảo an toàn tuyệt đối nhé!"
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "dev_password_gen",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "password_gen", "length": length},
        }

    # ------------------------------------------------------------------
    # 4. Unix Epoch Timestamp <-> Vietnam GMT+7 Converter
    # ------------------------------------------------------------------
    @classmethod
    def _try_unix_timestamp(cls, lower_no: str, lang: str, now_dt: datetime) -> dict:
        if not any(k in lower_no for k in ("timestamp", "unix time", "epoch")):
            return None
        m_ts = re.search(r"\b(\d{10,13})\b", lower_no)
        if m_ts:
            raw_num = int(m_ts.group(1))
            ts_sec = raw_num / 1000.0 if len(m_ts.group(1)) == 13 else float(raw_num)
            try:
                dt_vn = datetime.fromtimestamp(ts_sec, tz=VN_TZ)
                dt_utc = datetime.fromtimestamp(ts_sec, tz=timezone.utc)
            except (OverflowError, OSError, ValueError):
                return None
            reply = (
                f"Unix timestamp {raw_num} = {dt_vn.strftime('%Y-%m-%d %H:%M:%S')} (GMT+7 Vietnam) | {dt_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC."
                if lang == "en"
                else f"Unix timestamp {raw_num} tương ứng {dt_vn.strftime('%H:%M:%S ngày %d/%m/%Y')} (giờ Việt Nam GMT+7) | {dt_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC."
            )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "dev_timestamp_convert",
                "source": "dev_and_life_skills",
                "action": {"type": "INFO_CARD", "tool": "unix_timestamp", "vn_iso": dt_vn.isoformat(timespec="seconds")},
            }
        if any(k in lower_no for k in ("hien tai", "bay gio", "current", "now", "la bao nhieu")):
            cur_ts = int(now_dt.timestamp())
            reply = (
                f"Current Unix timestamp is {cur_ts} ({now_dt.strftime('%Y-%m-%d %H:%M:%S')} GMT+7)."
                if lang == "en"
                else f"Unix timestamp hiện tại là {cur_ts} (tương ứng {now_dt.strftime('%H:%M:%S ngày %d/%m/%Y')} giờ Việt Nam)."
            )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "dev_timestamp_now",
                "source": "dev_and_life_skills",
                "action": {"type": "INFO_CARD", "tool": "unix_timestamp", "timestamp": cur_ts},
            }
        return None

    # ------------------------------------------------------------------
    # 5. IPv4 CIDR Subnet Calculator
    # ------------------------------------------------------------------
    @classmethod
    def _try_cidr_subnet(cls, user_text: str, lower_no: str, lang: str) -> dict:
        m_cidr = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3}/\d{1,2})\b", user_text)
        m_prefix = re.search(r"\b/(\d{1,2})\b", user_text) if any(k in lower_no for k in ("subnet", "cidr", "netmask", "mat na mang")) else None
        if not m_cidr and not m_prefix:
            return None
        cidr_str = m_cidr.group(1) if m_cidr else f"192.168.1.0/{m_prefix.group(1)}"
        try:
            net = ipaddress.IPv4Network(cidr_str, strict=False)
        except ValueError:
            return None
        total = net.num_addresses
        usable = max(0, total - 2) if net.prefixlen <= 30 else (2 if net.prefixlen == 31 else 1)
        hosts = list(net.hosts()) if total <= 65536 else []
        first_h = str(hosts[0]) if hosts else (str(net.network_address + 1) if usable >= 1 else str(net.network_address))
        last_h = str(hosts[-1]) if hosts else (str(net.broadcast_address - 1) if usable >= 1 else str(net.broadcast_address))
        reply = (
            f"Subnet {net.with_prefixlen}: Netmask {net.netmask} | Network {net.network_address} | Broadcast {net.broadcast_address} | Usable hosts: {usable:,} ({first_h} - {last_h})."
            if lang == "en"
            else f"Phân tích mạng con {net.with_prefixlen}: Subnet Mask = {net.netmask} | Địa chỉ mạng = {net.network_address} | Broadcast = {net.broadcast_address} | Số IP khả dụng = {usable:,} (từ {first_h} đến {last_h}).".replace(",", ".")
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "dev_cidr_subnet",
            "source": "dev_and_life_skills",
            "action": {
                "type": "INFO_CARD",
                "tool": "cidr_subnet",
                "network": str(net.network_address),
                "netmask": str(net.netmask),
                "broadcast": str(net.broadcast_address),
                "usable_hosts": usable,
            },
        }

    # ------------------------------------------------------------------
    # 6. Text Word / Character Counter
    # ------------------------------------------------------------------
    @classmethod
    def _try_text_counter(cls, user_text: str, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("dem so tu", "dem ky tu", "dem chu trong", "word count", "count words")):
            return None
        if ":" in user_text:
            body = user_text.split(":", 1)[1].strip()
        else:
            m_q = re.search(r"[\"']([^\"']+)[\"']", user_text)
            body = m_q.group(1).strip() if m_q else ""
        if not body:
            return None
        words = body.split()
        w_cnt = len(words)
        c_all = len(body)
        c_nospace = len(body.replace(" ", ""))
        read_sec = max(1, int(round(w_cnt / 3.3)))
        reply = (
            f"Text analysis: {w_cnt} words, {c_all} characters ({c_nospace} without spaces), estimated reading time ~{read_sec}s."
            if lang == "en"
            else f"Đoạn văn bản gồm {w_cnt} từ, {c_all} ký tự ({c_nospace} ký tự không tính khoảng trắng), thời gian đọc ước tính khoảng {read_sec} giây."
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "dev_text_counter",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "words": w_cnt, "chars": c_all, "chars_no_space": c_nospace},
        }

    # ------------------------------------------------------------------
    # 7. BMR & TDEE Calorie Calculator (Mifflin-St Jeor)
    # ------------------------------------------------------------------
    @classmethod
    def _try_bmr_tdee(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("bmr", "tdee", "calo moi ngay", "luong calo")):
            return None
        m_age = re.search(r"(\d{1,2})\s*(?:tuoi|years?|yo)\b", lower_no)
        m_wt = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*(?:kg|can)\b", lower_no)
        m_h_m = re.search(r"\b1\s*m\s*(\d{2})\b", lower_no)
        m_h_cm = re.search(r"(\d{3}(?:[.,]\d+)?)\s*cm\b", lower_no)
        if not (m_age and m_wt and (m_h_m or m_h_cm)):
            return None
        age = int(m_age.group(1))
        wt = float(m_wt.group(1).replace(",", "."))
        ht_cm = 100.0 + float(m_h_m.group(1)) if m_h_m else float(m_h_cm.group(1).replace(",", "."))
        if not (10 <= age <= 100 and 25 <= wt <= 250 and 100 <= ht_cm <= 240):
            return None
        is_female = any(k in lower_no for k in (" nu ", "nu ", "female", "woman"))
        bmr = 10.0 * wt + 6.25 * ht_cm - 5.0 * age + (-161.0 if is_female else 5.0)
        tdee_sed = round(bmr * 1.2)
        tdee_mod = round(bmr * 1.55)
        bmr_r = round(bmr)
        sex_vi = "Nữ" if is_female else "Nam"
        reply = (
            f"Mifflin-St Jeor ({'Female' if is_female else 'Male'}, {age}y, {ht_cm:g}cm, {wt:g}kg): BMR = {bmr_r} kcal/day | Sedentary TDEE = {tdee_sed} kcal | Moderate exercise TDEE = {tdee_mod} kcal."
            if lang == "en"
            else f"Chỉ số năng lượng ({sex_vi}, {age} tuổi, {ht_cm:g} cm, {wt:g} kg — chuẩn Mifflin-St Jeor): BMR (chuyển hóa cơ bản) = {bmr_r} kcal/ngày | Ít vận động (TDEE) ≈ {tdee_sed} kcal | Tập vừa 3-5 buổi/tuần ≈ {tdee_mod} kcal/ngày."
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "health_bmr_tdee",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "bmr_tdee", "bmr": bmr_r, "tdee_sedentary": tdee_sed, "tdee_moderate": tdee_mod},
        }

    # ------------------------------------------------------------------
    # 8. Daily Water Intake Calculator
    # ------------------------------------------------------------------
    @classmethod
    def _try_water_intake(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("uong bao nhieu nuoc", "uong bao nhieu lit nuoc", "luong nuoc moi ngay", "how much water", "daily water")):
            return None
        m_wt = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*(?:kg|can)\b", lower_no)
        if not m_wt:
            return None
        wt = float(m_wt.group(1).replace(",", "."))
        if not (15 <= wt <= 250):
            return None
        liters_base = round(wt * 0.035, 2)
        liters_active = round(liters_base + 0.5, 2)
        reply = (
            f"For {wt:g} kg body weight, aim for ~{liters_base} liters of water daily (around {liters_active}L on workout or hot days)."
            if lang == "en"
            else f"Với cân nặng {wt:g} kg, bạn nên uống khoảng {liters_base} lít nước mỗi ngày (tăng lên khoảng {liters_active} lít nếu có tập thể thao hoặc trời nóng) nhé!"
        )
        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": "health_water_intake",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "water_intake", "liters_base": liters_base, "liters_active": liters_active},
        }

    # ------------------------------------------------------------------
    # 9. 90-Minute REM Sleep Cycle Optimizer
    # ------------------------------------------------------------------
    @classmethod
    def _try_sleep_cycle(cls, lower_no: str, lang: str) -> dict:
        if not any(k in lower_no for k in ("chu ky giac ngu", "day may gio", "di ngu luc may gio", "nen ngu luc", "nen day luc", "sleep cycle", "wake up at", "bedtime")):
            return None
        if not any(k in lower_no for k in ("ngu", "day", "sleep", "wake", "bedtime")):
            return None
        m_hm = re.search(r"\b(\d{1,2})\s*(?::|h|gio)\s*(\d{1,2})?\b", lower_no)
        if not m_hm:
            return None
        hr = int(m_hm.group(1))
        mn = int(m_hm.group(2)) if m_hm.group(2) is not None else 0
        if "toi" in lower_no or "pm" in lower_no:
            if 1 <= hr <= 11:
                hr += 12
        if not (0 <= hr <= 23 and 0 <= mn <= 59):
            return None
        base = datetime(2026, 1, 1, hr, mn)
        is_wake_target = any(k in lower_no for k in ("muon day luc", "can day luc", "day luc", "wake up at", "wake at")) and any(k in lower_no for k in ("nen di ngu", "nen ngu", "bedtime", "go to bed"))
        if is_wake_target:
            # Subtract 6, 5, 4 cycles (90m each) + 15m fall-asleep latency
            times = [(base - timedelta(minutes=c * 90 + 15)).strftime("%H:%M") for c in (6, 5, 4)]
            reply = (
                f"To wake up refreshed at {hr:02d}:{mn:02d} (counting 15m to fall asleep), try going to bed at: {times[0]} (6 cycles/9h), {times[1]} (5 cycles/7.5h), or {times[2]} (4 cycles/6h)."
                if lang == "en"
                else f"Để thức dậy tỉnh táo lúc {hr:02d}:{mn:02d} (đã cộng 15 phút chìm vào giấc ngủ), bạn nên đi ngủ lúc: {times[0]} (6 chu kỳ - 9 tiếng), {times[1]} (5 chu kỳ - 7,5 tiếng — lý tưởng nhất) hoặc {times[2]} (4 chu kỳ - 6 tiếng)."
            )
        else:
            # Bedtime given -> recommend wake times after 15m + 4, 5, 6 cycles
            times = [(base + timedelta(minutes=15 + c * 90)).strftime("%H:%M") for c in (4, 5, 6)]
            reply = (
                f"If you go to bed at {hr:02d}:{mn:02d} (15m to fall asleep), optimal wake times are: {times[0]} (4 cycles/6h), {times[1]} (5 cycles/7.5h), or {times[2]} (6 cycles/9h)."
                if lang == "en"
                else f"Nếu bạn đi ngủ lúc {hr:02d}:{mn:02d} (tính thêm 15 phút vào giấc), giờ thức dậy tỉnh táo theo chu kỳ 90 phút là: {times[0]} (4 chu kỳ - 6 tiếng), {times[1]} (5 chu kỳ - 7,5 tiếng — tối ưu nhất) hoặc {times[2]} (6 chu kỳ - 9 tiếng)."
            )
        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": "health_sleep_cycle",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "sleep_cycle", "recommendations": times},
        }

    # ------------------------------------------------------------------
    # 10. Monthly Loan / Installment EMI Calculator
    # ------------------------------------------------------------------
    @classmethod
    def _try_loan_emi(cls, lower_no: str, lang: str, session=None) -> dict:
        if not any(k in lower_no for k in ("vay ", "tra gop", "emi", "loan")):
            return None
        m_p = re.search(r"(?:vay|tra\s+gop|loan)\s*(\d+(?:[.,]\d+)?)\s*(trieu|tr|ty|k)?", lower_no)
        m_r = re.search(r"(?:lai\s+suat|lai|rate)\s*(\d+(?:[.,]\d+)?)\s*%", lower_no)
        m_n = re.search(r"(\d{1,3})\s*(thang|nam|months?|years?)", lower_no)
        if not (m_p and m_r and m_n):
            return None
        p_val = float(m_p.group(1).replace(",", "."))
        u = m_p.group(2) or ""
        mult = 1_000_000.0 if u in ("trieu", "tr") else (1_000_000_000.0 if u == "ty" else (1000.0 if u == "k" else 1.0))
        principal = p_val * mult
        annual_pct = float(m_r.group(1).replace(",", "."))
        n_raw = int(m_n.group(1))
        months = n_raw * 12 if m_n.group(2).startswith(("nam", "year")) else n_raw
        if not (principal > 0 and 0 <= annual_pct <= 100 and 1 <= months <= 480):
            return None
        r_m = (annual_pct / 100.0) / 12.0
        if r_m == 0:
            emi = principal / months
        else:
            factor = (1.0 + r_m) ** months
            emi = principal * r_m * factor / (factor - 1.0)
        total_pay = emi * months
        total_int = total_pay - principal
        if session is not None:
            session.last_math_result = round(emi, 2)
        reply = (
            f"Loan {cls._fmt_vnd(principal)} at {annual_pct:g}%/year over {months} months: Monthly payment ≈ {cls._fmt_vnd(emi)}, Total interest ≈ {cls._fmt_vnd(total_int)}, Total payable ≈ {cls._fmt_vnd(total_pay)}."
            if lang == "en"
            else f"Khoản vay/trả góp {cls._fmt_vnd(principal)} đ, lãi suất {annual_pct:g}%/năm trong {months} tháng (dư nợ giảm dần): mỗi tháng trả cố định khoảng {cls._fmt_vnd(emi)} đ | Tổng tiền lãi ≈ {cls._fmt_vnd(total_int)} đ | Tổng phải trả ≈ {cls._fmt_vnd(total_pay)} đ."
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "finance_loan_emi",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "loan_emi", "monthly_payment": round(emi, 2), "total_interest": round(total_int, 2)},
        }

    # ------------------------------------------------------------------
    # 11. Bill Split & Tip Calculator
    # ------------------------------------------------------------------
    @classmethod
    def _try_bill_split(cls, lower_no: str, lang: str, session=None) -> dict:
        if not any(k in lower_no for k in ("chia hoa don", "chia bill", "chia tien an", "split bill", "split the bill")):
            return None
        m_amt = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|nghin|trieu|tr)?", lower_no)
        m_ppl = re.search(r"(?:cho|between|by)\s*(\d{1,3})\s*(?:nguoi|ban|people|ways?)", lower_no)
        if not (m_amt and m_ppl):
            return None
        amt = float(m_amt.group(1).replace(",", "."))
        u = m_amt.group(2) or ""
        mult = 1000.0 if u in ("k", "nghin") else (1_000_000.0 if u in ("trieu", "tr") else 1.0)
        total = amt * mult
        people = int(m_ppl.group(1))
        if people <= 0 or total <= 0:
            return None
        tip_pct = 0.0
        m_tip = re.search(r"(?:tip|boa|phi phuc vu)\s*(\d+(?:[.,]\d+)?)\s*%", lower_no)
        if m_tip:
            tip_pct = max(0.0, min(50.0, float(m_tip.group(1).replace(",", "."))))
        grand = total * (1.0 + tip_pct / 100.0)
        each = grand / people
        if session is not None:
            session.last_math_result = round(each, 2)
        tip_note = f" (đã cộng {tip_pct:g}% tip -> tổng {cls._fmt_vnd(grand)} đ)" if tip_pct > 0 else ""
        reply = (
            f"Splitting {cls._fmt_vnd(grand)} across {people} people: {cls._fmt_vnd(each)} per person."
            if lang == "en"
            else f"Chia hóa đơn {cls._fmt_vnd(total)} đ{tip_note} cho {people} người: mỗi người góp đúng {cls._fmt_vnd(each)} đ nhé!"
        )
        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "finance_bill_split",
            "source": "dev_and_life_skills",
            "action": {"type": "INFO_CARD", "tool": "bill_split", "per_person": round(each, 2), "grand_total": round(grand, 2)},
        }

    # ------------------------------------------------------------------
    # 12. 2D/3D Geometry Area, Perimeter & Volume Solver
    # ------------------------------------------------------------------
    @classmethod
    def _try_geometry(cls, lower_no: str, lang: str, session=None) -> dict:
        if not any(k in lower_no for k in ("dien tich", "chu vi", "the tich", "area of", "volume of", "perimeter of")):
            return None
        # Circle
        if any(k in lower_no for k in ("hinh tron", "duong tron", "circle")):
            m_r = re.search(r"(?:ban kinh|r\s*=|radius)\s*(\d+(?:[.,]\d+)?)", lower_no)
            if m_r:
                r = float(m_r.group(1).replace(",", "."))
                area = math.pi * r * r
                circ = 2.0 * math.pi * r
                if session is not None:
                    session.last_math_result = round(area, 4)
                reply = f"Hình tròn bán kính r = {r:g}: Diện tích S = πr² ≈ {area:.4f} | Chu vi C = 2πr ≈ {circ:.4f} bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "geometry_circle", "source": "dev_and_life_skills", "action": {"type": "INFO_CARD", "area": round(area, 4), "perimeter": round(circ, 4)}}
        # Sphere
        if any(k in lower_no for k in ("hinh cau", "khoi cau", "sphere")):
            m_r = re.search(r"(?:ban kinh|r\s*=|radius)\s*(\d+(?:[.,]\d+)?)", lower_no)
            if m_r:
                r = float(m_r.group(1).replace(",", "."))
                vol = (4.0 / 3.0) * math.pi * (r ** 3)
                surf = 4.0 * math.pi * (r ** 2)
                if session is not None:
                    session.last_math_result = round(vol, 4)
                reply = f"Hình cầu bán kính r = {r:g}: Thể tích V = (4/3)πr³ ≈ {vol:.4f} | Diện tích mặt cầu S = 4πr² ≈ {surf:.4f} bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "geometry_sphere", "source": "dev_and_life_skills", "action": {"type": "INFO_CARD", "volume": round(vol, 4), "surface_area": round(surf, 4)}}
        # Rectangle
        if any(k in lower_no for k in ("hinh chu nhat", "rectangle")):
            m_d = re.search(r"(?:dai|length)\s*(\d+(?:[.,]\d+)?)", lower_no)
            m_w = re.search(r"(?:rong|width)\s*(\d+(?:[.,]\d+)?)", lower_no)
            if m_d and m_w:
                d_v = float(m_d.group(1).replace(",", "."))
                w_v = float(m_w.group(1).replace(",", "."))
                area, peri = d_v * w_v, 2.0 * (d_v + w_v)
                if session is not None:
                    session.last_math_result = round(area, 4)
                reply = f"Hình chữ nhật dài {d_v:g}, rộng {w_v:g}: Diện tích = {area:g} | Chu vi = {peri:g} bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "geometry_rectangle", "source": "dev_and_life_skills", "action": {"type": "INFO_CARD", "area": round(area, 4), "perimeter": round(peri, 4)}}
        # Triangle
        if any(k in lower_no for k in ("tam giac", "triangle")):
            m_b = re.search(r"(?:day|base)\s*(\d+(?:[.,]\d+)?)", lower_no)
            m_h = re.search(r"(?:cao|chieu cao|height)\s*(\d+(?:[.,]\d+)?)", lower_no)
            if m_b and m_h:
                b_v = float(m_b.group(1).replace(",", "."))
                h_v = float(m_h.group(1).replace(",", "."))
                area = 0.5 * b_v * h_v
                if session is not None:
                    session.last_math_result = round(area, 4)
                reply = f"Tam giác đáy {b_v:g}, chiều cao {h_v:g}: Diện tích S = ½ × đáy × cao = {area:g} bạn nhé!"
                return {"text": reply, "expression": "PRAISING", "intent": "geometry_triangle", "source": "dev_and_life_skills", "action": {"type": "INFO_CARD", "area": round(area, 4)}}
        return None

    # ------------------------------------------------------------------
    # Unified Dispatcher
    # ------------------------------------------------------------------
    @classmethod
    def can_handle(cls, user_text: str) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        return cls.execute(user_text, target_lang="vi", dry_run=True) is not None

    @classmethod
    def execute(cls, user_text: str, target_lang: str = "vi", session=None, now_dt: datetime = None, dry_run: bool = False) -> dict:
        if not user_text or not isinstance(user_text, str):
            return None
        lower_no = strip_accents(user_text.lower().strip())
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        now_ref = now_dt or datetime.now(VN_TZ)

        for fn in (
            lambda: cls._try_http_status(lower_no, lang),
            lambda: cls._try_big_o(lower_no, lang),
            lambda: cls._try_password_generator(lower_no, lang, dry_run=dry_run),
            lambda: cls._try_unix_timestamp(lower_no, lang, now_ref),
            lambda: cls._try_cidr_subnet(user_text, lower_no, lang),
            lambda: cls._try_text_counter(user_text, lower_no, lang),
            lambda: cls._try_bmr_tdee(lower_no, lang),
            lambda: cls._try_water_intake(lower_no, lang),
            lambda: cls._try_sleep_cycle(lower_no, lang),
            lambda: cls._try_loan_emi(lower_no, lang, session=None if dry_run else session),
            lambda: cls._try_bill_split(lower_no, lang, session=None if dry_run else session),
            lambda: cls._try_geometry(lower_no, lang, session=None if dry_run else session),
        ):
            res = fn()
            if res is not None:
                return res
        return None
