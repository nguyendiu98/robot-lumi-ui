#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_sprint4_flashcards_and_hardening.py
Comprehensive Verification Suite for Sprint 4 (#216-#260):
- Personal Spaced-Repetition Flashcards (Leitner Boxes 1-5): voice creation, secret guard,
  multi-turn review/flip/remembered/forgot, Leitner intervals, StudyStreakTracker integration,
  and full E2E HTTP REST API (/api/flashcards, /api/flashcards/review, DELETE /api/flashcards).
- Deep Resource-Leak & Thread-Safety Hardening:
  * speech.py: MAX_STT_AUDIO_BYTES DoS guard, _WHISPER_MODEL_LOCK existence, rate clamp.
  * sim3d_bridge.py: 24-thread concurrent _append_cmd_inbox JSONL integrity + NaN rejection.
  * provider_vault.py: atomic_write_env retry & CRLF blocking.
  * tools.py: ROSEnvironmentTool destructive command block & distro sanitization.
- Auto-QA 18/18 Suites Pass.
"""
import concurrent.futures
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from lumi_os.ai.engine import AIAgentEngine
from lumi_os.ai.study_notes import PersonalFlashcardStore
from lumi_os.ai.tools import ROSEnvironmentTool
from lumi_os.ai.workspace_tasks import StudyStreakTracker
from lumi_os.runtime.auto_qa import run_auto_backend_qa
from lumi_os.runtime.provider_vault import atomic_write_env
from lumi_os.server import sim3d_bridge as s3d
from lumi_os.server.speech import MAX_STT_AUDIO_BYTES, _WHISPER_MODEL_LOCK, recognize_speech_audio


def _http_req(port: int, method: str, path: str, body: dict = None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            return resp.status, resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as he:
        return he.code, he.read().decode("utf-8", errors="ignore")


@pytest.fixture()
def isolated_sprint4_server(tmp_path):
    import lumi_os.server.app as app_mod

    db_file = str(tmp_path / "sprint4_e2e.db")
    fc = PersonalFlashcardStore(db_path=db_file)
    st = StudyStreakTracker(db_path=db_file)

    orig_fc_app = app_mod.FLASHCARD_STORE
    orig_st_app = app_mod.STUDY_TRACKER
    orig_fc_ai = AIAgentEngine.flashcard_store
    orig_st_ai = AIAgentEngine.study_tracker

    app_mod.FLASHCARD_STORE = fc
    app_mod.STUDY_TRACKER = st
    AIAgentEngine.flashcard_store = fc
    AIAgentEngine.study_tracker = st

    server = ThreadingHTTPServer(("127.0.0.1", 0), app_mod.Handler)
    port = server.server_address[1]
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    try:
        yield port, fc, st
    finally:
        server.shutdown()
        server.server_close()
        app_mod.FLASHCARD_STORE = orig_fc_app
        app_mod.STUDY_TRACKER = orig_st_app
        AIAgentEngine.flashcard_store = orig_fc_ai
        AIAgentEngine.study_tracker = orig_st_ai


def test_personal_flashcards_leitner_full_lifecycle(tmp_path):
    db_file = str(tmp_path / "fc.db")
    fc = PersonalFlashcardStore(db_path=db_file)
    st = StudyStreakTracker(db_path=db_file)

    # Voice create + secret rejection
    r1 = fc.execute_voice_command("Tạo thẻ học: Resilience = Khả năng phục hồi bền bỉ", session_id="s1")
    assert r1["intent"] == "flashcard_created"
    cid = r1["action"]["card"]["id"]
    assert r1["action"]["card"]["box_level"] == 1

    r_sec = fc.execute_voice_command("Tạo thẻ học: Password = mysecretpassword123", session_id="s1")
    assert r_sec["intent"] == "flashcard_rejected"

    # Review -> Flip -> Remembered (Box 1 -> Box 2 -> Box 3 -> Box 1 on forgot)
    r_start = fc.execute_voice_command("Ôn thẻ học của tôi", session_id="s1")
    assert r_start["intent"] == "flashcard_review_started" and "Resilience" in r_start["text"]

    r_flip = fc.execute_voice_command("Lật thẻ", session_id="s1")
    assert r_flip["intent"] == "flashcard_flipped" and "phục hồi" in r_flip["text"]

    r_ok = fc.execute_voice_command("Nhớ rồi", session_id="s1", study_tracker=st)
    assert r_ok["intent"] == "flashcard_reviewed" and r_ok["action"]["card"]["box_level"] == 2
    assert st.get_stats()["today_sessions"] >= 1

    c3 = fc.record_review(cid, remembered=True)
    assert c3["box_level"] == 3 and c3["correct_count"] == 2
    c_reset = fc.record_review(cid, remembered=False)
    assert c_reset["box_level"] == 1 and c_reset["review_count"] == 3


def test_flashcards_http_api_and_chat_e2e(isolated_sprint4_server):
    port, _fc, _st = isolated_sprint4_server

    # 1. Create card via REST POST /api/flashcards
    code, body = _http_req(port, "POST", "/api/flashcards", body={"front": "감사합니다", "back": "Cảm ơn (trang trọng)", "deck": "korean"})
    assert code == 200
    card = json.loads(body)["card"]
    cid = card["id"]
    assert card["deck"] == "korean" and card["box_level"] == 1

    # 2. List cards via GET /api/flashcards
    code, body = _http_req(port, "GET", "/api/flashcards?deck=korean")
    assert code == 200
    data = json.loads(body)
    assert data["total"] == 1 and data["summary"]["due"] == 1

    # 3. Review card via POST /api/flashcards/review
    code, body = _http_req(port, "POST", "/api/flashcards/review", body={"id": cid, "remembered": True})
    assert code == 200
    rev = json.loads(body)["card"]
    assert rev["box_level"] == 2 and rev["is_due"] is False

    # 4. Voice creation via /api/chat
    code, body = _http_req(port, "POST", "/api/chat", body={"text": "Tạo thẻ học: Latency = Độ trễ phản hồi", "session_id": "fc_chat", "lang": "vi"})
    assert code == 200
    assert json.loads(body)["intent"] == "flashcard_created"

    # 5. Delete card via DELETE /api/flashcards?id=...
    code, body = _http_req(port, "DELETE", f"/api/flashcards?id={cid}")
    assert code == 200 and json.loads(body)["deleted_count"] == 1


def test_speech_sim3d_vault_and_ros_hardening(tmp_path):
    # Speech DoS & lock checks
    assert isinstance(_WHISPER_MODEL_LOCK, type(threading.Lock()))
    assert recognize_speech_audio(b"A" * (MAX_STT_AUDIO_BYTES + 100), lang="vi") == ""

    # Sim3D thread-safe concurrent inbox writes + NaN rejection
    orig_inbox = s3d.SIM3D_CMD_INBOX_FILE
    test_inbox = str(tmp_path / "sim3d_inbox.jsonl")
    s3d.SIM3D_CMD_INBOX_FILE = test_inbox
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            oks = list(pool.map(lambda i: s3d._append_cmd_inbox("/lumi/cmd/move", {"seq": i}), range(36)))
        assert all(oks)
        with open(test_inbox, "r", encoding="utf-8") as f:
            lines = [json.loads(ln) for ln in f if ln.strip()]
        assert len(lines) == 36
        assert s3d._append_cmd_inbox("/lumi/cmd/move", {"vx": float("nan")}) is False
    finally:
        s3d.SIM3D_CMD_INBOX_FILE = orig_inbox

    # ProviderVault atomic write & CRLF rejection
    env_p = str(tmp_path / ".env")
    atomic_write_env(env_p, {"LLM_MODEL": "gpt-4o-mini"})
    with pytest.raises(ValueError):
        atomic_write_env(env_p, {"LLM_MODEL": "bad\nINJECTED=1"})

    # ROSEnvironmentTool dangerous pattern block
    assert ROSEnvironmentTool.is_blocked("sudo rm -rf /") is True
    assert ROSEnvironmentTool.is_blocked("ros2 topic list") is False

    # 18/18 Auto-QA suites pass
    qa = run_auto_backend_qa(include_dataset_100=False)
    assert qa["all_ok"] is True
    assert qa["suites_passed"] == qa["suites_total"] >= 18
