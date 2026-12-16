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
