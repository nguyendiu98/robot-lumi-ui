"""Comprehensive AI Algorithm Accuracy, Temporal Reasoning, Quality Gate & Non-Hijacking Regression Suite."""
import json
import os
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

import pytest

os.environ["LUMI_DISABLE_PREWARM"] = "1"
os.environ["LUMI_DISABLE_RATE_LIMIT"] = "1"

from lumi_os.ai import (  # noqa: E402
    AIAgentEngine,
    ConversationEngine,
    EmbodiedReasoningAgent,
    FollowupContextResolver,
    IntentRouter,
    LiveWeatherEngine,
    MultiTierIntentClassifier,
    SessionState,
    TemporalDateTimeEngine,
    detect_language,
)
from lumi_os.runtime.training import TrainingEngine  # noqa: E402
from lumi_os.server import app as app_srv  # noqa: E402
from lumi_os.server.sim3d_bridge import parse_sim3d_voice_motion  # noqa: E402

VN_TZ = timezone(timedelta(hours=7))
# Mốc cố định trùng chính xác thời điểm lỗi thực tế: Thứ Hai, 07/12/2026 18:32 (GMT+7)
REF_NOW = datetime(2026, 12, 7, 18, 32, 0, tzinfo=VN_TZ)


def test_temporal_engine_exact_user_bug_and_relative_dates():
    # 1. Lỗi gốc người dùng báo: "ngày này tuần sau là ngày bao nhiêu"
    res = TemporalDateTimeEngine.resolve("ngày này tuần sau là ngày bao nhiêu", target_lang="vi", now=REF_NOW)
    assert res is not None
    assert res["intent"] == "temporal_datetime"
    assert res["temporal_meta"]["target_date"] == "2026-12-14"
    assert res["temporal_meta"]["offset_days"] == 7
    assert "Thứ Hai" in res["text"]
    assert "14 tháng 12 năm 2026" in res["text"]

    # 2. Ma trận ngày tương đối (tương lai & quá khứ, số & chữ số)
    cases = [
        ("ngày mai là ngày bao nhiêu", "2026-12-08", 1, "Thứ Ba"),
        ("mai là thứ mấy", "2026-12-08", 1, "Thứ Ba"),
        ("ngày kia là ngày bao nhiêu", "2026-12-09", 2, "Thứ Tư"),
        ("ngày mốt là thứ mấy", "2026-12-09", 2, "Thứ Tư"),
        ("hôm qua là ngày bao nhiêu", "2026-12-06", -1, "Chủ Nhật"),
        ("hôm kia là thứ mấy", "2026-12-05", -2, "Thứ Bảy"),
        ("ngày này tuần trước là ngày bao nhiêu", "2026-11-30", -7, "Thứ Hai"),
        ("ngày này tuần sau nữa là ngày bao nhiêu", "2026-12-21", 14, "Thứ Hai"),
        ("3 ngày nữa là ngày bao nhiêu", "2026-12-10", 3, "Thứ Năm"),
        ("ba ngày nữa là thứ mấy", "2026-12-10", 3, "Thứ Năm"),
        ("10 ngày trước là ngày bao nhiêu", "2026-11-27", -10, "Thứ Sáu"),
        ("lùi lại 3 ngày là ngày bao nhiêu", "2026-12-04", -3, "Thứ Sáu"),
        ("2 tuần nữa là ngày bao nhiêu", "2026-12-21", 14, "Thứ Hai"),
        ("ngày này tháng sau là ngày bao nhiêu", "2027-01-07", 31, "Thứ Năm"),
        ("ngày này tháng trước là ngày bao nhiêu", "2026-11-07", -30, "Thứ Bảy"),
        ("ngày này năm sau là thứ mấy", "2027-12-07", 365, "Thứ Ba"),
        ("ngày này năm ngoái là thứ mấy", "2025-12-07", -365, "Chủ Nhật"),
    ]
    for query, exp_date, exp_offset, exp_wd in cases:
        r = TemporalDateTimeEngine.resolve(query, target_lang="vi", now=REF_NOW)
        assert r is not None, f"Failed to resolve temporal query: {query}"
        assert r["temporal_meta"]["target_date"] == exp_date, f"{query}: got {r['temporal_meta']}"
        assert r["temporal_meta"]["offset_days"] == exp_offset, f"{query}: got {r['temporal_meta']}"
        assert exp_wd in r["text"], f"{query}: expected '{exp_wd}' in '{r['text']}'"

    # 3. Kiểm tra kẹp ngày cuối tháng & năm nhuận (31/1 + 1 tháng -> 28/2; 29/2/2024 + 1 năm -> 28/2/2025)
    jan31 = datetime(2026, 1, 31, 10, 0, tzinfo=VN_TZ)
    r_m = TemporalDateTimeEngine.resolve("ngày này tháng sau là ngày bao nhiêu", now=jan31)
    assert r_m["temporal_meta"]["target_date"] == "2026-02-28"

    leap = datetime(2024, 2, 29, 10, 0, tzinfo=VN_TZ)
    r_y = TemporalDateTimeEngine.resolve("ngày này năm sau là ngày bao nhiêu", now=leap)
    assert r_y["temporal_meta"]["target_date"] == "2025-02-28"

    # 4. Thứ trong tuần + tuần này / tuần sau / tuần trước / tới / vừa rồi
    wd_cases = [
        ("thứ 6 tuần này là ngày bao nhiêu", "2026-12-11"),
        ("thứ hai tuần sau là ngày bao nhiêu", "2026-12-14"),
        ("chủ nhật tuần sau là ngày bao nhiêu", "2026-12-20"),
        ("thứ 4 tuần trước là ngày mấy", "2026-12-02"),
        ("chủ nhật vừa rồi là ngày bao nhiêu", "2026-12-06"),
        ("thứ 6 tới là ngày bao nhiêu", "2026-12-11"),
        ("what date is next Friday?", "2026-12-11"),
        ("what date was last Monday?", "2026-11-30"),
    ]
    for q, exp_date in wd_cases:
        lang = "en" if q.startswith("what") else "vi"
        r = TemporalDateTimeEngine.resolve(q, target_lang=lang, now=REF_NOW)
        assert r is not None, f"Failed weekday query: {q}"
        assert r["temporal_meta"]["target_date"] == exp_date, f"{q}: got {r['temporal_meta']}"

    # 5. Ngày cụ thể -> thứ mấy & kiểm tra ngày không tồn tại
    r_xmas = TemporalDateTimeEngine.resolve("ngày 25/12/2026 là thứ mấy", now=REF_NOW)
    assert r_xmas is not None and "Thứ Sáu" in r_xmas["text"]

    r_en_xmas = TemporalDateTimeEngine.resolve("what day of the week is 2026-12-25", target_lang="en", now=REF_NOW)
    assert r_en_xmas is not None and "Friday" in r_en_xmas["text"]

    r_inv = TemporalDateTimeEngine.resolve("ngày 30/2/2026 là thứ mấy", now=REF_NOW)
    assert r_inv is not None and "không tồn tại" in r_inv["text"]

    # 6. Đếm ngược & khoảng cách ngày
    r_cnt = TemporalDateTimeEngine.resolve("còn bao nhiêu ngày nữa đến 1/1/2027", now=REF_NOW)
    assert r_cnt is not None and r_cnt["temporal_meta"]["days"] == 25 and "25 ngày" in r_cnt["text"]

    r_roll = TemporalDateTimeEngine.resolve("còn bao nhiêu ngày nữa đến 1/1", now=REF_NOW)
    assert r_roll is not None and r_roll["temporal_meta"]["days"] == 25

    r_diff = TemporalDateTimeEngine.resolve("từ 7/12/2026 đến 25/12/2026 là bao nhiêu ngày", now=REF_NOW)
    assert r_diff is not None and r_diff["temporal_meta"]["days"] == 18

    # 7. Cộng/trừ giờ phút & qua nửa đêm
    r_2h = TemporalDateTimeEngine.resolve("2 tiếng nữa là mấy giờ", now=REF_NOW)
    assert r_2h is not None and "20 giờ 32 phút" in r_2h["text"]

    r_half = TemporalDateTimeEngine.resolve("nửa tiếng nữa là mấy giờ", now=REF_NOW)
    assert r_half is not None and "19 giờ 02 phút" in r_half["text"]

    r_ago = TemporalDateTimeEngine.resolve("30 phút trước là mấy giờ", now=REF_NOW)
    assert r_ago is not None and "18 giờ 02 phút" in r_ago["text"]

    late = datetime(2026, 12, 7, 23, 30, tzinfo=VN_TZ)
    r_mid = TemporalDateTimeEngine.resolve("2 tiếng nữa là mấy giờ", now=late)
    assert r_mid is not None and "1 giờ 30 phút" in r_mid["text"] and "8 tháng 12" in r_mid["text"]

    # 8. Giờ/ngày hiện tại 5 ngôn ngữ
    for lang, q, must in [
        ("vi", "hôm nay là ngày bao nhiêu", "7 tháng 12 năm 2026"),
        ("en", "what date is today?", "December 7, 2026"),
        ("zh", "今天几号？", "2026年12月7日"),
        ("ko", "오늘 며칠이에요?", "2026년 12월 7일"),
        ("ja", "今日は何日ですか？", "2026年12月7日"),
    ]:
        r_now = TemporalDateTimeEngine.resolve(q, target_lang=lang, now=REF_NOW)
        assert r_now is not None and must in r_now["text"]


