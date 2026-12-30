#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_v10_new_features_and_hardening.py
Comprehensive regression tests for:
- Round 2 Backend & HTTP Fuzzing Hardening (0 crashes on hostile JSON/NaN/types,
  /api/admin/backup str-return fix, per-city weather cache, Translate/Roleplay live LLM,
  Pedagogy null-safety)
- Round 3 Smart Reminders, Timers & Countdown Alarms (SQLite + Voice + REST + SSE due alerts)
- Round 4 Smart Unit & Academic GPA Converter + Persistent Personal User Memory & Secret Guard
- Round 5 Permanent Headless Auto-QA Engine & /api/diagnostics/self_test
"""
import json
import os
import subprocess
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer

import pytest

from lumi_os.ai import (
    AIAgentEngine,
    ConversationEngine,
    EmbodiedReasoningAgent,
    LearnerProfileManager,
    LiveWeatherEngine,
    PhoneticAssessmentEngine,
    ReminderTimerManager,
    RobotChoreographyEngine,
    SmartConverterEngine,
    UserMemoryStore,
)
from lumi_os.runtime.auto_qa import run_auto_backend_qa
from lumi_os.server import app as app_srv

VN_TZ = timezone(timedelta(hours=7))


def _http_req(port: int, method: str, path: str, body=None, headers=None, timeout: float = 8.0):
    url = f"http://127.0.0.1:{port}{path}"
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, (bytes, bytearray)):
            data = bytes(body)
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as he:
        return he.code, he.read().decode("utf-8", errors="replace")


@pytest.fixture()
def isolated_http_server(tmp_path, monkeypatch):
    """Spin up an isolated localhost LUMI HTTP server backed by temporary SQLite DBs."""
    monkeypatch.setenv("LUMI_TEST_MODE", "1")
    monkeypatch.setenv("LUMI_DISABLE_PREWARM", "1")

    rem_mgr = ReminderTimerManager(db_path=str(tmp_path / "reminders.db"))
    rem_mgr.register_due_callback(app_srv._on_reminder_due)
    mem_store = UserMemoryStore(db_path=str(tmp_path / "memory.db"))
    from lumi_os.ai.study_notes import PersonalFlashcardStore
    from lumi_os.ai.workspace_tasks import SmartTaskListManager, StudyStreakTracker
    task_mgr = SmartTaskListManager(db_path=str(tmp_path / "tasks.db"))
    study_trk = StudyStreakTracker(db_path=str(tmp_path / "study.db"))
    fc_store = PersonalFlashcardStore(db_path=str(tmp_path / "flashcards.db"))

    monkeypatch.setattr(app_srv, "REMINDER_MANAGER", rem_mgr)
    monkeypatch.setattr(app_srv, "USER_MEMORY", mem_store)
    monkeypatch.setattr(app_srv, "TASK_MANAGER", task_mgr)
    monkeypatch.setattr(app_srv, "STUDY_TRACKER", study_trk)
    monkeypatch.setattr(app_srv, "FLASHCARD_STORE", fc_store)
    monkeypatch.setattr(AIAgentEngine, "reminder_manager", rem_mgr)
    monkeypatch.setattr(AIAgentEngine, "user_memory", mem_store)
    monkeypatch.setattr(AIAgentEngine, "task_manager", task_mgr)
    monkeypatch.setattr(AIAgentEngine, "study_tracker", study_trk)
    monkeypatch.setattr(AIAgentEngine, "flashcard_store", fc_store)
    monkeypatch.setattr(app_srv.RUNTIME_SUPERVISOR, "backup_dir", str(tmp_path / "backups"))

    srv = ThreadingHTTPServer(("127.0.0.1", 0), app_srv.Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield port, rem_mgr, mem_store
    finally:
        srv.shutdown()
        srv.server_close()


# ==============================================================================
# 1. HTTP MALFORMED PAYLOAD / NaN / TYPE FUZZING HARDENING + BACKUP + WEATHER
# ==============================================================================

def test_http_hostile_payloads_never_crash_or_emit_nan(isolated_http_server):
    port, _rem, _mem = isolated_http_server

    chat_cases = [
        "[]",
        "null",
        '"hello"',
        "123",
        json.dumps({"text": 12345}),
        json.dumps({"text": "xin chào", "speed": "abc", "pitch": "xyz"}),
        json.dumps({"text": "xin chào", "speed": "NaN", "pitch": "Infinity"}),
        json.dumps({"text": "xin chào", "lang": None, "mode": ["bad"], "gender": 999}),
    ]
    for raw_body in chat_cases:
        code, resp_text = _http_req(port, "POST", "/api/chat", body=raw_body)
        assert code == 200, f"Unexpected HTTP {code} for {raw_body}: {resp_text[:200]}"
        # Strict JSON compliance: NaN/Infinity must never appear in response JSON
        parsed = json.loads(resp_text, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"Bad JSON constant {c}")))
        assert isinstance(parsed, dict)

    # Stream endpoint with non-dict JSON
    code, stream_body = _http_req(port, "POST", "/api/chat/stream", body="[]")
    assert code == 200
    assert "event: done" in stream_body

    # Validation 400 endpoints with non-dict JSON or invalid base64
    for path in ("/api/vision/chat", "/api/vision/telemetry", "/api/pedagogy/assessment"):
        code, body = _http_req(port, "POST", path, body="[]")
        assert code == 400, f"{path} returned {code}: {body}"

    # Removed Scira :3000 endpoints must return 404 (Phase D-1)
    scira_get_code, _ = _http_req(port, "GET", "/api/scira/status")
    assert scira_get_code == 404
    scira_post_code, _ = _http_req(port, "POST", "/api/scira/search", body={"query": "test"})
    assert scira_post_code == 404

    code, _ = _http_req(port, "POST", "/api/stt", body="[]")
    assert code == 400
    code, _ = _http_req(port, "POST", "/api/stt", body={"audio": "!!!not-valid-base64!!!"})
    assert code == 400

    # Face tracker with bad floats / NaN / Inf
    code, ft_body = _http_req(
        port,
        "POST",
        "/api/robot/face_tracker",
        body={"enabled": True, "face_x": "bad", "face_y": "NaN", "pan": "Infinity", "tilt": "-Infinity"},
    )
    assert code == 200
    ft_json = json.loads(ft_body, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    assert ft_json["success"] is True
    assert 15.0 <= ft_json["tracker"]["pan"] <= 165.0
    assert 30.0 <= ft_json["tracker"]["tilt"] <= 120.0


def test_admin_backup_endpoint_returns_valid_json_metadata(isolated_http_server):
    port, _rem, _mem = isolated_http_server
    tok = app_srv.get_active_admin_token()
    code, body = _http_req(port, "POST", "/api/admin/backup", body={}, headers={"X-Robot-Token": tok})
    assert code == 200, f"Backup failed with {code}: {body}"
    data = json.loads(body)
    assert data["success"] is True
    assert data["filename"].startswith("lumi_backup_")
    assert data["size_bytes"] > 0
    assert os.path.isfile(data["archive_path"])


def test_weather_cache_is_isolated_per_city(monkeypatch):
    app_srv.WEATHER_CACHE["by_city"].clear()
    app_srv.WEATHER_CACHE["data"] = None
    app_srv.WEATHER_CACHE["ts"] = 0.0

    def _fake_fetch(city):
        temps = {"hà nội": 22, "đà nẵng": 29, "tokyo": 11}
        c_low = str(city).strip().lower()
        return {"success": True, "location": city, "temp_c": temps.get(c_low, 25), "condition": "Nắng nhẹ"}

    monkeypatch.setattr(LiveWeatherEngine, "fetch_weather", classmethod(lambda cls, city="hà nội": _fake_fetch(city)))

    w_hn = app_srv.get_cached_weather("hà nội")
    w_dn = app_srv.get_cached_weather("đà nẵng")
    w_tk = app_srv.get_cached_weather("tokyo")
    assert w_hn["temp_c"] == 22
    assert w_dn["temp_c"] == 29
    assert w_tk["temp_c"] == 11


# ==============================================================================
# 2. TRANSLATE MODE, ROLEPLAY MODE & PEDAGOGY HARDENING
# ==============================================================================

def test_translate_and_roleplay_call_embodied_llm_properly(monkeypatch):
    eng = ConversationEngine()

    def _fake_llm(cls, prompt, target_lang="vi", support_lang="vi", session=None, context=None):
        if "Dịch chính xác" in prompt:
            return {"text": "I had a wonderful day at school today.", "source": "live_llm"}
        return {"text": "Welcome! Could you share your student ID so I can issue your card?", "source": "live_llm"}

    monkeypatch.setattr(EmbodiedReasoningAgent, "generate_response", classmethod(_fake_llm))

    tr = eng.process_turn("tr_sess", "t1", "Hôm nay tôi đi học rất vui", target_lang="vi", mode="translate", translate_to="en")
    assert tr["source"] == "translate_llm"
    assert "wonderful day" in tr["text"]

    rp = eng.process_turn("rp_sess", "t2", "Hello, I need a library card", target_lang="en", mode="roleplay", scenario="library_card")
    assert rp["source"] == "roleplay_llm"
    assert "student ID" in rp["text"]


def test_translate_expanded_offline_phrasebook_and_pedagogy_null_safety(monkeypatch):
    monkeypatch.setenv("LUMI_TEST_MODE", "1")
    eng = ConversationEngine()
    tr = eng.process_turn("tr_off", "t1", "xin lỗi", target_lang="vi", mode="translate", translate_to="ja")
    assert tr["source"] == "translate_offline_phrasebook"
    assert "申し訳" in tr["text"]

    assert PhoneticAssessmentEngine.quick_evaluate(None, None)["detected"] is False
    assert RobotChoreographyEngine.generate_sequence(None)["success"] is False
    rec = LearnerProfileManager.record_assessment({"language": None, "score": "invalid"})
    assert rec["language"] == "vi"
    assert rec["score"] == 0
    LearnerProfileManager.reset_profile()


# ==============================================================================
# 3. SMART REMINDERS, TIMERS & COUNTDOWN ALARMS (VOICE + REST + SSE)
# ==============================================================================

def test_reminders_voice_lifecycle_and_due_trigger(tmp_path):
    mgr = ReminderTimerManager(db_path=str(tmp_path / "rem.db"))
    triggered = []
    mgr.register_due_callback(lambda item: triggered.append(item))

    ref = datetime(2026, 12, 7, 20, 0, 0, tzinfo=VN_TZ)

    # Relative Vietnamese timer
    r1 = mgr.execute_voice_command("hẹn giờ 5 phút pha trà", target_lang="vi", now_dt=ref)
    assert r1["intent"] == "reminder_created"
    assert "5 phút" in r1["text"]
    assert "pha trà" in r1["action"]["reminder"]["label"].lower()

    # Clock reminder earlier than now -> rolls over to tomorrow
    r2 = mgr.execute_voice_command("nhắc tôi lúc 7 giờ sáng uống thuốc", target_lang="vi", now_dt=ref)
    assert r2["intent"] == "reminder_created"
    assert "ngày mai" in r2["text"]

    # English timer
    r3 = mgr.execute_voice_command("set a timer for 30 seconds stretch", target_lang="en", now_dt=ref)
    assert r3["intent"] == "reminder_created"
    assert "30 seconds" in r3["text"]

    # List active
    r_list = mgr.execute_voice_command("xem danh sách hẹn giờ", target_lang="vi", now_dt=ref)
    assert r_list["action"]["count"] == 3

    # Trigger only the 30-second timer when advancing +45s
    due = mgr.check_due_now(now_ts=(ref + timedelta(seconds=45)).timestamp())
    assert len(due) == 1
    assert len(triggered) == 1
    assert triggered[0]["status"] == "TRIGGERED"

    # Cancel by keyword
    r_ck = mgr.execute_voice_command("hủy hẹn giờ pha trà", target_lang="vi", now_dt=ref)
    assert r_ck["action"]["cancelled_count"] == 1

    # Cancel remaining
    r_all = mgr.execute_voice_command("hủy tất cả hẹn giờ", target_lang="vi", now_dt=ref)
    assert r_all["action"]["cancelled_count"] == 1
    assert len(mgr.list_reminders(status="ACTIVE")) == 0

    # Strict non-hijacking
    assert not ReminderTimerManager.is_reminder_command("nhắc lại câu vừa rồi")
    assert not ReminderTimerManager.is_reminder_command("ngày này tuần sau là ngày bao nhiêu")
    assert not ReminderTimerManager.is_reminder_command("mở bài hát khác đi")


def test_reminders_http_api_and_tier0_non_hijack(isolated_http_server):
    port, rem_mgr, _mem = isolated_http_server

    # Voice chat command containing "đi ngủ" must NOT be hijacked by Tier-0 SLEEPY/ECO_STANDBY!
    code, body = _http_req(port, "POST", "/api/chat", body={"text": "nhắc tôi lúc 23:45 đi ngủ", "lang": "vi"})
    assert code == 200
    chat_res = json.loads(body)
    assert chat_res["source"] == "reminder_timer_engine"
    assert chat_res["intent"] == "reminder_created"
    assert "sim3d_action" not in chat_res

    # REST GET / POST / DELETE
    code, list_body = _http_req(port, "GET", "/api/reminders?status=ACTIVE")
    assert code == 200
    assert json.loads(list_body)["total"] >= 1

    code, post_body = _http_req(port, "POST", "/api/reminders", body={"label": "Họp nhóm", "duration_sec": 120})
    assert code == 200
    rid = json.loads(post_body)["reminder"]["id"]

    code, del_body = _http_req(port, "DELETE", f"/api/reminders?id={rid}")
    assert code == 200
    assert json.loads(del_body)["cancelled_count"] == 1


# ==============================================================================
# 4. SMART UNIT & ACADEMIC GPA CONVERTER + PERSISTENT PERSONAL USER MEMORY
# ==============================================================================

def test_smart_unit_and_gpa_converter_accuracy_and_non_hijack():
    assert "212" in SmartConverterEngine.resolve("100 độ C sang độ F")["text"]
    assert "0" in SmartConverterEngine.resolve("32°F sang °C")["text"]
    assert "2.048" in SmartConverterEngine.resolve("2 GB bằng bao nhiêu MB")["text"]
    assert "20" in SmartConverterEngine.resolve("72 km/h sang m/s")["text"]
    assert "1.609" in SmartConverterEngine.resolve("1 mile to meters", target_lang="en")["text"]
    assert "48" in SmartConverterEngine.resolve("đổi 2 ngày ra giờ")["text"]

    gpa1 = SmartConverterEngine.resolve("điểm 8.5 hệ 10 sang hệ 4 là bao nhiêu?")
    assert gpa1["intent"] == "gpa_conversion"
    assert "4.0" in gpa1["text"] and "A" in gpa1["text"]

    gpa2 = SmartConverterEngine.resolve("GPA 3.68 xếp loại gì?")
    assert gpa2["intent"] == "gpa_classification"
    assert "Xuất sắc" in gpa2["text"]

    # Non-hijack checks
    assert SmartConverterEngine.resolve("100 USD sang VND") is None
    assert SmartConverterEngine.resolve("tiến lên 2 mét") is None
    assert SmartConverterEngine.resolve("nhiệt độ Hà Nội hôm nay bao nhiêu độ C") is None
    assert SmartConverterEngine.resolve("5 kg sang km") is None


def test_user_memory_store_secret_guard_and_prompt_injection(isolated_http_server):
    port, _rem, mem_store = isolated_http_server

    # Voice save + recall through /api/chat
    code, b1 = _http_req(port, "POST", "/api/chat", body={"text": "ghi nhớ tên tôi là Hoàng Minh", "lang": "vi"})
    assert code == 200
    assert json.loads(b1)["intent"] == "memory_saved"

    code, b2 = _http_req(port, "POST", "/api/chat", body={"text": "tôi tên là gì?", "lang": "vi"})
    assert code == 200
    assert "Hoàng Minh" in json.loads(b2)["text"]

    # Prompt injection into EmbodiedReasoningAgent system prompt
    sys_prompt = EmbodiedReasoningAgent._build_natural_system_prompt("Tiếng Việt")
    assert "Hoàng Minh" in sys_prompt

    # Secret blocker via voice & REST
    code, b_sec = _http_req(port, "POST", "/api/chat", body={"text": "ghi nhớ mật khẩu ngân hàng là 99887766", "lang": "vi"})
    assert code == 200
    assert json.loads(b_sec)["intent"] == "memory_blocked_secret"

    code, b_api_sec = _http_req(port, "POST", "/api/memory", body={"key": "api", "value": "AIzaSySecretKey1234567890abcdef"})
    assert code == 400
    assert json.loads(b_api_sec)["error"]["code"] == "E_SECRET_BLOCKED"

    # REST GET / POST / DELETE
    code, b_post = _http_req(port, "POST", "/api/memory", body={"key": "major", "value": "Kỹ thuật Robot"})
    assert code == 200
    code, b_get = _http_req(port, "GET", "/api/memory")
    assert code == 200
    assert json.loads(b_get)["total"] == 2

    code, b_del = _http_req(port, "DELETE", "/api/memory?all=1")
    assert code == 200
    assert json.loads(b_del)["deleted_count"] == 2
    assert len(mem_store.list_memories()) == 0


# ==============================================================================
# 5. PERMANENT HEADLESS AUTO-QA & FRONTEND SSE REMINDER FRAME PARSING
# ==============================================================================

def test_headless_auto_qa_engine_and_http_endpoint(isolated_http_server):
    port, _rem, _mem = isolated_http_server

    direct = run_auto_backend_qa(include_dataset_100=False)
    failed_direct = [s for s in direct.get("suites", []) if not s.get("ok")]
    assert direct["all_ok"] is True, f"Failed QA suites: {failed_direct}"
    assert direct["suites_passed"] == direct["suites_total"] >= 12

    code, body = _http_req(port, "GET", "/api/diagnostics/self_test?fast=1", timeout=90.0)
    assert code == 200
    res = json.loads(body)
    failed_http = [s for s in res.get("suites", []) if not s.get("ok")]
    assert res["all_ok"] is True, f"Failed HTTP QA suites: {failed_http}"
    assert res["suites_passed"] == res["suites_total"] >= 12


def test_voice_quiz_flashcards_and_daily_briefing_http_and_chat(isolated_http_server):
    port, rem_mgr, mem_store = isolated_http_server

    # Topics endpoint
    code, tb = _http_req(port, "GET", "/api/quiz/topics")
    assert code == 200
    topics = json.loads(tb)["topics"]
    assert len(topics) >= 7

    # Stateful multi-turn voice quiz via /api/chat
    sid = "quiz_chat_e2e"
    code, q1 = _http_req(port, "POST", "/api/chat", body={"text": "chơi đố vui CNTT", "session_id": sid, "lang": "vi"})
    assert code == 200
    assert json.loads(q1)["intent"] == "quiz_started"

    code, q_hint = _http_req(port, "POST", "/api/chat", body={"text": "gợi ý", "session_id": sid, "lang": "vi"})
    assert code == 200
    assert json.loads(q_hint)["intent"] == "quiz_hint"

    code, q_ans = _http_req(port, "POST", "/api/chat", body={"text": "đáp án B", "session_id": sid, "lang": "vi"})
    assert code == 200
    ans_data = json.loads(q_ans)
    assert ans_data["intent"] == "quiz_answered"
    assert ans_data["action"]["correct"] is True

    code, q_stop = _http_req(port, "POST", "/api/chat", body={"text": "dừng đố vui", "session_id": sid, "lang": "vi"})
    assert code == 200
    assert json.loads(q_stop)["intent"] == "quiz_finished"

    # Daily Briefing integrating UserMemory + Active Reminder + Real-Time Clock
    mem_store.save_memory("user_name", "Dịu", category="identity")
    rem_mgr.create_reminder("Kiểm tra Robot Lumi", trigger_at=datetime.now(VN_TZ).timestamp() + 600)
    code, br = _http_req(port, "POST", "/api/chat", body={"text": "tóm tắt hôm nay", "lang": "vi"})
    assert code == 200
    br_data = json.loads(br)
    assert br_data["intent"] == "daily_briefing"
    assert "Dịu" in br_data["text"]
    assert "Kiểm tra Robot Lumi" in br_data["text"]

    code, br_api = _http_req(port, "GET", "/api/briefing?lang=vi")
    assert code == 200
    assert "Dịu" in json.loads(br_api)["text"]


def test_js_sse_module_parses_reminder_due_event():
    js_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "assets", "js", "lumi-sse.js")
    node_code = (
        f"const mod = require({json.dumps(js_path)});"
        "const out = mod.parseSseFrames('event: reminder_due\\ndata: {\"id\":7,\"label\":\"Uống nước\"}\\n\\n');"
        "if (!out.events.length || out.events[0].event !== 'reminder_due' || out.events[0].data.id !== 7) process.exit(2);"
        "const c = new mod.LumiRealtimeClient({ onReminderDue: () => {} });"
        "if (typeof c.onReminderDue !== 'function') process.exit(3);"
        "console.log('OK');"
    )
    proc = subprocess.run(["node", "-e", node_code], capture_output=True, text=True, timeout=10)
    assert proc.returncode == 0, f"Node test failed: {proc.stderr}"
    assert "OK" in proc.stdout


def test_5_language_independent_teaching_followup_and_dual_voice_tts(isolated_http_server):
    port, _rem, _mem = isolated_http_server
    import re
    from lumi_os.ai import detect_language

    # 1. Mixed-language carrier detection across all 5 languages
    assert detect_language("dạy tôi 1 câu tiếng hàn") == "vi"
    assert detect_language("Câu '안녕하세요' vừa rồi có nghĩa là gì vậy?") == "vi"
    assert detect_language("안녕하세요 nghĩa là gì vậy?") == "vi"
    assert detect_language("What does 'ありがとう' mean?") == "en"
    assert detect_language("베트남어로 'Xin chào'가 무슨 뜻이에요?") == "ko"
    assert detect_language("请问 'Cảm ơn' 是什么意思？") == "zh"
    assert detect_language("ベトナム語でありがとうは何と言いますか？") == "ja"

    # 2. Vietnamese user asks for Korean even if UI tab was 'ko' -> explains in VI + speaks KO natively!
    sid = "poly_vi_ko_e2e"
    code, b1 = _http_req(port, "POST", "/api/chat", body={"text": "dạy tôi 1 câu tiếng hàn", "lang": "ko", "session_id": sid})
    assert code == 200
    r1 = json.loads(b1)
    assert r1["detected_lang"] == "vi"
    assert re.search(r"[\uac00-\ud7a3]{2,}", r1["text"]), f"Missing Hangul in reply: {r1['text']}"
    seg_langs_1 = {s["lang"] for s in r1["speech_segments"]}
    assert "vi" in seg_langs_1 and "ko" in seg_langs_1, f"Missing dual-voice VI+KO segments: {r1['speech_segments']}"

    # 3. Follow-up: "câu vừa rồi là gì vậy?" explains the exact Korean phrase in Vietnamese!
    code, b2 = _http_req(port, "POST", "/api/chat", body={"text": "câu vừa rồi là gì vậy?", "lang": "vi", "session_id": sid})
    assert code == 200
    r2 = json.loads(b2)
    assert r2["detected_lang"] == "vi"
    assert r2["intent"] != "meta_repeat"
    taught_native = r1["action"]["native_phrase"]
    assert taught_native in r2["text"], f"Expected explanation of '{taught_native}', got: {r2['text']}"

    # 4. Ask for another Korean phrase -> never repeats previous one!
    code, b3 = _http_req(port, "POST", "/api/chat", body={"text": "cho mình câu khác đi", "lang": "vi", "session_id": sid})
    assert code == 200
    r3 = json.loads(b3)
    assert r3["action"]["native_phrase"] != taught_native

    # 5. Korean user asks to learn Vietnamese -> auto-detects Korean & speaks KO+VI!
    code, b4 = _http_req(port, "POST", "/api/chat", body={"text": "베트남어 한 문장 알려줘", "lang": "vi", "session_id": "poly_ko_vi"})
    assert code == 200
    r4 = json.loads(b4)
    assert r4["detected_lang"] == "ko"
    seg_langs_4 = {s["lang"] for s in r4["speech_segments"]}
    assert "ko" in seg_langs_4 and "vi" in seg_langs_4

    # 6. English user asks to learn Japanese -> auto-detects English & speaks EN+JA!
    code, b5 = _http_req(port, "POST", "/api/chat", body={"text": "Teach me a Japanese sentence", "lang": "vi", "session_id": "poly_en_ja"})
    assert code == 200
    r5 = json.loads(b5)
    assert r5["detected_lang"] == "en"
    seg_langs_5 = {s["lang"] for s in r5["speech_segments"]}
    assert "en" in seg_langs_5 and "ja" in seg_langs_5


def test_anti_repetition_media_replies_and_js_no_filler_on_manual_or_mp3(isolated_http_server):
    port, _rem, _mem = isolated_http_server
    # Consecutive random MP3 / next-track requests must vary instead of saying 1 identical line
    replies = []
    for i in range(3):
        code, body = _http_req(port, "POST", "/api/chat", body={"text": "mở bài nhạc ngẫu nhiên", "session_id": "anti_rep_mp3", "lang": "vi"})
        assert code == 200
        replies.append(json.loads(body)["text"])
    assert len(set(replies)) >= 2, f"MP3 replies repeated identically: {replies}"

    # Node.js check: manual text input & MP3 commands NEVER schedule boring filler WAV timer!
    js_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "assets", "js", "lumi-autonomous.js")
    node_code = (
        f"const mod = require({json.dumps(js_path)});"
        "const fsm = new mod.AutonomousVoiceFSM({ onFinalUtterance: () => {} });"
        "fsm.beginProcessingTurn('dạy tôi 1 câu tiếng hàn', { source: 'manual' });"
        "if (fsm._fillerTimer !== null) process.exit(2);"
        "fsm.beginProcessingTurn('mở bài nhạc mp3', { source: 'voice' });"
        "if (fsm._fillerTimer !== null) process.exit(3);"
        "fsm.destroy();"
        "console.log('NO_FILLER_SPAM_OK');"
    )
    proc = subprocess.run(["node", "-e", node_code], capture_output=True, text=True, timeout=10)
    assert proc.returncode == 0, f"Node filler test failed: {proc.stderr}"
    assert "NO_FILLER_SPAM_OK" in proc.stdout
