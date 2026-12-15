#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/quiz.py
Interactive Voice Study Quiz, 5-Language Vocabulary Flashcard Trainer &
Personalized Daily Briefing Engine for Robot LUMI OS v10.0.
"""
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

VN_TZ = timezone(timedelta(hours=7))


class QuizFlashcardEngine:
    """Stateful multi-turn Voice Quiz & 5-Language Vocabulary Flashcards."""

    QUESTION_BANK = {
        "cntt": {
            "name_vi": "CNTT, AI & Robotics",
            "name_en": "Computer Science, AI & Robotics",
            "questions": [
                {
                    "q": "Trong mạng máy tính, giao thức nào chịu trách nhiệm truyền tải web có mã hóa bảo mật?",
                    "options": ["A. HTTP", "B. HTTPS", "C. FTP", "D. SMTP"],
                    "answer": "B",
                    "hint": "Nó thêm chữ S (Secure) với lớp mã hóa TLS/SSL.",
                    "explain": "HTTPS (Hypertext Transfer Protocol Secure) mã hóa dữ liệu truyền giữa trình duyệt và máy chủ bằng TLS/SSL.",
                },
                {
                    "q": "Trong ROS 2, cơ chế giao tiếp bất đồng bộ theo mô hình publish-subscribe gọi là gì?",
                    "options": ["A. Service", "B. Action", "C. Topic", "D. Parameter"],
                    "answer": "C",
                    "hint": "Cảm biến LiDAR hay vận tốc /cmd_vel đều phát qua kênh này.",
                    "explain": "ROS 2 Topic truyền luồng dữ liệu liên tục theo mô hình nhiều publisher và nhiều subscriber.",
                },
                {
                    "q": "Độ phức tạp thời gian trung bình của thuật toán tìm kiếm nhị phân (Binary Search) là bao nhiêu?",
                    "options": ["A. O(1)", "B. O(log n)", "C. O(n)", "D. O(n^2)"],
                    "answer": "B",
                    "hint": "Mỗi bước so sánh đều chia đôi không gian tìm kiếm.",
                    "explain": "Binary Search giảm một nửa phạm vi sau mỗi bước nên đạt độ phức tạp O(log n).",
                },
                {
                    "q": "Trong SQLite, chế độ nhật ký nào cho phép nhiều luồng đọc song song với một luồng ghi mà không khóa cứng?",
                    "options": ["A. DELETE", "B. MEMORY", "C. WAL", "D. OFF"],
                    "answer": "C",
                    "hint": "Viết tắt của Write-Ahead Logging.",
                    "explain": "WAL (Write-Ahead Logging) cải thiện rõ rệt khả năng đồng thời và độ bền dữ liệu trên hệ thống nhúng.",
                },
            ],
        },
        "khoa_hoc": {
            "name_vi": "Khoa học Tự nhiên",
            "name_en": "Natural Science",
            "questions": [
                {
                    "q": "Hành tinh nào lớn nhất trong Hệ Mặt Trời của chúng ta?",
                    "options": ["A. Sao Thổ", "B. Sao Mộc", "C. Sao Hỏa", "D. Trái Đất"],
                    "answer": "B",
                    "hint": "Nó nổi tiếng với Vết Đỏ Lớn (Great Red Spot).",
                    "explain": "Sao Mộc (Jupiter) có khối lượng lớn hơn tổng khối lượng tất cả các hành tinh còn lại cộng lại.",
                },
                {
                    "q": "Ở áp suất tiêu chuẩn 1 atm, nước tinh khiết sôi ở bao nhiêu độ F (Fahrenheit)?",
                    "options": ["A. 100 độ F", "B. 180 độ F", "C. 212 độ F", "D. 273 độ F"],
                    "answer": "C",
                    "hint": "Công thức đổi là F = C x 9/5 + 32 với C = 100.",
                    "explain": "100 độ C tương đương đúng 212 độ F theo công thức 100 x 1.8 + 32 = 212.",
                },
                {
                    "q": "Nguyên tố hóa học nào có ký hiệu là Au trong bảng tuần hoàn?",
                    "options": ["A. Bạc", "B. Nhôm", "C. Đồng", "D. Vàng"],
                    "answer": "D",
                    "hint": "Bắt nguồn từ tiếng Latinh 'Aurum'.",
                    "explain": "Au là ký hiệu hóa học của Vàng (Aurum), kim loại quý có số hiệu nguyên tử 79.",
                },
            ],
        },
        "dia_ly": {
            "name_vi": "Địa lý & Văn hóa Việt Nam",
            "name_en": "Vietnam Geography & Culture",
            "questions": [
                {
                    "q": "Đỉnh núi nào được mệnh danh là Nóc nhà Đông Dương với độ cao 3.143 mét?",
                    "options": ["A. Fansipan", "B. Ngọc Linh", "C. Langbiang", "D. Ba Vì"],
                    "answer": "A",
                    "hint": "Nằm trên dãy Hoàng Liên Sơn ở Lào Cai.",
                    "explain": "Đỉnh Fansipan thuộc dãy Hoàng Liên Sơn là đỉnh núi cao nhất Việt Nam và cả bán đảo Đông Dương.",
                },
                {
                    "q": "Thủ đô của Nhật Bản hiện nay là thành phố nào?",
                    "options": ["A. Kyoto", "B. Osaka", "C. Tokyo", "D. Yokohama"],
                    "answer": "C",
                    "hint": "Đây cũng là vùng đô thị đông dân bậc nhất thế giới.",
                    "explain": "Tokyo trở thành thủ đô của Nhật Bản từ năm 1868 (trước đó có tên là Edo).",
                },
                {
                    "q": "Vịnh Hạ Long — Di sản Thiên nhiên Thế giới — thuộc tỉnh nào của Việt Nam?",
                    "options": ["A. Hải Phòng", "B. Quảng Ninh", "C. Ninh Bình", "D. Thanh Hóa"],
                    "answer": "B",
                    "hint": "Tỉnh vùng Đông Bắc giáp biển và có thành phố Hạ Long.",
                    "explain": "Vịnh Hạ Long nằm ở tỉnh Quảng Ninh, nổi tiếng với gần 2.000 hòn đảo đá vôi kỳ vĩ.",
                },
            ],
        },
        "tieng_anh": {
            "name_vi": "Từ vựng Tiếng Anh (Flashcards)",
            "name_en": "English Vocabulary Flashcards",
            "questions": [
                {
                    "q": "Từ tiếng Anh 'Resilient' có nghĩa tiếng Việt gần nhất là gì?",
                    "options": ["A. Mong manh", "B. Kiên cường, bền bỉ phục hồi nhanh", "C. Vội vàng", "D. Im lặng"],
                    "answer": "B",
                    "hint": "Thường dùng để khen con người hoặc hệ thống chịu tải tốt khi gặp sự cố.",
                    "explain": "'Resilient' nghĩa là kiên cường, có khả năng phục hồi nhanh sau khó khăn hoặc lỗi hệ thống.",
                },
                {
                    "q": "Trong kỹ thuật phần mềm, 'Latency' chỉ đại lượng nào?",
                    "options": ["A. Băng thông", "B. Dung lượng bộ nhớ", "C. Độ trễ phản hồi", "D. Tần số quét"],
                    "answer": "C",
                    "hint": "Đơn vị đo thường là mili giây (ms).",
                    "explain": "'Latency' là độ trễ từ lúc gửi yêu cầu đến khi nhận được phản hồi.",
                },
                {
                    "q": "Cụm từ 'Break a leg!' trong giao tiếp tiếng Anh mang ý nghĩa gì?",
                    "options": ["A. Chúc may mắn!", "B. Hãy cẩn thận!", "C. Nghỉ giải lao đi!", "D. Nhanh chân lên!"],
                    "answer": "A",
                    "hint": "Đây là thành ngữ rất phổ biến trước khi lên sân khấu hoặc đi thi.",
                    "explain": "'Break a leg!' là thành ngữ thân mật mang nghĩa 'Chúc bạn thi tốt / diễn thành công nhé!'.",
                },
            ],
        },
        "tieng_nhat": {
            "name_vi": "Từ vựng Tiếng Nhật (Flashcards)",
            "name_en": "Japanese Vocabulary Flashcards",
            "questions": [
                {
                    "q": "Trong tiếng Nhật, câu 'ありがとう (Arigatou)' có nghĩa là gì?",
                    "options": ["A. Xin lỗi", "B. Tạm biệt", "C. Cảm ơn", "D. Chào buổi sáng"],
                    "answer": "C",
                    "hint": "Dùng mỗi khi ai đó giúp đỡ bạn.",
                    "explain": "'Arigatou' (hoặc lịch sự hơn 'Arigatou gozaimasu') nghĩa là Cảm ơn.",
                },
                {
                    "q": "Từ '図書館 (Toshokan)' trong tiếng Nhật chỉ địa điểm nào trong trường học?",
                    "options": ["A. Thư viện", "B. Nhà ăn", "C. Ký túc xá", "D. Phòng thí nghiệm"],
                    "answer": "A",
                    "hint": "Chữ Hán là Đồ Thư Quán.",
                    "explain": "'図書館 (Toshokan)' nghĩa là Thư viện.",
                },
                {
                    "q": "Câu 'お疲れ様でした (Otsukaresama deshita)' thường dùng trong hoàn cảnh nào ở Nhật?",
                    "options": ["A. Chào buổi sáng", "B. Ghi nhận sự vất vả sau giờ học/làm", "C. Chúc mừng sinh nhật", "D. Hỏi đường"],
                    "answer": "B",
                    "hint": "Câu nói thể hiện sự trân trọng công sức đồng nghiệp/bạn học.",
                    "explain": "'お疲れ様でした' là câu văn hóa công sở kinh điển của Nhật để cảm ơn và khích lệ sau giờ làm việc.",
                },
            ],
        },
        "tieng_han": {
            "name_vi": "Từ vựng Tiếng Hàn (Flashcards)",
            "name_en": "Korean Vocabulary Flashcards",
            "questions": [
                {
                    "q": "Trong tiếng Hàn, '감사합니다 (Gamsahamnida)' có nghĩa là gì?",
                    "options": ["A. Xin chào", "B. Cảm ơn rất nhiều", "C. Tạm biệt", "D. Rất vui được gặp"],
                    "answer": "B",
                    "hint": "Cách nói cảm ơn lịch sự phổ biến nhất ở Hàn Quốc.",
                    "explain": "'감사합니다 (Gamsahamnida)' là lời cảm ơn trang trọng và lịch sự trong tiếng Hàn.",
                },
                {
                    "q": "Từ '도서관 (Doseogwan)' trong tiếng Hàn nghĩa là gì?",
                    "options": ["A. Lớp học", "B. Căn tin", "C. Thư viện", "D. Sân vận động"],
                    "answer": "C",
                    "hint": "Âm Hán-Hàn cũng là Đồ Thư Quán.",
                    "explain": "'도서관 (Doseogwan)' có nghĩa là Thư viện.",
                },
                {
                    "q": "Trong tiếng Hàn, cụm '얼마예요? (Eolmayeyo?)' dùng để hỏi điều gì?",
                    "options": ["A. Bây giờ mấy giờ?", "B. Cái này bao nhiêu tiền?", "C. Bạn tên là gì?", "D. Đường đi đâu?"],
                    "answer": "B",
                    "hint": "Câu cực kỳ hữu ích khi đi mua sắm hoặc ăn uống ở Seoul.",
                    "explain": "'얼마예요?' nghĩa là 'Bao nhiêu tiền vậy ạ?'.",
                },
            ],
        },
        "tieng_trung": {
            "name_vi": "Từ vựng Tiếng Trung (Flashcards)",
            "name_en": "Chinese Vocabulary Flashcards",
            "questions": [
                {
                    "q": "Trong tiếng Trung, '学习 (Xuéxí)' có nghĩa là gì?",
                    "options": ["A. Nghỉ ngơi", "B. Học tập", "C. Du lịch", "D. Làm việc"],
                    "answer": "B",
                    "hint": "Âm Hán-Việt là Học Tập.",
                    "explain": "'学习 (Xuéxí)' có nghĩa là học tập, ôn luyện kiến thức.",
                },
                {
                    "q": "Cụm từ '机器人 (Jīqìrén)' trong tiếng Trung nghĩa là gì?",
                    "options": ["A. Máy tính", "B. Điện thoại", "C. Robot / Người máy", "D. Internet"],
                    "answer": "C",
                    "hint": "Nghĩa đen là 'Cơ Khí Nhân' — chính là Lumi đấy!",
                    "explain": "'机器人 (Jīqìrén)' nghĩa là Robot / Người máy.",
                },
                {
                    "q": "Cụm '不好意思 (Bù hǎoyìsi)' trong giao tiếp tiếng Trung thường dùng để làm gì?",
                    "options": ["A. Khen món ăn ngon", "B. Xin lỗi nhẹ / mở lời làm phiền lịch sự", "C. Chúc ngủ ngon", "D. Tạm biệt"],
                    "answer": "B",
                    "hint": "Tương đương 'Excuse me / Ngại quá, cho mình hỏi'.",
                    "explain": "'不好意思' là cách nói lịch sự rất phổ biến khi cần xin lỗi nhẹ hoặc nhờ vả ai đó.",
                },
            ],
        },
        "toan_logic": {
            "name_vi": "Toán học & Tư duy Logic",
            "name_en": "Math & Logic Thinking",
            "questions": [
                {
                    "q": "Trong dãy Fibonacci 1, 1, 2, 3, 5, 8, 13, ... số tiếp theo là bao nhiêu?",
                    "options": ["A. 18", "B. 20", "C. 21", "D. 24"],
                    "answer": "C",
                    "hint": "Mỗi số bằng tổng 2 số liền trước nó (8 + 13).",
                    "explain": "8 + 13 = 21. Dãy Fibonacci xuất hiện rất nhiều trong tự nhiên và thuật toán quy hoạch động.",
                },
                {
                    "q": "Số nguyên tố chẵn duy nhất trong toàn bộ tập hợp số tự nhiên là số nào?",
                    "options": ["A. 0", "B. 2", "C. 4", "D. 6"],
                    "answer": "B",
                    "hint": "Mọi số chẵn lớn hơn nó đều chia hết cho 2.",
                    "explain": "Số 2 là số nguyên tố nhỏ nhất và là số nguyên tố chẵn duy nhất.",
                },
                {
                    "q": "Tổng các góc trong của một ngũ giác lồi (5 cạnh) bằng bao nhiêu độ?",
                    "options": ["A. 360 độ", "B. 450 độ", "C. 540 độ", "D. 720 độ"],
                    "answer": "C",
                    "hint": "Áp dụng công thức (n - 2) × 180° với n = 5.",
                    "explain": "(5 - 2) × 180° = 3 × 180° = 540 độ.",
                },
            ],
        },
        "lich_su_vn": {
            "name_vi": "Lịch sử & Di sản Việt Nam",
            "name_en": "Vietnam History & Heritage",
            "questions": [
                {
                    "q": "Văn Miếu — Quốc Tử Giám tại Hà Nội được xây dựng bắt đầu từ triều đại nào?",
                    "options": ["A. Nhà Lý", "B. Nhà Trần", "C. Nhà Lê sơ", "D. Nhà Nguyễn"],
                    "answer": "A",
                    "hint": "Xây dựng năm 1070 dưới thời vua Lý Thánh Tông.",
                    "explain": "Văn Miếu được dựng năm 1070 thời Lý Thánh Tông và Quốc Tử Giám mở năm 1076 thời Lý Nhân Tông — trường đại học đầu tiên của Việt Nam.",
                },
                {
                    "q": "Chiến thắng Bạch Đằng năm 938 mở ra kỷ nguyên độc lập lâu dài gắn liền với vị anh hùng nào?",
                    "options": ["A. Lê Hoàn", "B. Ngô Quyền", "C. Trần Hưng Đạo", "D. Quang Trung"],
                    "answer": "B",
                    "hint": "Người nghĩ ra trận địa cọc gỗ bịt sắt đầu tiên trên sông Bạch Đằng.",
                    "explain": "Ngô Quyền đánh tan quân Nam Hán năm 938, chấm dứt hơn 1.000 năm Bắc thuộc.",
                },
                {
                    "q": "Biểu tượng kiến trúc nào ở Văn Miếu được chọn làm biểu trưng chính thức của Thủ đô Hà Nội?",
                    "options": ["A. Tháp Rùa", "B. Chùa Một Cột", "C. Khuê Văn Các", "D. Cột cờ Hà Nội"],
                    "answer": "C",
                    "hint": "Gác vuông hai tầng tám mái với cửa tròn hình mặt trời tỏa sáng, dựng năm 1805.",
                    "explain": "Khuê Văn Các (gác Sao Khuê) là biểu tượng văn hiến và biểu trưng chính thức của Thủ đô Hà Nội.",
                },
            ],
        },
    }

    WORD_OF_THE_DAY = [
        ("Resilient (Tiếng Anh)", "Kiên cường, phục hồi nhanh — Ví dụ: A resilient robotics system recovers automatically."),
        ("改善 / Kaizen (Tiếng Nhật)", "Cải tiến liên tục từng bước nhỏ mỗi ngày để tạo nên chất lượng vượt trội."),
        ("열정 / Yeoljeong (Tiếng Hàn)", "Nhiệt huyết, đam mê cháy bỏng trong học tập và sáng tạo."),
        ("进步 / Jìnbù (Tiếng Trung)", "Tiến bộ — Mỗi ngày giỏi hơn chính mình hôm qua một chút."),
        ("Autonomous (Tiếng Anh)", "Tự chủ, tự hành — Khả năng tự ra quyết định và vận hành độc lập của robot."),
    ]

    _lock = threading.RLock()
    _sessions = {}  # session_id -> active quiz state
    SESSION_TTL_SEC = 1800.0  # 30 minutes
    MAX_SESSIONS = 256

    @classmethod
    def _evict_stale_sessions(cls, now_ts: float = None):
        now = float(now_ts) if now_ts is not None else time.time()
        expired = [
            sid for sid, st in cls._sessions.items()
            if (now - float(st.get("updated_at", now))) > cls.SESSION_TTL_SEC
        ]
        for sid in expired:
            cls._sessions.pop(sid, None)
        while len(cls._sessions) > cls.MAX_SESSIONS:
            oldest = min(cls._sessions.keys(), key=lambda k: float(cls._sessions[k].get("updated_at", 0.0)))
            cls._sessions.pop(oldest, None)

    @classmethod
    def get_active_session_count(cls) -> int:
        with cls._lock:
            cls._evict_stale_sessions()
            return len(cls._sessions)

    @classmethod
    def list_topics(cls) -> list:
        return [
            {
                "id": tid,
                "name_vi": meta["name_vi"],
                "name_en": meta["name_en"],
                "question_count": len(meta["questions"]),
            }
            for tid, meta in cls.QUESTION_BANK.items()
        ]

    @classmethod
    def get_word_of_the_day(cls, now_dt: datetime = None) -> tuple:
        dt = now_dt or datetime.now(VN_TZ)
        idx = dt.toordinal() % len(cls.WORD_OF_THE_DAY)
        return cls.WORD_OF_THE_DAY[idx]

    @classmethod
    def has_active_quiz(cls, session_id: str) -> bool:
        with cls._lock:
            st = cls._sessions.get(str(session_id or "default_session"))
            return bool(st and st.get("active"))

    @classmethod
    def get_session_stats(cls, session_id: str = "default_session") -> dict:
        with cls._lock:
            st = cls._sessions.get(str(session_id or "default_session"))
            if not st:
                return {"active": False, "score": 0, "answered": 0, "streak": 0, "topic": None}
            return {
                "active": bool(st.get("active")),
                "topic": st.get("topic"),
                "topic_name": cls.QUESTION_BANK.get(st.get("topic"), {}).get("name_vi", ""),
                "score": st.get("score", 0),
                "answered": st.get("answered", 0),
                "streak": st.get("streak", 0),
                "current_index": st.get("index", 0),
                "total_questions": len(cls.QUESTION_BANK.get(st.get("topic"), {}).get("questions", [])),
            }

    @classmethod
    def _detect_topic(cls, lower_no: str) -> str:
        if any(k in lower_no for k in ("tieng anh", "english", "tu vung anh")):
            return "tieng_anh"
        if any(k in lower_no for k in ("tieng nhat", "japanese", "tu vung nhat")):
            return "tieng_nhat"
        if any(k in lower_no for k in ("tieng han", "korean", "tu vung han")):
            return "tieng_han"
        if any(k in lower_no for k in ("tieng trung", "chinese", "tu vung trung")):
            return "tieng_trung"
        if any(k in lower_no for k in ("toan", "logic", "math", "fibonacci")):
            return "toan_logic"
        if any(k in lower_no for k in ("lich su", "history", "di san", "van mieu")):
            return "lich_su_vn"
        if any(k in lower_no for k in ("khoa hoc", "science", "vat ly", "hoa hoc", "thien van")):
            return "khoa_hoc"
        if any(k in lower_no for k in ("dia ly", "geography", "viet nam", "van hoa")):
            return "dia_ly"
        return "cntt"

    @classmethod
    def is_quiz_command(cls, user_text: str, session_id: str = "default_session") -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        lower_no = strip_accents(user_text.lower().strip())

        start_triggers = (
            "choi do vui", "do vui di", "bat dau do vui", "do vui ", "hoi toi mot cau do",
            "kiem tra kien thuc", "choi quiz", "bat dau quiz", "quiz me", "start quiz", "trivia quiz",
            "hoc tu vung", "on tu vung", "flashcard", "luyen tu vung",
        )
        if any(t in lower_no for t in start_triggers) or lower_no in ("do vui", "quiz"):
            return True

        if cls.has_active_quiz(session_id):
            if any(k in lower_no for k in (
                "dung do vui", "thoat do vui", "ket thuc do vui", "dung quiz", "ket thuc quiz", "stop quiz",
                "goi y", "hint", "bo qua", "skip", "cau tiep theo", "cau tiep", "next question",
            )):
                return True
            if re.fullmatch(r"(?:dap\s+an\s+|chon\s+|cau\s+|answer\s+)?([abcd])(?:[\.\!\?])?", lower_no):
                return True
        return False

    @classmethod
    def start_quiz(cls, session_id: str = "default_session", topic: str = "cntt", target_lang: str = "vi") -> dict:
        tid = topic if topic in cls.QUESTION_BANK else "cntt"
        bank = cls.QUESTION_BANK[tid]
        sid = str(session_id or "default_session")[:64]
        with cls._lock:
            now = time.time()
            cls._evict_stale_sessions(now)
            cls._sessions[sid] = {
                "active": True,
                "topic": tid,
                "index": 0,
                "score": 0,
                "answered": 0,
                "streak": 0,
                "awaiting_answer": True,
                "updated_at": now,
            }
        q0 = bank["questions"][0]
        opts_str = " | ".join(q0["options"])
        reply = (
            f"Bắt đầu Đố vui chủ đề {bank['name_vi']} ({len(bank['questions'])} câu)! "
            f"Câu 1: {q0['q']} Các lựa chọn: {opts_str}. "
            f"Bạn hãy nói đáp án A, B, C hoặc D (hoặc nói 'gợi ý', 'dừng đố vui') nhé!"
        )
        return {
            "text": reply,
            "expression": "HAPPY",
            "intent": "quiz_started",
            "source": "quiz_flashcard_engine",
            "action": {
                "type": "QUIZ_QUESTION",
                "tool": "quiz_flashcard",
                "topic": tid,
                "topic_name": bank["name_vi"],
                "question_index": 1,
                "total_questions": len(bank["questions"]),
                "question": q0["q"],
                "options": q0["options"],
            },
        }

    @classmethod
    def submit_answer(cls, session_id: str, answer_text: str) -> dict:
        sid = str(session_id or "default_session")[:64]
        lower_no = strip_accents(str(answer_text or "").lower().strip())
        with cls._lock:
            cls._evict_stale_sessions()
            st = cls._sessions.get(sid)
            if not st or not st.get("active"):
                return {
                    "text": "Hiện chưa có phiên đố vui nào đang mở. Bạn hãy nói 'chơi đố vui' hoặc 'học từ vựng tiếng Anh' để bắt đầu nhé!",
                    "expression": "CONFUSED",
                    "intent": "quiz_not_active",
                    "source": "quiz_flashcard_engine",
                    "action": {"type": "QUIZ_IDLE", "tool": "quiz_flashcard"},
                }
            st["updated_at"] = time.time()

            bank = cls.QUESTION_BANK[st["topic"]]
            qs = bank["questions"]
            cur_q = qs[st["index"]]

            # Stop quiz
            if any(k in lower_no for k in ("dung do vui", "thoat do vui", "ket thuc do vui", "dung quiz", "ket thuc quiz", "stop quiz")):
                st["active"] = False
                reply = (
                    f"Đã kết thúc phần Đố vui {bank['name_vi']}. "
                    f"Tổng kết: bạn trả lời đúng {st['score']}/{st['answered']} câu. Hẹn gặp lại ở lượt chơi tới nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "quiz_finished",
                    "source": "quiz_flashcard_engine",
                    "action": {"type": "QUIZ_SUMMARY", "tool": "quiz_flashcard", "score": st["score"], "answered": st["answered"]},
                }

            # Hint
            if any(k in lower_no for k in ("goi y", "hint")):
                return {
                    "text": f"Gợi ý cho câu {st['index'] + 1}: {cur_q['hint']} Bạn chọn đáp án A, B, C hay D?",
                    "expression": "THINKING",
                    "intent": "quiz_hint",
                    "source": "quiz_flashcard_engine",
                    "action": {"type": "QUIZ_HINT", "tool": "quiz_flashcard", "hint": cur_q["hint"]},
                }

            # Next question / skip
            is_next_or_skip = any(k in lower_no for k in ("bo qua", "skip", "cau tiep theo", "cau tiep", "next question"))
            if is_next_or_skip:
                if st["awaiting_answer"]:
                    st["answered"] += 1
                    st["streak"] = 0
                st["index"] += 1
                if st["index"] >= len(qs):
                    st["active"] = False
                    reply = (
                        f"Bạn đã hoàn thành toàn bộ bộ câu hỏi {bank['name_vi']}! "
                        f"Kết quả cuối cùng: {st['score']}/{st['answered']} câu đúng. Tuyệt vời lắm!"
                    )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "quiz_finished",
                        "source": "quiz_flashcard_engine",
                        "action": {"type": "QUIZ_SUMMARY", "tool": "quiz_flashcard", "score": st["score"], "answered": st["answered"]},
                    }
                st["awaiting_answer"] = True
                nq = qs[st["index"]]
                return {
                    "text": f"Câu {st['index'] + 1}: {nq['q']} Các lựa chọn: {' | '.join(nq['options'])}.",
                    "expression": "HAPPY",
                    "intent": "quiz_next_question",
                    "source": "quiz_flashcard_engine",
                    "action": {
                        "type": "QUIZ_QUESTION",
                        "tool": "quiz_flashcard",
                        "question_index": st["index"] + 1,
                        "total_questions": len(qs),
                        "question": nq["q"],
                        "options": nq["options"],
                    },
                }

            # Grade A/B/C/D answer
            m_ans = re.search(r"\b([abcd])\b", lower_no)
            if not m_ans:
                return {
                    "text": "Bạn hãy chọn đáp án A, B, C hoặc D (hoặc nói 'gợi ý', 'bỏ qua', 'dừng đố vui') nhé!",
                    "expression": "CONFUSED",
                    "intent": "quiz_clarify",
                    "source": "quiz_flashcard_engine",
                    "action": {"type": "QUIZ_CLARIFY", "tool": "quiz_flashcard"},
                }

            chosen = m_ans.group(1).upper()
            correct = cur_q["answer"].upper()
            st["answered"] += 1
            is_right = chosen == correct
            if is_right:
                st["score"] += 1
                st["streak"] += 1
                lead = f"Chính xác! Đáp án đúng là {correct}. {cur_q['explain']}"
            else:
                st["streak"] = 0
                lead = f"Chưa đúng rồi, đáp án chính xác là {correct} nhé! {cur_q['explain']}"

            st["index"] += 1
            if st["index"] >= len(qs):
                st["active"] = False
                pct = int(round((st["score"] / max(1, st["answered"])) * 100))
                reply = (
                    f"{lead} Bạn đã hoàn thành toàn bộ {len(qs)} câu chủ đề {bank['name_vi']} "
                    f"với điểm số {st['score']}/{st['answered']} ({pct}%)!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING" if is_right else "HAPPY",
                    "intent": "quiz_finished",
                    "source": "quiz_flashcard_engine",
                    "action": {
                        "type": "QUIZ_SUMMARY",
                        "tool": "quiz_flashcard",
                        "correct": is_right,
                        "expected_answer": correct,
                        "score": st["score"],
                        "answered": st["answered"],
                        "accuracy_pct": pct,
                    },
                }

            st["awaiting_answer"] = True
            nq = qs[st["index"]]
            streak_txt = f" (chuỗi đúng {st['streak']} câu liên tiếp)" if st["streak"] >= 2 else ""
            reply = (
                f"{lead} Điểm hiện tại: {st['score']}/{st['answered']}{streak_txt}. "
                f"Câu {st['index'] + 1}: {nq['q']} Các lựa chọn: {' | '.join(nq['options'])}."
            )
            return {
                "text": reply,
                "expression": "PRAISING" if is_right else "SPEAKING",
                "intent": "quiz_answered",
                "source": "quiz_flashcard_engine",
                "action": {
                    "type": "QUIZ_RESULT",
                    "tool": "quiz_flashcard",
                    "correct": is_right,
                    "expected_answer": correct,
                    "score": st["score"],
                    "answered": st["answered"],
                    "streak": st["streak"],
                    "next_question_index": st["index"] + 1,
                    "next_question": nq["q"],
                    "next_options": nq["options"],
                },
            }

    @classmethod
    def execute_voice_command(cls, user_text: str, target_lang: str = "vi", session_id: str = "default_session") -> dict:
        lower_no = strip_accents(str(user_text or "").lower().strip())
        start_triggers = (
            "choi do vui", "do vui di", "bat dau do vui", "do vui ", "hoi toi mot cau do",
            "kiem tra kien thuc", "choi quiz", "bat dau quiz", "quiz me", "start quiz", "trivia quiz",
            "hoc tu vung", "on tu vung", "flashcard", "luyen tu vung",
        )
        if any(t in lower_no for t in start_triggers) or lower_no in ("do vui", "quiz"):
            topic = cls._detect_topic(lower_no)
            return cls.start_quiz(session_id=session_id, topic=topic, target_lang=target_lang)
        if cls.has_active_quiz(session_id):
            return cls.submit_answer(session_id=session_id, answer_text=user_text)
        return None


class DailyBriefingBuilder:
    """Personalized Daily Briefing combining UserMemory, Real-Time Clock, Active Reminders & Word of the Day."""

    VN_WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]

    @classmethod
    def is_briefing_query(cls, user_text: str) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        lower_no = strip_accents(user_text.lower().strip())
        triggers = (
            "tom tat hom nay", "ban tin hom nay", "ban tin buoi sang", "ban tin ca nhan",
            "lich trinh hom nay", "tong hop hom nay", "hom nay co gi", "daily briefing",
            "morning briefing", "my daily summary",
        )
        return any(t in lower_no for t in triggers)

    @classmethod
    def build(
        cls,
        reminder_manager=None,
        memory_store=None,
        target_lang: str = "vi",
        now_dt: datetime = None,
        task_manager=None,
        study_tracker=None,
    ) -> dict:
        dt = now_dt or datetime.now(VN_TZ)
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        w_vi = cls.VN_WEEKDAYS[dt.weekday()]

        user_name = ""
        if memory_store is not None:
            try:
                rec = memory_store.get_memory("user_name")
                if rec and rec.get("mem_value"):
                    user_name = str(rec["mem_value"]).strip()
            except Exception:
                pass

        active_reminders = []
        if reminder_manager is not None:
            try:
                active_reminders = reminder_manager.list_reminders(status="ACTIVE", limit=5, now_ts=dt.timestamp())
            except Exception:
                pass

        open_tasks = []
        if task_manager is not None:
            try:
                open_tasks = task_manager.list_tasks(status="OPEN", limit=5)
            except Exception:
                pass

        study_stats = None
        if study_tracker is not None:
            try:
                study_stats = study_tracker.get_stats(now_dt=dt)
            except Exception:
                pass

        wotd_word, wotd_meaning = QuizFlashcardEngine.get_word_of_the_day(dt)

        if lang == "en":
            greet = f"Hello {user_name}!" if user_name else "Hello!"
            time_part = f"It is {dt.strftime('%A, %B %d, %Y at %H:%M')} (Vietnam time GMT+7)."
            if active_reminders:
                first = active_reminders[0]
                rem_part = f"You have {len(active_reminders)} active reminder(s); next up is '{first['label']}' in {first['remaining_human']}."
            else:
                rem_part = "You have no pending timers or reminders right now."
            task_part = (
                f" Open tasks: {len(open_tasks)} (top: '{open_tasks[0]['title']}')."
                if open_tasks else ""
            )
            streak_part = (
                f" Study streak: {study_stats['streak_days']} day(s) ({study_stats['today_minutes']}m today)."
                if study_stats and (study_stats.get("streak_days", 0) > 0 or study_stats.get("today_minutes", 0) > 0)
                else ""
            )
            word_part = f"Word of the day: {wotd_word} - {wotd_meaning}"
            reply = f"{greet} Here is your daily briefing: {time_part} {rem_part}{task_part}{streak_part} {word_part}"
        else:
            greet = f"Chào {user_name}!" if user_name else "Chào bạn!"
            time_part = f"Hôm nay là {w_vi}, ngày {dt.day} tháng {dt.month} năm {dt.year}, hiện tại là {dt.hour:02d} giờ {dt.minute:02d} phút."
            if active_reminders:
                first = active_reminders[0]
                rem_part = f"Bạn đang có {len(active_reminders)} hẹn giờ hoạt động, gần nhất là '{first['label']}' sau {first['remaining_human']} nữa."
            else:
                rem_part = "Hiện bạn chưa có hẹn giờ hay nhắc nhở nào đang chờ."
            task_part = (
                f" Bạn có {len(open_tasks)} việc cần làm đang mở (ưu tiên: '{open_tasks[0]['title']}')."
                if open_tasks else ""
            )
            streak_part = (
                f" Chuỗi học tập: {study_stats['streak_days']} ngày ({study_stats['today_minutes']} phút hôm nay)."
                if study_stats and (study_stats.get("streak_days", 0) > 0 or study_stats.get("today_minutes", 0) > 0)
                else ""
            )
            word_part = f"Từ vựng gợi ý hôm nay: {wotd_word} — {wotd_meaning}"
            reply = f"{greet} Bản tin tóm tắt hôm nay của bạn: {time_part} {rem_part}{task_part}{streak_part} {word_part}"

        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "daily_briefing",
            "source": "daily_briefing_engine",
            "action": {
                "type": "DAILY_BRIEFING_CARD",
                "tool": "daily_briefing",
                "user_name": user_name,
                "date_iso": dt.isoformat(timespec="seconds"),
                "active_reminders_count": len(active_reminders),
                "open_tasks_count": len(open_tasks),
                "study_streak_days": int((study_stats or {}).get("streak_days", 0)),
                "word_of_the_day": {"word": wotd_word, "meaning": wotd_meaning},
            },
        }