def test_temporal_engine_blocks_historical_holiday_facility_and_weather_false_positives():
    non_clock_queries = [
        "Bác Hồ sinh năm bao nhiêu?",
        "Chiến thắng Điện Biên Phủ năm nào?",
        "Việt Nam giành độc lập năm nào?",
        "Ngày Quốc khánh Việt Nam là ngày bao nhiêu?",
        "Giáng sinh là ngày mấy?",
        "Tết Nguyên Đán năm nay ngày bao nhiêu?",
        "iPhone 16 ra mắt tháng mấy?",
        "Thư viện mở cửa mấy giờ?",
        "Ký túc xá đóng cửa mấy giờ?",
        "图书馆几点开门？",
        "宿舍几点门禁？",
        "Thời tiết ngày mai ở Hà Nội thế nào?",
        "Lịch thi học kỳ 2 ngày bao nhiêu?",
    ]
    for q in non_clock_queries:
        assert TemporalDateTimeEngine.resolve(q, now=REF_NOW) is None, f"Temporal engine hijacked non-clock query: {q}"


def test_safe_ast_math_and_vietnamese_homonym_non_hijacking():
    # Phép toán hợp lệ (hỗ trợ cả biểu thức trần, lũy thừa, căn bậc 2, phần trăm, chia 0)
    math_cases = [
        ("25 + 17", "42"),
        ("tính 15 nhân 24 bằng bao nhiêu", "360"),
        ("căn bậc hai của 144 bằng bao nhiêu", "12"),
        ("2 mũ 10 bằng bao nhiêu", "1024"),
        ("20% của 500000 là bao nhiêu", "100000"),
        ("(12 + 8) * 3 / 4", "15"),
        ("3,5 * 2", "7"),
        ("100 chia 0", "không xác định"),
    ]
    for q, exp in math_cases:
        res = AIAgentEngine._try_solve_math(q)
        assert res is not None, f"Math solver missed: {q}"
        assert exp in res["text"].lower(), f"{q}: expected '{exp}' in '{res['text']}'"

    # Đồng âm tiếng Việt tuyệt đối KHÔNG được cướp quyền
    non_math_cases = [
        "tình yêu 5 năm thì nên làm gì",
        "tỉnh 36 là tỉnh nào",
        "nhân vật top 1 mạnh nhất là ai",
        "chia sẻ 3 cách học hiệu quả",
        "cổng 2 ở đâu",
        "phòng A2-102 ở đâu",
        "ngày 7/12/2026 là thứ mấy",
        "2026",
    ]
    for q in non_math_cases:
        assert AIAgentEngine._try_solve_math(q) is None, f"Math solver hijacked homonym: {q}"


