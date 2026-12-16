"""Deterministic Acceptance Tests for Approved TARGET_DECISION.md DO Items (Prompt B)."""
import json
import os
import sqlite3

import pytest

from lumi_os.runtime.kiosk_extensions import (
    HandoffTicketStore,
    SessionFeedbackStore,
    build_estop_escalation_notice,
    build_offline_status_snapshot,
)
from lumi_os.runtime.training import TrainingEngine

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_d2_training_runs_ui_and_routes_removed_sqlite_tables_preserved(tmp_path):
    """Phase D-2 (#5e): Drop Training Runs UI & HTTP endpoints while preserving SQLite tables."""
    db_file = str(tmp_path / "training_audit.db")
    engine = TrainingEngine(root_dir=ROOT_DIR, db_path=db_file)
    assert engine is not None

    conn = sqlite3.connect(db_file)
    try:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
    finally:
        conn.close()

    # Audit/history tables must remain intact in SQLite schema
    assert "TrainingRuns" in tables
    assert "TrainingRunCases" in tables
    assert "LearnedKnowledge" in tables
    assert "AutoReviewQueue" in tables

    # HTTP routes and UI controls for Training Runs must be removed
    app_py = open(os.path.join(ROOT_DIR, "lumi_os", "server", "app.py"), encoding="utf-8").read()
    app_js = open(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-app.js"), encoding="utf-8").read()
    assert "'/api/training/runs'" not in app_py
    assert "'/api/training/run'" not in app_py
    assert "/api/training/runs" not in app_js
    assert "/api/training/run" not in app_js
    assert "runTrainingRoundBtn" not in app_js
    # Core knowledge & review queue endpoints remain intact
    assert "'/api/training/review_queue'" in app_py
    assert "'/api/training/knowledge'" in app_py


def test_c1_audio_params_5_languages_schema_and_tts_profiles():
    """Phase C-1 (#8): Explicit 5-language metadata & voice profiles in config/audio_params.json."""
    cfg_path = os.path.join(ROOT_DIR, "config", "audio_params.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)

    expected_langs = ["vi", "en", "zh", "ko", "ja"]
    assert cfg["default_language"] == "vi"
    assert cfg["supported_languages"] == expected_langs
    assert set(cfg["optional_cloud_tts_providers"]) == {"vbee", "fpt"}
    assert "audio_io" in cfg and "tts_engine" in cfg

    voices = cfg["language_voices"]
    prosody = cfg["tts_engine"]["prosody"]
    for lang in expected_langs:
        assert lang in voices, f"Missing language_voices[{lang}]"
        assert voices[lang].get("female_cloud")
        assert voices[lang].get("male_cloud")
        assert voices[lang].get("offline_model")
        assert lang in prosody, f"Missing tts_engine.prosody[{lang}]"


def test_s1_mosquitto_mqtt_auth_and_acl_hardened_for_campus_lan():
    """Phase S-1 (#4c): Mosquitto forbids allow_anonymous true and enforces password_file + acl_file."""
    conf_path = os.path.join(ROOT_DIR, "infra", "mosquitto", "mosquitto.conf")
    acl_path = os.path.join(ROOT_DIR, "infra", "mosquitto", "acl.conf")
    compose_path = os.path.join(ROOT_DIR, "infra", "docker-compose.yml")

    conf = open(conf_path, encoding="utf-8").read()
    acl = open(acl_path, encoding="utf-8").read()
    compose = open(compose_path, encoding="utf-8").read()

    assert "allow_anonymous false" in conf
    assert "allow_anonymous true" not in conf
    assert "password_file /etc/mosquitto/passwd" in conf
    assert "acl_file /etc/mosquitto/acl.conf" in conf

    assert "user lumi-01" in acl
    assert "user laravel" in acl
    assert "user kiosk" in acl
    assert "topic write lumi/lumi-01/cmd/say" in acl

    assert "./mosquitto/acl.conf:/etc/mosquitto/acl.conf:ro" in compose


def test_s2_no_hardcoded_demo_admin_token_fallback_uses_csprng():
    """Phase S-2 (#4b): Reject predictable lumi_demo_admin_token fallback on campus LAN."""
    app_py = open(os.path.join(ROOT_DIR, "lumi_os", "server", "app.py"), encoding="utf-8").read()
    assert 'or "lumi_demo_admin_token"' not in app_py
    assert "secrets.token_urlsafe(24)" in app_py
    assert "_WEAK_PLACEHOLDER_TOKENS" in app_py


def test_f1_offline_status_snapshot_and_5lang_hero_tag(tmp_path):
    """Phase F-1 (P0 #7): Deterministic offline/online readiness snapshot with 5-lang labels."""
    kb_csv = tmp_path / "kb_seed.csv"
    kb_csv.write_text("id,q,a\n1,hello,world\n", encoding="utf-8")
    wav_dir = tmp_path / "audio_fixed"
    wav_dir.mkdir()
    for idx in range(6):
        (wav_dir / f"sample_{idx}.wav").write_bytes(b"RIFF0000WAVE")

    class _FakeSupervisor:
        def __init__(self, cloud_ready: bool):
            self.kb_csv_path = str(kb_csv)
            self.audio_fixed_dir = str(wav_dir)
            self._cloud = cloud_ready

        def discover_capabilities(self, force_refresh: bool = False):
            return {"cloud_llm": {"ready": self._cloud}, "local_llm": {"ready": False}}

    off_snap = build_offline_status_snapshot(_FakeSupervisor(False), kb_entries_count=49)
    assert off_snap["mode"] == "OFFLINE_AUTONOMOUS"
    assert off_snap["offline_ready"] is True
    assert off_snap["labels"]["vi"] == "5 ngôn ngữ · Tự chủ Ngoại tuyến"
    assert set(off_snap["labels"].keys()) == {"vi", "en", "zh", "ko", "ja"}

    on_snap = build_offline_status_snapshot(_FakeSupervisor(True), kb_entries_count=49)
    assert on_snap["mode"] == "ONLINE_HYBRID"
    assert on_snap["labels"]["en"] == "5 Languages · Online AI"


def test_f2_estop_safety_escalation_5_languages():
    """Phase F-2 (P1 #12): E-STOP safety escalation confirms staff notification in all 5 languages."""
    for lang in ("vi", "en", "zh", "ko", "ja"):
        esc = build_estop_escalation_notice(lang=lang, event_id="estop_1700000000")
        assert esc["staff_notified"] is True
        assert esc["event_id"] == "estop_1700000000"
        assert esc["lang"] == lang
        assert len(esc["banner_text"]) > 15
        assert len(esc["unlock_label"]) >= 4
    fallback = build_estop_escalation_notice(lang="fr", event_id="estop_99")
    assert fallback["lang"] == "vi"


def test_f3_accessibility_mode_module_and_48px_touch_targets():
    """Phase F-3 (P0 #5): Isolated lumi-a11y.js 5-language support and >= 48px touch CSS."""
    a11y_js = open(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-a11y.js"), encoding="utf-8").read()
    css = open(os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css"), encoding="utf-8").read()
    dialogue_html = open(os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"), encoding="utf-8").read()
    kiosk_html = open(os.path.join(ROOT_DIR, "web", "kiosk.html"), encoding="utf-8").read()

    for lang in ("vi:", "en:", "zh:", "ko:", "ja:"):
        assert lang in a11y_js
    assert "<svg" not in a11y_js
    assert 'html[data-a11y="large"]' in css
    assert "min-height: 48px;" in css
    assert 'id="a11yToggleBtn"' in dialogue_html
    assert 'id="kioskA11yBtn"' in kiosk_html
    assert "lumi-a11y.js" in dialogue_html and "lumi-a11y.js" in kiosk_html


def test_f4_zero_pii_session_feedback_store_idempotency_and_bounds(tmp_path):
    """Phase F-4 (P0 #6): Zero-PII SessionFeedback enforces bounds (1..5), SHA-256 hash, and idempotency."""
    store = SessionFeedbackStore(db_path=str(tmp_path / "feedback.db"))

    # Boundary rejections
    with pytest.raises(ValueError):
        store.record_feedback("sess_raw_user_123", 0)
    with pytest.raises(ValueError):
        store.record_feedback("sess_raw_user_123", 6)
    with pytest.raises(ValueError):
        store.record_feedback("sess_raw_user_123", True)

    # First write + duplicate idempotency check
    r1 = store.record_feedback(
        "sess_raw_user_123", 5, lang="vi", mode="qa", source="kiosk", idempotency_key="idem_fb_1"
    )
    assert r1["success"] is True and r1["duplicate"] is False
    assert "sess_raw_user_123" not in r1["item"]["session_hash"]

    r_dup = store.record_feedback(
        "sess_raw_user_123", 1, lang="vi", mode="qa", source="kiosk", idempotency_key="idem_fb_1"
    )
    assert r_dup["duplicate"] is True
    assert r_dup["item"]["rating"] == 5

    store.record_feedback("sess_2", 3, lang="en", mode="translate", source="web", idempotency_key="idem_fb_2")
    summary = store.get_summary()
    assert summary["total"] == 2
    assert summary["avg_rating"] == 4.0
    assert summary["distribution"]["5"] == 1 and summary["distribution"]["3"] == 1


def test_f5_human_handoff_ticket_store_csprng_idempotency_and_5lang(tmp_path):
    """Phase F-5 (P0 #1): Offline-first HandoffTickets queue with CSPRNG codes and 5-lang notices."""
    store = HandoffTicketStore(db_path=str(tmp_path / "handoff.db"))

    r1 = store.create_ticket(
        reason="Cần hướng dẫn thủ tục nhập học",
        lang="vi",
        location="Kiosk Sảnh A1",
        idempotency_key="idem_ho_1",
    )
    assert r1["success"] is True and r1["duplicate"] is False
    code1 = r1["ticket"]["ticket_code"]
    assert code1.startswith("HO-") and len(code1) == 9
    assert code1 in r1["message"]

    # Idempotency check
    r_dup = store.create_ticket(reason="Gửi trùng", lang="vi", idempotency_key="idem_ho_1")
    assert r_dup["duplicate"] is True
    assert r_dup["ticket"]["ticket_code"] == code1

    # Empty reason fallback & 5-language support
    for lang in ("en", "zh", "ko", "ja"):
        rl = store.create_ticket(reason="", lang=lang)
        assert rl["ticket"]["ticket_code"].startswith("HO-")
        assert rl["ticket"]["ticket_code"] in rl["message"]

    listed = store.list_tickets(status="OPEN")
    assert listed["total"] == 5

    ho_js = open(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-handoff.js"), encoding="utf-8").read()
    assert "<svg" not in ho_js








