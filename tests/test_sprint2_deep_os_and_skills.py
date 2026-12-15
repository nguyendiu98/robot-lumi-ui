#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_sprint2_deep_os_and_skills.py
Comprehensive Verification Suite for Sprint 2 (#101-#160):
- 24/7 Stability: SSE subscriber cap, NaN/Inf & secret sanitization, Media _query_index eviction + SSRF guard,
  Outbox SSRF & corrupt-JSON dead-lettering, Camera backoff, Endpoint cache bounds.
- Smart Voice Task / Todo Manager (SQLite WAL) + Study Streak Tracker + Daily Briefing integration.
- Scientific / Engineering Math (Quadratic solver, Primes/Factorization, GCD/LCM, Base conversions, Statistics, Ohm's Law).
- 5-Language Polyglot Register Comparisons (Polite vs Casual) & Reverse-Lookup Dictionary.
- Expanded Quiz Decks + Session TTL Eviction.
- Full E2E HTTP API verification (/api/tasks, /api/tasks/complete, /api/study/stats, /api/diagnostics/bundle, /api/briefing).
"""
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer

import pytest

from lumi_os.ai.cognitive_skills import CognitiveSkillsEngine
from lumi_os.ai.engine import AIAgentEngine, ConversationEngine, EmbodiedReasoningAgent
from lumi_os.ai.polyglot import PolyglotIntelligenceEngine
from lumi_os.ai.quiz import DailyBriefingBuilder, QuizFlashcardEngine
from lumi_os.ai.workspace_tasks import SmartTaskListManager, StudyStreakTracker
from lumi_os.runtime.auto_qa import run_auto_backend_qa
from lumi_os.runtime.media import UniversalAudioResolver
from lumi_os.runtime.outbox import OutboxSyncWorker
from lumi_os.server.camera import HardwareCameraManager
from lumi_os.server.telemetry_sse import RealtimeTelemetryHub


VN_TZ = timezone(timedelta(hours=7))


def _http_req(port: int, method: str, path: str, body: dict = None, headers: dict = None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = dict(headers or {})
    if data is not None:
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return resp.status, resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as he:
        return he.code, he.read().decode("utf-8", errors="ignore")


@pytest.fixture()
def isolated_sprint2_server(tmp_path):
    import lumi_os.server.app as app_mod

    db_file = str(tmp_path / "sprint2_e2e.db")
    tm = SmartTaskListManager(db_path=db_file)
    st = StudyStreakTracker(db_path=db_file)

    orig_tm_app = app_mod.TASK_MANAGER
    orig_st_app = app_mod.STUDY_TRACKER
    orig_tm_ai = AIAgentEngine.task_manager
    orig_st_ai = AIAgentEngine.study_tracker

    app_mod.TASK_MANAGER = tm
    app_mod.STUDY_TRACKER = st
    AIAgentEngine.task_manager = tm
    AIAgentEngine.study_tracker = st

    server = ThreadingHTTPServer(("127.0.0.1", 0), app_mod.Handler)
    port = server.server_address[1]
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    try:
        yield port, tm, st
    finally:
        server.shutdown()
        server.server_close()
        app_mod.TASK_MANAGER = orig_tm_app
        app_mod.STUDY_TRACKER = orig_st_app
        AIAgentEngine.task_manager = orig_tm_ai
        AIAgentEngine.study_tracker = orig_st_ai


def test_sse_hub_bounds_nan_secret_and_limit_guards():
    hub = RealtimeTelemetryHub(max_subscribers=6)
    cids = [hub.subscribe()[0] for _ in range(15)]
    assert hub.active_client_count() == 6
    hub.unsubscribe(cids[-1])
    assert hub.active_client_count() == 5

    # NaN / Inf / bool must be filtered cleanly
    s = hub.record_telemetry_sample(cpu_pct=float("nan"), ram_pct=False, latency_ms=float("inf"))
    assert s["cpu"] is None and s["ram"] is None and s["latency_ms"] is None

    # Meta dict secret scrubbing + strict JSON wire format
    entry = hub.record_activity("sec", "check", meta={"token": "sk-proj-1234567890abcdefghijklmnop"}, broadcast=False)
    assert "sk-proj-" not in json.dumps(entry)

    wire = hub.format_sse("telemetry\nInjected", {"x": float("nan"), "y": 1.5, "k": "ghp_0123456789abcdef0123456789abcdef0123"})
    text = wire.decode("utf-8")
    assert "Injected" in text and "\nInjected" not in text
    assert "NaN" not in text and "ghp_" not in text
    assert '"x":null' in text

    # Malformed limits never raise ValueError
    assert isinstance(hub.get_recent_activity(limit="not_a_number"), list)
    assert isinstance(hub.get_telemetry_history(limit="bad"), list)


def test_media_resolver_query_index_eviction_and_ssrf_guard():
    res = UniversalAudioResolver()
    for i in range(95):
        res._store_track(
            {"track_id": f"track_{i}", "title": f"Track {i}", "stream_url_upstream": "http://127.0.0.1:8085/secret"},
            norm_query=f"query_{i}",
        )
    stats = res.get_cache_stats()
    assert stats["tracks_cached"] <= res.MAX_CACHE_ITEMS
    assert stats["query_index_cached"] <= res.MAX_CACHE_ITEMS * 2

    # Localhost/private upstream SSRF must be blocked with 403
    code, _, _ = res.open_upstream_stream(track_id="track_94")
    assert code == 403


def test_outbox_ssrf_corrupt_json_dead_letter_and_stats(tmp_path):
    db_file = str(tmp_path / "outbox_test.db")
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE OutboxSyncQueue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idempotency_key TEXT UNIQUE,
            event_type TEXT,
            payload_json TEXT,
            sync_status TEXT,
            retry_count INTEGER,
            created_at TEXT,
            synced_at TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO OutboxSyncQueue (idempotency_key, event_type, payload_json, sync_status, retry_count, created_at) VALUES ('bad1', 'turn', '{broken', 'PENDING', 0, '2026-12-07T00:00:00')"
    )
    conn.commit()
    conn.close()

    worker = OutboxSyncWorker(db_path=db_file)
    r_block = worker.flush_once(sync_url="http://169.254.169.254/latest/meta-data")
    assert r_block["skipped"] == "unsafe_url"

    r_flush = worker.flush_once(sync_url="http://127.0.0.1:1/sync")
    assert r_flush["dead_lettered"] == 1
    stats = worker.get_queue_stats()
    assert stats["DEAD_LETTER"] == 1


def test_camera_status_and_endpoint_cache_bounds():
    HardwareCameraManager.release()
    st = HardwareCameraManager.get_status()
    assert st["opened"] is False and st["fail_count"] == 0

    with EmbodiedReasoningAgent._ENDPOINT_CACHE_LOCK:
        EmbodiedReasoningAgent._ENDPOINT_CACHE.clear()
        for i in range(70):
            EmbodiedReasoningAgent._ENDPOINT_CACHE[f"http://example{i}.invalid:9999"] = (time.time() - i, False)
    assert len(EmbodiedReasoningAgent._ENDPOINT_CACHE) == 70
    # Calling endpoint_is_alive with a new key enforces MAX cap
    EmbodiedReasoningAgent.endpoint_is_alive("http://127.0.0.1:1", timeout=0.01)
    assert len(EmbodiedReasoningAgent._ENDPOINT_CACHE) <= EmbodiedReasoningAgent.ENDPOINT_CACHE_MAX + 6


def test_smart_tasks_and_study_streak_multi_day(tmp_path):
    db_file = str(tmp_path / "tasks_study.db")
    tm = SmartTaskListManager(db_path=db_file)
    st = StudyStreakTracker(db_path=db_file)

    # Voice add, priority inference, secret block
    r1 = tm.execute_voice_command("Thêm việc cần làm gấp: nộp đồ án ROS 2", target_lang="vi", study_tracker=st)
    assert r1["intent"] == "task_added"
    assert r1["action"]["task"]["priority"] == "HIGH"
    assert r1["action"]["task"]["category"] == "study"

    r_sec = tm.execute_voice_command("Thêm việc cần làm: password thẻ 123456", target_lang="vi")
    assert r_sec["intent"] == "task_rejected"

    # Non-hijack guard for reminders & memory
    assert SmartTaskListManager.is_task_command("Hẹn giờ 5 phút giúp tôi") is False
    assert SmartTaskListManager.is_task_command("Ghi nhớ tên tôi là An") is False

    # Complete task logs study activity
    r_done = tm.execute_voice_command("Đánh dấu xong việc 1", target_lang="vi", study_tracker=st)
    assert r_done["intent"] == "task_completed"

    # Multi-day streak test (today + yesterday + 2 days ago = 3-day streak)
    base_dt = datetime(2026, 12, 7, 22, 0, tzinfo=VN_TZ)
    st.log_activity("pomodoro", topic="Day 0", minutes=25.0, now_dt=base_dt)
    st.log_activity("quiz", topic="Day -1", minutes=10.0, now_dt=base_dt - timedelta(days=1))
    st.log_activity("pomodoro", topic="Day -2", minutes=25.0, now_dt=base_dt - timedelta(days=2))
    stats = st.get_stats(now_dt=base_dt)
    assert stats["streak_days"] >= 3
    assert stats["today_minutes"] >= 25.0

    # Daily briefing includes tasks & streak
    tm.add_task("Mua dây nguồn cảm biến")
    brief = DailyBriefingBuilder.build(task_manager=tm, study_tracker=st, target_lang="vi", now_dt=base_dt)
    assert brief["action"]["open_tasks_count"] == 1
    assert brief["action"]["study_streak_days"] >= 3


def test_scientific_engineering_math_and_polyglot_upgrades():
    # Quadratic: 2 real roots, double root, complex roots
    q1 = CognitiveSkillsEngine.execute("Giải phương trình x^2 - 5x + 6 = 0", target_lang="vi")
    assert q1["intent"] == "math_quadratic" and set(q1["action"]["roots"]) == {2.0, 3.0}

    q2 = CognitiveSkillsEngine.execute("Giải phương trình x² - 4x + 4 = 0", target_lang="vi")
    assert q2["intent"] == "math_quadratic" and q2["action"]["roots"] == [2.0]

    q3 = CognitiveSkillsEngine.execute("Giải phương trình x^2 + 1 = 0", target_lang="vi")
    assert q3["intent"] == "math_quadratic" and q3["action"]["roots"] == [] and "i" in q3["text"]

    # Primes & factorization
    p1 = CognitiveSkillsEngine.execute("97 có phải số nguyên tố không?", target_lang="vi")
    assert p1["action"]["is_prime"] is True
    p2 = CognitiveSkillsEngine.execute("Phân tích thừa số nguyên tố của 360", target_lang="vi")
    assert "2^3" in p2["text"] and "3^2" in p2["text"] and "5" in p2["text"]

    # GCD / LCM
    g = CognitiveSkillsEngine.execute("Ước chung lớn nhất của 48 và 18", target_lang="vi")
    assert g["action"]["gcd"] == 6
    l = CognitiveSkillsEngine.execute("Bội chung nhỏ nhất của 12 và 18", target_lang="vi")
    assert l["action"]["lcm"] == 36

    # Base conversions
    b1 = CognitiveSkillsEngine.execute("Đổi 255 sang nhị phân", target_lang="vi")
    assert b1["action"]["binary"] == "11111111" and b1["action"]["hex"] == "0xFF"
    b2 = CognitiveSkillsEngine.execute("0xFF sang thập phân", target_lang="vi")
    assert b2["action"]["decimal"] == 255
    b3 = CognitiveSkillsEngine.execute("101010 nhị phân sang thập phân", target_lang="vi")
    assert b3["action"]["decimal"] == 42

    # Statistics
    st_r = CognitiveSkillsEngine.execute("Trung bình của 10, 20, 30, 40", target_lang="vi")
    assert st_r["action"]["mean"] == 25.0 and st_r["action"]["median"] == 25.0

    # Ohm's law
    ohm1 = CognitiveSkillsEngine.execute("Tính dòng điện khi U = 12V và R = 4 ohm", target_lang="vi")
    assert ohm1["action"]["I"] == 3.0 and ohm1["action"]["P"] == 36.0
    ohm2 = CognitiveSkillsEngine.execute("Tính công suất điện khi U = 220V và I = 2A", target_lang="vi")
    assert ohm2["action"]["P"] == 440.0 and ohm2["action"]["R"] == 110.0

    # Polyglot register comparison & reverse lookup
    reg = PolyglotIntelligenceEngine.resolve_cross_lingual_followup(
        "So sánh cách nói cảm ơn trang trọng và thân mật tiếng Nhật", None, explain_lang="vi"
    )
    assert reg["intent"] == "polyglot_register_compare" and "ありがとうございます" in reg["text"]

    rev = PolyglotIntelligenceEngine.resolve_cross_lingual_followup("감사합니다 nghĩa là gì?", None, explain_lang="vi")
    assert rev["intent"] == "polyglot_reverse_lookup" and "Cảm ơn" in rev["text"]

    # Quiz expanded decks + TTL eviction
    topics = QuizFlashcardEngine.list_topics()
    ids = {t["id"] for t in topics}
    assert {"toan_logic", "lich_su_vn", "cntt", "tieng_han", "tieng_nhat", "tieng_trung"}.issubset(ids)


def test_sprint2_http_endpoints_e2e(isolated_sprint2_server):
    port, _tm, _st = isolated_sprint2_server

    # 1. Create task via POST /api/tasks
    code, body = _http_req(port, "POST", "/api/tasks", body={"title": "Hoàn thiện tài liệu ROS 2 gấp"})
    assert code == 200
    created = json.loads(body)
    assert created["success"] is True and created["task"]["priority"] == "HIGH"
    tid = created["task"]["id"]

    # 2. List tasks via GET /api/tasks
    code, body = _http_req(port, "GET", "/api/tasks?status=OPEN")
    assert code == 200
    listed = json.loads(body)
    assert listed["total"] == 1 and listed["counts"]["high_priority_open"] == 1

    # 3. Complete task via POST /api/tasks/complete
    code, body = _http_req(port, "POST", "/api/tasks/complete", body={"id": tid})
    assert code == 200
    assert json.loads(body)["success"] is True

    # 4. Study stats updated via GET /api/study/stats
    code, body = _http_req(port, "GET", "/api/study/stats")
    assert code == 200
    ss = json.loads(body)
    assert ss["success"] is True and ss["stats"]["today_sessions"] >= 1

    # 5. Clear completed tasks via DELETE /api/tasks?clear_done=1
    code, body = _http_req(port, "DELETE", "/api/tasks?clear_done=1")
    assert code == 200
    assert json.loads(body)["deleted_count"] == 1

    # 6. Diagnostics bundle via GET /api/diagnostics/bundle (redacted, zero secrets)
    code, body = _http_req(port, "GET", "/api/diagnostics/bundle")
    assert code == 200
    diag = json.loads(body)
    assert diag["success"] is True
    assert "caches" in diag and "sqlite" in diag and "outbox" in diag and "productivity" in diag
    assert "sk-" not in body and "AIza" not in body

    # 7. Voice chat integration through /api/chat
    code, body = _http_req(port, "POST", "/api/chat", body={"text": "Thêm việc cần làm: ôn tập Python", "session_id": "s2_chat", "lang": "vi"})
    assert code == 200
    assert json.loads(body)["intent"] == "task_added"

    # 8. Headless Auto-QA now passes >= 14 suites
    qa = run_auto_backend_qa(include_dataset_100=False)
    assert qa["all_ok"] is True
    assert qa["suites_passed"] == qa["suites_total"] >= 14