def test_llm_quality_gate_multi_part_extraction_and_auto_recovery(monkeypatch, tmp_path):
    # 1. System prompt phải chèn ngày giờ thực GMT+7
    prompt = EmbodiedReasoningAgent._build_natural_system_prompt("tiếng Việt")
    assert "Thời gian thực hiện tại" in prompt
    assert "GMT+7" in prompt

    # 2. _extract_interactions_text bỏ qua thought và ghép đủ nhiều đoạn text
    extracted = EmbodiedReasoningAgent._extract_interactions_text({
        "status": "completed",
        "steps": [
            {"type": "thought", "text": "suy luận nội bộ không được lộ"},
            {
                "type": "model_output",
                "content": [
                    {"type": "thought", "text": "ẩn"},
                    {"type": "text", "text": "Hệ thống hiện có "},
                    {"type": "text", "text": "nhiều game mới hấp dẫn trên Steam."},
                ],
            },
        ],
    })
    assert "suy luận nội bộ" not in extracted
    assert extracted == "Hệ thống hiện có nhiều game mới hấp dẫn trên Steam."

    # 3. Cổng kiểm định phát hiện đúng 3 lỗi thực tế từ log (cắt giữa từ, cắt giữa câu, rò chữ Thái)
    is_bad1, r1 = EmbodiedReasoningAgent._is_incomplete_or_corrupted_llm_reply("Hệ thống d", "trên system có game gì mới", "vi")
    assert is_bad1 and r1 == "cut_mid_word"

    is_bad2, r2 = EmbodiedReasoningAgent._is_incomplete_or_corrupted_llm_reply(
        "Sách giấy giữ được sức hút vì nó tạo ra một khoảng lặng vật lý thực sự, thứ giúp chúng ta hoàn toàn",
        "vì sao đọc sách giấy vẫn hấp dẫn",
        "vi",
    )
    assert is_bad2 and r2 == "cut_mid_clause"

    is_bad3, r3 = EmbodiedReasoningAgent._is_incomplete_or_corrupted_llm_reply(
        "Cứ nói An-nhยอง-ha-se-yo là ổn nhé!",
        "hướng dẫn tôi nói 1 câu chào tiếng hàn",
        "vi",
    )
    assert is_bad3 and r3 == "thai_script_leak"

    # Phản hồi bình thường phải đi qua sạch sẽ
    for good in (
        "Chào bạn, hôm nay bạn cần mình hỗ trợ gì nào?",
        "Xin chào từ Gemini 4 Hydrogen lượt 1!",
        "Được chứ!",
        "Bạn chỉ cần nói An-nyeong-ha-se-yo (안녕하세요) khi chào lịch sự.",
    ):
        bad, reason = EmbodiedReasoningAgent._is_incomplete_or_corrupted_llm_reply(good, "chào bạn", "vi")
        assert not bad, f"False positive rejection ({reason}) on valid reply: {good}"

    # 4. End-to-end: Interactions lượt 1 trả "Hệ thống d" -> tự xóa interaction_id & retry sang thinking_level=low -> trả câu hoàn chỉnh!
    attempts = []

    class _FlakyInteractionsHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            attempts.append(body)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            if len(attempts) == 1:
                reply = "Hệ thống d"
            else:
                reply = "Trên Steam gần đây có nhiều tựa game nổi bật mới ra mắt thuộc thể loại hành động và nhập vai rất đáng thử!"
            self.wfile.write(json.dumps({
                "id": f"v1_recover_{len(attempts)}",
                "status": "completed",
                "steps": [{"type": "model_output", "content": [{"type": "text", "text": reply}]}],
            }).encode("utf-8"))

    srv = HTTPServer(("127.0.0.1", 0), _FlakyInteractionsHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("GEMINI_INTERACTIONS_URL", f"http://127.0.0.1:{port}/v1beta/interactions")
        monkeypatch.setenv("GEMINI_MODEL", "models/gemini-4-hydrogen")
        monkeypatch.setenv("GEMINI_THINKING_LEVEL", "high")
        sess = SessionState("recover_sess")
        res = EmbodiedReasoningAgent._call_gemini(
            "trên system có game gì mới", "vi", "AQ.Ab8RN6RecoverTest1234567890", sess
        )
        assert res is not None
        assert len(attempts) == 2
        assert attempts[0]["generation_config"]["thinking_level"] == "high"
        assert attempts[1]["generation_config"]["thinking_level"] == "low"
        assert "previous_interaction_id" not in attempts[1]
        assert "Steam" in res["text"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 5. Cấm LLM gắn ảo giác [PLAY_MUSIC: ...] khi người dùng không yêu cầu nghe nhạc (lỗi thực tế: "lên đồ elsu")
    clean_txt, act = EmbodiedReasoningAgent._extract_llm_media_directive(
        "Elsu nên lên Kiếm Muramasa và Phức Hợp Kiếm để tối ưu sát thương. [PLAY_MUSIC: Elsu theme]",
        user_text="lên đồ elsu",
    )
    assert "[PLAY_MUSIC" not in clean_txt
    assert act is None
    assert "Muramasa" in clean_txt

    # Nhưng khi người dùng THỰC SỰ muốn nghe nhạc thì vẫn giữ OPEN_MEDIA
    clean_m, act_m = EmbodiedReasoningAgent._extract_llm_media_directive(
        "Mở ngay một bài chill cho bạn đây. [PLAY_MUSIC: Nơi Này Có Anh]",
        user_text="mở cho mình bài nhạc chill đi",
    )
    assert act_m is not None and act_m["type"] == "OPEN_MEDIA"

    # 6. AutoReviewQueue Signal 5 tự động bắt lỗi trả lời cụt / rò chữ Thái vào hàng đợi huấn luyện
    eng = TrainingEngine(root_dir=str(tmp_path), db_path=str(tmp_path / "train.db"))
    reasons = eng.evaluate_turn_for_review(
        session_id="s_q", turn_id="t_q", trace_id="tr_q", lang="vi",
        user_text="trên system có game gì mới",
        bot_reply="Hệ thống d",
        reply_source="live_llm",
        latency_ms=800.0,
    )
    assert any(r.startswith("REPLY_INTEGRITY:") for r in reasons)


def test_3d_motion_intent_weather_campus_and_language_anti_hijack():
    # 1. Lỗi thực tế từ log dòng 569: "bạn chờ lui kiểm tra thông tin một chút nhé" bị hiểu thành sim3d_move_backward!
    false_motions = [
        "bạn chờ lui kiểm tra thông tin một chút nhé",
        "đi rút tiền ở cây ATM",
        "bạn nói đúng rồi đó",
        "cách dùng phần mềm này như thế nào",
        "hôm nay tôi phải đi học sớm",
        "đi mua trái cây về ăn",
        "lùi lại 3 ngày là ngày bao nhiêu",
        "chơi tiến lên miền nam với mình không",
        "quay đầu là bờ",
    ]
    for phrase in false_motions:
        assert parse_sim3d_voice_motion(phrase) == {}, f"3D motion false positive on '{phrase}'"

    # Lệnh thật vẫn chạy 100%
    assert parse_sim3d_voice_motion("lùi")["action"] == "backward"
    assert parse_sim3d_voice_motion("lùi lại 2 mét") == {"action": "backward", "distance_m": 2.0}
    assert parse_sim3d_voice_motion("tiến lên")["action"] == "forward"
    assert parse_sim3d_voice_motion("dừng lại")["action"] == "stop"

    # 2. MultiTierIntentClassifier không cướp câu y khoa / tâm sự dài
    assert MultiTierIntentClassifier.classify("chẩn đoán bệnh tiểu đường như thế nào?")["intent"] != "meta_self_diagnosis"
    assert MultiTierIntentClassifier.classify("tự kiểm tra hệ thống")["intent"] == "meta_self_diagnosis"
    assert MultiTierIntentClassifier.classify("hôm nay làm việc cả ngày mệt rồi, kể chuyện vui đi")["intent"] != "meta_stop"
    assert MultiTierIntentClassifier.classify("mệt rồi")["intent"] == "meta_stop"

    # 3. FollowupContextResolver khử đồng âm "bạn khác", "lái đi", "bài trước học gì"
    for non_fu in (
        "bạn khác với ChatGPT ở điểm nào?",
        "lái đi đâu thế bạn ơi?",
        "bài trước học gì vậy?",
    ):
        assert FollowupContextResolver.is_standalone_followup(non_fu) is False, f"Followup hijacked: {non_fu}"
    assert FollowupContextResolver.is_standalone_followup("đổi bài khác") is True
    assert FollowupContextResolver.is_standalone_followup("tìm bản khác đi") is True

    # 4. Weather false-positive guard & day offset fix ("kia" không khớp câu không phải ngày kia)
    assert LiveWeatherEngine.resolve_day_offset("thời tiết ở thành phố kia thế nào") == (0, "hôm nay")
    assert LiveWeatherEngine.resolve_day_offset("thời tiết ngày kia thế nào") == (2, "ngày kia")
    assert LiveWeatherEngine.resolve_day_offset("thời tiết 3 ngày nữa ở Đà Nẵng") == (3, "3 ngày nữa")
    for non_w in (
        "nhiệt độ sôi của nước là bao nhiêu?",
        "biến đổi khí hậu là gì?",
        "dự báo điểm chuẩn đại học năm nay",
    ):
        assert AIAgentEngine._is_weather_query(non_w.lower(), non_w.lower()) is False

    # 5. App / Wi-Fi / Campus location / Economy non-hijacking
    assert IntentRouter.route("cách dùng hàm VLOOKUP trong bảng tính")["intent_group"] != "OPEN_APP"
    assert IntentRouter.route("mở bảng tính")["intent_group"] == "OPEN_APP"
    assert IntentRouter.route("học ngành kinh tế có triển vọng không?")["intent_group"] != "WEB_SEARCH"

    conv = ConversationEngine()
    r_net = conv.process_turn(session_id="test_net", turn_id="t1", user_text="lịch sử internet bắt đầu từ khi nào?", target_lang="vi")
    assert r_net["intent"] != "campus_wifi"
    r_wifi = conv.process_turn(session_id="test_wifi", turn_id="t1", user_text="mật khẩu wifi của trường là gì?", target_lang="vi")
    assert r_wifi["intent"] == "campus_wifi"

    assert ConversationEngine._match_campus_location("việt nam thuộc đông nam á", "viet nam thuoc dong nam a") == (None, None)
    assert ConversationEngine._match_campus_location("chuyên gia kinh tế nhận định thế nào", "chuyen gia kinh te nhan dinh the nao") == (None, None)
    assert ConversationEngine._match_campus_location("phòng y tế mua thuốc ở đâu", "phong y te mua thuoc o dau")[0] == "phong_y_te"

    # 6. detect_language không nhầm câu tiếng Anh có 'on'/'ban' sang tiếng Việt
    assert detect_language("Turn on the light") == "en"
    assert detect_language("Please ban spam accounts") == "en"
    assert detect_language("What day is next Monday?") == "en"
    assert detect_language("thu vien o dau") == "vi"
    assert detect_language("chào buổi sáng") == "vi"
    assert detect_language("안녕하세요") == "ko"


def test_http_chat_language_unstick_and_temporal_end_to_end():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), app_srv.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"

    def _post(payload):
        req = urllib.request.Request(
            base + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    try:
        # 1. Lỗi kẹt ngôn ngữ: sau khi bị kẹt lang='ko', gõ "chào buổi sáng" phải tự chuyển về 'vi'!
        code, res_vi = _post({"text": "chào buổi sáng", "lang": "ko", "mode": "qa", "session_id": "pytest_unstick"})
        assert code == 200
        assert res_vi.get("language") == "vi"

        # 2. Nhưng hỏi học tiếng Hàn bằng tiếng Việt với lang='ko' vẫn giữ nguyên ngữ cảnh học tiếng Hàn
        code, res_ko_learn = _post({"text": "Tôi không biết tiếng Hàn", "lang": "ko", "mode": "qa", "session_id": "pytest_keep_ko"})
        assert code == 200
        assert res_ko_learn.get("intent") == "unfamiliar_language"

        # 3. Truy vấn chính của người dùng qua HTTP API thật: "ngày này tuần sau là ngày bao nhiêu"
        expected_next_week = datetime.now(VN_TZ) + timedelta(days=7)
        code, res_dt = _post({
            "text": "ngày này tuần sau là ngày bao nhiêu",
            "lang": "vi",
            "mode": "qa",
            "session_id": "pytest_next_week",
        })
        assert code == 200
        assert res_dt.get("intent") == "temporal_datetime"
        expected_snippet = f"ngày {expected_next_week.day} tháng {expected_next_week.month} năm {expected_next_week.year}"
        assert expected_snippet in res_dt.get("display_text", ""), (
            f"Expected '{expected_snippet}' in '{res_dt.get('display_text')}'"
        )

        # 4. Lỗi mở bài khác khi đang phát nhạc (đồng bộ mp3_context + exclude_titles + không tìm lại bài cũ!)
        code, res_next = _post({
            "text": "mở bài khác",
            "lang": "vi",
            "mode": "qa",
            "session_id": "pytest_next_track_e2e",
            "mp3_context": {
                "active": True,
                "playing": True,
                "track_id": "vid_old_123",
                "title": "Nơi Này Có Anh",
                "artist": "Sơn Tùng M-TP",
                "played_ids": ["vid_old_123"],
                "played_titles": ["Nơi Này Có Anh"],
            },
        })
        assert code == 200
        assert res_next.get("intent") == "media_next"
        act_next = res_next.get("action") or {}
        assert act_next.get("type") == "OPEN_MEDIA"
        assert act_next.get("is_next") is True
        r_url = act_next.get("resolve_url", "")
        assert "next=1" in r_url
        assert "vid_old_123" in r_url
        assert "exclude_titles=" in r_url
        assert "q=kh" not in r_url.lower()
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_music_playback_voice_control_breakthrough_and_next_track_dedup():
    import shutil
    import subprocess
    from lumi_os.runtime.media import _normalize_track_title_key, _title_is_excluded

    # 1. Backend FollowupContextResolver nhận đầy đủ mọi biến thể "mở bài khác" kể cả khi chưa có active_media
    conv = ConversationEngine()
    sid = "test_music_switch_sess"
    r_open = conv.process_turn(session_id=sid, turn_id="m1", user_text="mở bài Nơi Này Có Anh", target_lang="vi")
    assert (r_open.get("action") or {}).get("type") == "OPEN_MEDIA"

    for idx, cmd in enumerate((
        "mở bài khác",
        "mở bài khác đi",
        "bật bài khác",
        "phát bài khác giúp mình",
        "nghe bài khác đi",
        "đổi bài khác",
        "chuyển bài đi",
        "qua bài",
        "mở nhạc khác",
        "next song",
    ), 2):
        r_sw = conv.process_turn(session_id=sid, turn_id=f"m{idx}", user_text=cmd, target_lang="vi")
        act = r_sw.get("action") or {}
        assert r_sw.get("intent") == "media_next", f"Failed media_next for '{cmd}': {r_sw}"
        assert act.get("type") == "OPEN_MEDIA" and act.get("is_next") is True
        assert act.get("query", "").strip().lower() != "khác"
        # Tuyệt đối không tìm lại đúng tiêu đề bài đang phát ("Nơi này có anh") khi đổi bài!
        assert "noi nay co anh" not in act.get("query", "").lower()

    # Ngay cả phiên mới chưa có active_media, nói "mở bài khác" vẫn mở nhạc mới thay vì từ chối
    r_fresh = conv.process_turn(session_id="test_fresh_next_sess", turn_id="f1", user_text="mở bài khác", target_lang="vi")
    assert r_fresh.get("intent") == "media_next"
    assert (r_fresh.get("action") or {}).get("type") == "OPEN_MEDIA"

    # 2. Bộ khử trùng lặp tiêu đề bài hát chặn các bản re-upload / lyric / remix của cùng 1 bài
    excl_keys = {_normalize_track_title_key("Nơi Này Có Anh | OFFICIAL MUSIC VIDEO | Sơn Tùng M-TP")}
    assert _title_is_excluded("Nơi Này Có Anh (Lyrics Video)", excl_keys) is True
    assert _title_is_excluded("Nơi Này Có Anh - Remix", excl_keys) is True
    assert _title_is_excluded("Lạc Trôi | Official MV", excl_keys) is False

    # 3. Frontend AutonomousVoiceFSM (Node.js): khi đang phát nhạc, lời bài hát VẪN bị chặn nhưng
    #    lệnh điều khiển nhạc ("mở bài khác", "đổi bài", "tắt nhạc") PHẢI xuyên qua cổng âm thanh & auto-duck!
    node_bin = None
    for p in ("/mnt/c/Program Files/nodejs/node.exe", "/usr/bin/node", "/usr/local/bin/node"):
        if os.path.isfile(p):
            node_bin = p
            break
    node_bin = node_bin or shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js not installed")

    auto_js = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "web", "assets", "js", "lumi-autonomous.js",
    )
    script = f"""
const assert = require('assert');
const {{ AutonomousVoiceFSM, isDirectMediaControlCommand }} = require({json.dumps(auto_js)});

assert.strictEqual(isDirectMediaControlCommand('mở bài khác'), true);
assert.strictEqual(isDirectMediaControlCommand('đổi bài khác đi'), true);
assert.strictEqual(isDirectMediaControlCommand('bật bài khác'), true);
assert.strictEqual(isDirectMediaControlCommand('tắt nhạc'), true);
assert.strictEqual(isDirectMediaControlCommand('chuyển bài'), true);
assert.strictEqual(isDirectMediaControlCommand('next song'), true);
assert.strictEqual(isDirectMediaControlCommand('anh nhớ em nhiều lắm chiều mưa rơi'), false);
assert.strictEqual(isDirectMediaControlCommand('hôm nay trời đẹp quá'), false);

let duckedEvents = [];
const fsm = new AutonomousVoiceFSM({{
  tuning: {{ music_guard_enabled: true, require_wake_word_during_music: true }},
  onUserVoiceOverMusic: (e) => duckedEvents.push(e)
}});
fsm.state = 'LISTENING';
fsm.setInternalMediaPlaying(true);
const t0 = 100000;
for (let i = 0; i < 10; i++) {{
  fsm.recordAcousticSample({{ sourceClass: 'LAPTOP_MUSIC', sysRefActive: false, rms: 0.08, vocalRatio: 0.25 }}, t0 + i * 80);
}}

// Lời bài hát vẫn bị chặn bình thường
const lyricBlocked = fsm.evaluateAcousticGate('anh nhớ em nhiều lắm chiều mưa rơi', 0.9, t0 + 900);
assert.strictEqual(lyricBlocked.allowed, false);
assert.strictEqual(lyricBlocked.reason, 'laptop_music_requires_wake_word');

// Lệnh "mở bài khác" xuyên thẳng qua cổng âm thanh khi đang phát nhạc (kể cả confidence vừa phải ~0.45)!
const cmdAllowed = fsm.evaluateAcousticGate('mở bài khác', 0.45, t0 + 950);
assert.strictEqual(cmdAllowed.allowed, true);
assert.strictEqual(cmdAllowed.reason, 'media_control_over_music');

// Interim transcript "mở bài khác" kích hoạt auto-duck nhạc MP3 ngay lập tức
fsm.handleTranscriptInput('mở bài khác', false, t0 + 980, 0.5);
assert(duckedEvents.length >= 1, 'Expected auto-duck event on user voice over internal music');

fsm.destroy();
console.log('MUSIC_VOICE_GATE_TESTS_OK');
"""
    res = subprocess.run([node_bin, "-e", script], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
    assert res.returncode == 0, f"Node music-gate test failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}"
    assert "MUSIC_VOICE_GATE_TESTS_OK" in res.stdout


def test_world_clock_calendar_facts_tier0_anti_hijack_tts_and_volume():
    from lumi_os.runtime.tts_normalizer import normalize_for_speech
    from robot.lumi_core.capability_registry import (
        parse_advanced_motion_command,
        parse_expression_voice_command,
        parse_smart_mode_voice_command,
        parse_vision_voice_command,
    )

    # 1. Giờ quốc tế chuẩn xác & không báo nhầm giờ Việt Nam cho địa điểm nước ngoài lạ
    r_tokyo = TemporalDateTimeEngine.resolve("bây giờ ở Tokyo là mấy giờ?", now=REF_NOW)
    assert r_tokyo is not None and "Tokyo" in r_tokyo["text"] and "20 giờ 32 phút" in r_tokyo["text"]

    r_us = TemporalDateTimeEngine.resolve("bây giờ ở Mỹ là mấy giờ?", now=REF_NOW)
    assert r_us is not None and "New York" in r_us["text"] and "6 giờ 32 phút" in r_us["text"]

    r_lon = TemporalDateTimeEngine.resolve("bây giờ ở London là mấy giờ?", now=REF_NOW)
    assert r_lon is not None and "London" in r_lon["text"] and "11 giờ 32 phút" in r_lon["text"]

    # Quốc gia chưa nằm trong bảng múi giờ -> trả None để LLM trả lời thay vì bịa giờ Việt Nam
    assert TemporalDateTimeEngine.resolve("bây giờ ở Brazil là mấy giờ?", now=REF_NOW) is None

    # 2. Cuối tuần, số ngày trong tháng, năm nhuận
    r_wk = TemporalDateTimeEngine.resolve("cuối tuần này là ngày bao nhiêu?", now=REF_NOW)
    assert r_wk is not None and r_wk["temporal_meta"]["saturday"] == "2026-12-12" and r_wk["temporal_meta"]["sunday"] == "2026-12-13"

    r_feb28 = TemporalDateTimeEngine.resolve("tháng 2 năm 2028 có bao nhiêu ngày?", now=REF_NOW)
    assert r_feb28 is not None and r_feb28["temporal_meta"]["days"] == 29

    r_feb26 = TemporalDateTimeEngine.resolve("tháng 2 năm 2026 có bao nhiêu ngày?", now=REF_NOW)
    assert r_feb26 is not None and r_feb26["temporal_meta"]["days"] == 28

    r_lp = TemporalDateTimeEngine.resolve("năm 2028 có phải năm nhuận không?", now=REF_NOW)
    assert r_lp is not None and r_lp["temporal_meta"]["is_leap"] is True

    r_nlp = TemporalDateTimeEngine.resolve("năm 2026 có phải năm nhuận không?", now=REF_NOW)
    assert r_nlp is not None and r_nlp["temporal_meta"]["is_leap"] is False

    # 3. TTS Normalizer giữ nguyên phép tính & đọc ngày tháng tự nhiên
    assert "15 nhân 24" in normalize_for_speech("Kết quả của phép tính 15 * 24 bằng 360 bạn nhé!", lang="vi")
    assert "2 mũ 10" in normalize_for_speech("Kết quả của phép tính 2 ^ 10 bằng 1024 bạn nhé!", lang="vi")
    assert "ngày 7 tháng 12 năm 2026" in normalize_for_speech("Hôm nay là ngày 7/12/2026 bạn nhé!", lang="vi")

    # 4. Tier-0 & Campus KB & Weather chống cướp quyền toàn diện
    assert parse_expression_voice_command("chào") is None
    assert parse_expression_voice_command("hôm qua tôi đi nhảy múa với bạn bè") is None
    assert parse_smart_mode_voice_command("làm sao để tiết kiệm pin iPhone?") is None
    assert parse_advanced_motion_command("hướng dẫn vẽ hình vuông trong Python") is None
    assert parse_vision_voice_command("trước mặt bạn có gì đẹp không ở Hà Nội?") is None
    assert parse_sim3d_voice_motion("bạn có thích đi dạo không?") == {}
    assert parse_sim3d_voice_motion("Dạ vâng robot Lumi đang xoay sang trái trên mô phỏng 3D") == {}

    assert ConversationEngine._match_campus_location(
        "theo bạn vì sao đọc sách giấy vẫn có sức hút riêng trong thời đại số?",
        "theo ban vi sao doc sach giay van co suc hut rieng trong thoi dai so?",
    ) == (None, None)
    assert AIAgentEngine._is_weather_query("thời tiết ở sao hỏa như thế nào?", "thoi tiet o sao hoa nhu the nao?") is False
    assert LiveWeatherEngine.resolve_location("thời tiết Nghệ An hôm nay")["name"] == "Nghệ An"
    assert LiveWeatherEngine.resolve_location("thời tiết Sa Pa")["name"] == "Sa Pa"

    # 5. Điều khiển âm lượng nhạc & hỏi tên bài đang phát bằng giọng nói
    conv = ConversationEngine()
    sess = conv.get_or_create_session("test_vol_info_sess")
    sess.active_media = {"title": "Nơi Này Có Anh", "artist": "Sơn Tùng M-TP", "media_id": "abc", "playback_state": "playing"}

    r_vd = conv.process_turn(session_id="test_vol_info_sess", turn_id="v1", user_text="nhỏ nhạc lại", target_lang="vi")
    assert r_vd["intent"] == "media_volume_down"
    assert (r_vd.get("action") or {}).get("type") == "SET_MEDIA_VOLUME" and r_vd["action"]["delta"] < 0

    r_vu = conv.process_turn(session_id="test_vol_info_sess", turn_id="v2", user_text="to nhạc lên", target_lang="vi")
    assert r_vu["intent"] == "media_volume_up"
    assert (r_vu.get("action") or {}).get("type") == "SET_MEDIA_VOLUME" and r_vu["action"]["delta"] > 0

    # Khử đồng âm dấu thanh trong MultiTierIntentClassifier ("nhạc lại" != "nhắc lại", "dùng lại" != "dừng lại", "lắp lại" != "lặp lại")
    assert MultiTierIntentClassifier.classify("có thể dùng lại chai này không")["intent"] != "meta_stop"
    assert MultiTierIntentClassifier.classify("hướng dẫn lắp lại bàn phím cơ")["intent"] != "meta_repeat"

    r_ti = conv.process_turn(session_id="test_vol_info_sess", turn_id="v3", user_text="bài này tên gì", target_lang="vi")
    assert r_ti["intent"] == "media_track_info"
    assert "Nơi Này Có Anh" in r_ti["text"] and "Sơn Tùng" in r_ti["text"]


