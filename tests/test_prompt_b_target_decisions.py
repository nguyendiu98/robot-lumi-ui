"""Deterministic Acceptance Tests for Approved TARGET_DECISION.md DO Items (Prompt B)."""
import json
import os
import sqlite3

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



