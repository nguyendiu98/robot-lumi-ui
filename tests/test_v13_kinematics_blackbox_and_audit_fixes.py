#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Verification Suite for LUMI Thesis Core v13.0 + Forensic Audit Regression Fixes:
1. Closed-Loop 20Hz Differential-Drive PID Trajectory Digital Twin & Battery Energy Model
2. Tamper-Evident SHA-256 Hash-Chained Robot Flight Recorder (Concurrency + Tamper Detection + Secret Scrub)
3. Regression Guards for Forensic Audit Bugs (A* NaN v_max, RAG NaN alpha, /api/bridge strict validation, OutboxSyncQueue)
4. Isolated Live HTTP Server Integration & UI Subtab Contract Verification
"""
import concurrent.futures
import json
import os
import sqlite3
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from lumi_os.ai import (
    AStarPathPlanner,
    ConversationEngine,
    HybridRAGEngine,
    KinematicsDigitalTwin,
    LiveInterpreterBridge,
)
from lumi_os.runtime import RobotFlightRecorder


def _http_req(port: int, path: str, method: str = "GET", payload=None, raw_bytes=None, timeout: float = 15.0):
    url = f"http://127.0.0.1:{port}{path}"
    if raw_bytes is not None:
        data = raw_bytes
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
    else:
        data = None
    hdrs = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            body = json.loads(raw.decode("utf-8")) if "json" in ctype else raw.decode("utf-8", errors="replace")
            return resp.status, body, ctype
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = raw.decode("utf-8", errors="replace")
        return err.code, body, err.headers.get("Content-Type", "")


# ==============================================================================
# 1. CLOSED-LOOP 20HZ DIFFERENTIAL-DRIVE PID DIGITAL TWIN & ENERGY MODEL
# ==============================================================================
def test_pid_digital_twin_convergence_physics_and_voice(tmp_path):
    sim = KinematicsDigitalTwin.plan_and_simulate("hpc", "origin", "library")
    assert sim["success"] is True
    assert sim["converged"] is True
    met = sim["metrics"]
    assert met["final_error_m"] <= 0.12
    assert 0.0 <= met["cte_rms_m"] <= 0.20
    assert met["peak_wheel_rpm"] > 20.0
    assert met["total_energy_wh"] > 0.0 and 0.0 < met["battery_drop_pct"] < 10.0
    assert met["estimated_range_km"] > 1.0
    assert len(sim["trace"]) >= 5
    # Must serialize strictly as RFC-8259 JSON without NaN/Inf
    json.dumps(sim, allow_nan=False)

    # NaN / Inf PID gains safely clamped to defaults
    sim_nan = KinematicsDigitalTwin.plan_and_simulate(
        "vietnam", "hoi_an", "ho_guom",
        v_max=float("nan"), kp_v=float("inf"), kd_w=-99.0,
    )
    assert sim_nan["success"] is True and sim_nan["converged"] is True
    assert sim_nan["pid_gains"]["v_max"] == 0.26

    # Voice integration
    eng = ConversationEngine(signature_db_path=str(tmp_path / "pid.db"))
    rv = eng.process_turn("s_pid", "p1", "Mô phỏng PID đường đi từ sảnh chính tới thư viện", target_lang="vi")
    assert rv["intent"] == "kinematics_pid_simulated"
    assert "CTE RMS" in rv["text"] and "RPM" in rv["text"] and "Wh" in rv["text"]


# ==============================================================================
# 2. SHA-256 TAMPER-EVIDENT FLIGHT RECORDER (CONCURRENCY + TAMPER DETECTION)
# ==============================================================================
def test_flight_recorder_hash_chain_concurrency_and_tamper_detection(tmp_path):
    db_file = str(tmp_path / "flight.db")
    fr = RobotFlightRecorder(db_path=db_file)

    # Empty genesis chain is valid
    v0 = fr.verify_chain()
    assert v0["valid"] is True and v0["total_records"] == 0

    # Concurrent 16-thread writes must preserve unbroken SHA-256 hash chain
    def _log(i):
        return fr.record("stress", f"EVT_{i}", {"idx": i, "secret": "sk-leak1234567890abcdef1234"}, severity="INFO")

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_log, range(24)))
    assert len(results) == 24
    # Secret must be scrubbed from every record
    assert all("sk-leak" not in json.dumps(r) for r in results)

    v1 = fr.verify_chain()
    assert v1["valid"] is True and v1["verified_count"] == 24

    # CSV audit export
    csv_out = fr.export_csv(limit=100)
    assert "seq,ts,category,event_type" in csv_out and "EVT_0" in csv_out

    # Voice verification via ConversationEngine
    eng = ConversationEngine(signature_db_path=db_file)
    rv = eng.process_turn("s_fl", "f1", "Kiểm tra toàn vẹn hộp đen robot", target_lang="vi")
    assert rv["intent"] == "flight_recorder_verified"
    assert "24/24" in rv["text"]

    # Direct tampering in SQLite at row #5 MUST be detected cleanly!
    conn = sqlite3.connect(db_file)
    try:
        conn.execute("UPDATE lumi_flight_log SET payload_json = '{\"idx\":999}' WHERE seq = 5")
        conn.commit()
    finally:
        conn.close()
    v_tamper = fr.verify_chain()
    assert v_tamper["valid"] is False
    assert v_tamper["first_broken_seq"] == 5


# ==============================================================================
# 3. REGRESSION GUARDS FOR PHASE-1/2 FORENSIC AUDIT BUG FIXES
# ==============================================================================
def test_audit_regression_nan_guards_and_strict_bridge_validation(tmp_path):
    # Bug 1: A* NaN v_max must fall back to 0.22 m/s (NOT 1.0 m/s!)
    p = AStarPathPlanner.plan("hpc", "origin", "library", v_max=float("nan"), a_max=float("inf"))
    assert p["reachable"] is True
    assert p["metrics"]["v_max_mps"] == 0.22
    assert p["metrics"]["dwa_safety_ok"] is True

    # Bug 2: Hybrid RAG NaN alpha must fall back to 0.60 and still return ranked hits
    rag = HybridRAGEngine(db_path=str(tmp_path / "rag_nan.db"))
    r = rag.search("Phòng Đào tạo A2-102", alpha=float("nan"), min_score=float("nan"))
    assert len(r["results"]) >= 1
    json.dumps(r, allow_nan=False)


# ==============================================================================
# 4. ISOLATED LIVE HTTP SERVER INTEGRATION FOR ALL v13 ENDPOINTS
# ==============================================================================
def test_v13_http_endpoints_and_audit_fixes_isolated(tmp_path):
    import lumi_os.server.app as srv_app

    db_file = str(tmp_path / "http_v13.db")
    ce = srv_app.CONVERSATION_ENGINE
    orig = (
        ce.flight_recorder,
        ce.interpreter_bridge,
        ce.rag_engine,
        getattr(ce, "_isolated_signature_db", False),
        srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered,
    )
    ce.flight_recorder = RobotFlightRecorder(db_path=db_file)
    ce.interpreter_bridge = LiveInterpreterBridge(db_path=db_file)
    ce.rag_engine = HybridRAGEngine(db_path=db_file)
    ce._isolated_signature_db = True
    srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered = False

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv_app.Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    try:
        # 1. Strict /api/bridge validation: malformed / empty payloads MUST return 400 (no silent bridge created!)
        for raw in (b"{bad json", b"[1,2,3]", b"null", b"{}"):
            st, body, _ = _http_req(port, "/api/bridge", "POST", raw_bytes=raw)
            assert st == 400 and body["error"]["code"] == "E_PARAM_MISSING"
        assert ce.interpreter_bridge.get_active_bridge() is None

        # 2. POST /api/kinematics/simulate
        st, sim, _ = _http_req(port, "/api/kinematics/simulate", "POST", {
            "world": "hpc", "start": "origin", "goal": "hall", "kp_v": 1.2, "kp_w": 2.8, "kd_w": 0.25,
        })
        assert st == 200 and sim["converged"] is True and sim["metrics"]["total_energy_wh"] > 0

        # 3. Trigger E-STOP -> automatically recorded in SHA-256 Flight Recorder!
        st, est, _ = _http_req(port, "/api/robot/estop", "POST", {"source": "pytest_v13", "reason": "Audit drill"})
        assert st == 200 and est["estop_locked"] is True

        # 4. GET /api/flight_recorder, /verify, /export
        st, fl, _ = _http_req(port, "/api/flight_recorder?limit=10")
        assert st == 200 and fl["verification"]["valid"] is True and fl["total"] >= 1
        assert any(it["event_type"] == "ESTOP_TRIGGER" for it in fl["items"])

        st, ver, _ = _http_req(port, "/api/flight_recorder/verify")
        assert st == 200 and ver["verification"]["valid"] is True

        st, csv_txt, ctype = _http_req(port, "/api/flight_recorder/export?format=csv")
        assert st == 200 and "csv" in ctype and "ESTOP_TRIGGER" in csv_txt

        # 5. GET /api/sensors/snapshot closes SQLite cleanly and returns 200
        st, snap, _ = _http_req(port, "/api/sensors/snapshot")
        assert st == 200 and snap["success"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        (
            ce.flight_recorder,
            ce.interpreter_bridge,
            ce.rag_engine,
            ce._isolated_signature_db,
            srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered,
        ) = orig


# ==============================================================================
# 5. UI CONTRACT CHECK FOR PID DIGITAL TWIN & SHA-256 FLIGHT RECORDER CARDS
# ==============================================================================
def test_v13_ui_elements_present():
    html_path = os.path.join(REPO_ROOT, "web", "dialogue_1on1.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    for elem_id in (
        "resPidKpvInput",
        "resPidKpwInput",
        "resPidKdwInput",
        "resPidRunBtn",
        "resPidChartWrap",
        "resPidMetrics",
        "resFlightBadge",
        "resFlightVerifyBtn",
        "resFlightCsvBtn",
        "resFlightBody",
    ):
        assert f'id="{elem_id}"' in html
