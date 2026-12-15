"""Comprehensive HTTP integration & regression tests for legacy_standalone/server.py & intelligence.py (v9.0)."""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

os.environ["LUMI_DISABLE_PREWARM"] = "1"
os.environ["LUMI_DISABLE_RATE_LIMIT"] = "1"

import legacy_standalone.server as srv  # noqa: E402
from legacy_standalone.campus_kb import CAMPUS_LOCATIONS  # noqa: E402


@pytest.fixture(scope="module")
def live_server_url():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
    httpd.server_close()


def _admin_headers(extra=None):
    h = {"X-Robot-Token": srv.get_active_admin_token()}
    if extra:
        h.update(extra)
    return h


def _http_req(url, method="GET", body=None, headers=None):
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = body
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as he:
        return he.code, dict(he.headers), he.read()


def test_root_resolves_repo_and_serves_modular_web_assets(live_server_url):
    for path, expected_sub in [
        ("/dialogue_1on1.html", b"lumi-design-system.css"),
        ("/kiosk.html", b"dialogue_1on1.html?kiosk=1"),
        ("/assets/css/lumi-design-system.css", b"--bg-canvas"),
        ("/assets/js/lumi-ui-store.js", b"LumiUIStore"),
        ("/assets/js/lumi-autonomous.js", b"AutonomousVoiceFSM"),
        ("/assets/js/lumi-app.js", b"openConfigModal"),
        ("/site.webmanifest", b"Robot Lumi"),
        ("/robots.txt", b"Sitemap:"),
        ("/sitemap.xml", b"/dialogue_1on1.html"),
        ("/assets/img/favicon.svg", b"<svg"),
        ("/favicon.ico", b"<svg"),
    ]:
        code, _, body = _http_req(live_server_url + path)
        assert code == 200, f"Expected 200 for {path}, got {code}"
        assert expected_sub in body


def test_healthz_audio_fixed_and_session_lifecycle(live_server_url):
    code, _, body = _http_req(live_server_url + "/api/healthz")
    assert code == 200
    assert json.loads(body.decode("utf-8"))["ok"] is True

    code, _, body = _http_req(live_server_url + "/api/audio_fixed/filler_zh.wav")
    assert code == 200 and body.startswith(b"RIFF")

    code, _, _ = _http_req(live_server_url + "/api/audio_fixed/../../.env")
    assert code in (400, 403, 404)

    code, _, body = _http_req(live_server_url + "/api/session/start", method="POST", body={"mode": "1on1"})
    assert code == 200 and json.loads(body.decode("utf-8"))["success"] is True

    code, _, body = _http_req(live_server_url + "/api/session/reset", method="POST", body={"session_id": "s1"})
    assert code == 200 and json.loads(body.decode("utf-8"))["new_session_id"]


def test_voice_profile_prioritizes_style_over_default_gender(live_server_url):
    resolved_key, profile = srv.resolve_voice_profile("vi", "nam", "lumi_sweet")
    assert resolved_key == ("vi", "nu", "lumi_sweet")
    assert "HoaiMy" in profile["voice"]
    code, _, body = _http_req(live_server_url + "/api/voices")
    assert code == 200
    data = json.loads(body.decode("utf-8"))
    assert data["success"] is True
    assert set(["vi", "en", "zh", "ko", "ja"]).issubset(set(data["voices"].keys()))


def test_system_stats_weather_metrics_capabilities_and_cors(live_server_url):
    code, headers, _ = _http_req(live_server_url + "/api/chat", method="OPTIONS")
    assert code == 200
    allow_hdrs = headers.get("Access-Control-Allow-Headers", "")
    assert "X-Robot-Token" in allow_hdrs
    assert "X-Admin-Key" in allow_hdrs

    code, _, body = _http_req(live_server_url + "/api/system_stats")
    assert code == 200
    stats = json.loads(body.decode("utf-8"))
    for key in ("cpu", "ram_gb", "estop_triggered", "arbiter_mode", "nav_status", "nav_progress"):
        assert key in stats

    code, _, body = _http_req(live_server_url + "/api/system/capabilities")
    assert code == 200
    assert len(json.loads(body.decode("utf-8"))["capabilities"]) == 9

    code, _, body = _http_req(live_server_url + "/api/metrics", headers=_admin_headers())
    assert code == 200
    assert "latency_p50_ms" in json.loads(body.decode("utf-8"))

    code, _, body = _http_req(live_server_url + "/api/weather")
    assert code == 200
    w = json.loads(body.decode("utf-8"))
    assert "temp_c" in w and "condition" in w


def test_campus_kb_locations_and_korean_typo_fixed():
    for key in ("bai_do_xe", "san_van_dong", "cay_atm", "phong_dao_tao", "thu_vien"):
        assert key in CAMPUS_LOCATIONS
    assert "và" not in CAMPUS_LOCATIONS["hoi_truong_a"].get("ko", "")


def test_chat_estop_and_honest_navigation_lifecycle(live_server_url):
    # Ensure E-Stop is unlocked via authenticated API
    _http_req(
        live_server_url + "/api/robot/estop/unlock",
        method="POST",
        body={"confirm_hardware_clear": True},
        headers=_admin_headers(),
    )

    code, _, body = _http_req(
        live_server_url + "/api/chat",
        method="POST",
        body={"text": "Phòng Đào tạo A2-102 ở đâu?", "lang": "vi", "session_id": "pytest_nav"},
    )
    assert code == 200
    chat = json.loads(body.decode("utf-8"))
    assert len(chat.get("display_text", "").strip()) > 0
    assert len(chat.get("spoken_text", "").strip()) > 0
    assert isinstance(chat.get("suggestions"), list) and len(chat["suggestions"]) >= 2

    # Media/music chat response must stay clean: no 3D card payload, no unrelated campus suggestions
    code, _, body = _http_req(
        live_server_url + "/api/chat",
        method="POST",
        body={"text": "mở bài nơi này có anh", "lang": "vi", "session_id": "pytest_mp3_clean"},
    )
    assert code == 200
    mp3_chat = json.loads(body.decode("utf-8"))
    assert "Nơi này có anh" in mp3_chat.get("display_text", "")
    assert mp3_chat.get("suggestions") == []
    assert "sim3d_action" not in mp3_chat
    assert (mp3_chat.get("action") or {}).get("player_mode") == "mp3_bar"

    # Translate mode must NOT be hijacked by campus_direction
    code, _, body = _http_req(
        live_server_url + "/api/chat",
        method="POST",
        body={
            "text": "Xin chào, thư viện ở tầng mấy?",
            "lang": "vi",
            "mode": "translate",
            "translate_to": "en",
            "session_id": "pytest_translate",
        },
    )
    assert code == 200
    tr_res = json.loads(body.decode("utf-8"))
    assert tr_res.get("source") != "campus_direction"
    assert tr_res.get("detected_lang") == "en"
    assert "library" in tr_res.get("display_text", "").lower()

    # Roleplay mode must stay in character and NOT be hijacked by campus_direction
    code, _, body = _http_req(
        live_server_url + "/api/chat",
        method="POST",
        body={
            "text": "Hello, I want to register for a library card.",
            "lang": "en",
            "mode": "roleplay",
            "scenario": "library_card",
            "session_id": "pytest_roleplay",
        },
    )
    assert code == 200
    rp_res = json.loads(body.decode("utf-8"))
    assert rp_res.get("source") != "campus_direction"
    assert rp_res.get("intent") == "roleplay_library_card"

    # Unauthenticated nav_goal must return 401
    code, _, _ = _http_req(
        live_server_url + "/api/robot/nav_goal",
        method="POST",
        body={"id": "thu_vien", "name": "Thư viện B2", "x": 4.2, "y": 2.6},
    )
    assert code == 401

    # Authenticated nav_goal returns honest status with progress == 0 (zero fake timer)
    code, _, body = _http_req(
        live_server_url + "/api/robot/nav_goal",
        method="POST",
        body={"id": "thu_vien", "name": "Thư viện B2", "x": 4.2, "y": 2.6},
        headers=_admin_headers(),
    )
    assert code == 200
    nav_res = json.loads(body.decode("utf-8"))
    assert nav_res["active_tour"]["progress"] == 0

    code, _, body = _http_req(live_server_url + "/api/robot/nav_status")
    assert code == 200
    nav = json.loads(body.decode("utf-8"))
    assert nav["success"] is True and nav["active_tour"]["progress"] == 0

    code, _, body = _http_req(
        live_server_url + "/api/robot/nav_cancel",
        method="POST",
        body={},
        headers=_admin_headers(),
    )
    assert code == 200
    assert json.loads(body.decode("utf-8"))["success"] is True


def test_config_auth_and_all_6_allowed_configs(live_server_url):
    for cfg in (
        "audio_params.json",
        "dialogue_rules.yaml",
        "hardware_pins.yaml",
        "nav2_params.yaml",
        "diff_drive_controllers.yaml",
        "lumi.yaml",
    ):
        code, _, _ = _http_req(f"{live_server_url}/api/config?file={cfg}", headers=_admin_headers())
        assert code == 200, f"GET /api/config?file={cfg} failed with {code}"

    # Traversal attempt rejected
    code, _, _ = _http_req(f"{live_server_url}/api/config?file=../../.env", headers=_admin_headers())
    assert code == 403

    # POST without admin token must return 401
    code, _, _ = _http_req(
        f"{live_server_url}/api/config?file=audio_params.json",
        method="POST",
        body="{}",
        headers={"Content-Type": "application/json"},
    )
    assert code == 401

    # Invalid JSON with valid token must return 400
    code, _, _ = _http_req(
        f"{live_server_url}/api/config?file=audio_params.json",
        method="POST",
        body="{not_json",
        headers=_admin_headers({"Content-Type": "application/json"}),
    )
    assert code == 400


def test_face_tracker_honest_clamping_and_stt_honest_503(live_server_url):
    # Without real coordinates, must NOT fabricate sin/cos coordinates
    code, _, body = _http_req(
        live_server_url + "/api/robot/face_tracker",
        method="POST",
        body={"enabled": True},
    )
    assert code == 200
    tr = json.loads(body.decode("utf-8"))["tracker"]
    assert tr["measured"] is False and tr["x"] is None

    # With real coordinates, clamps pan/tilt safely
    code, _, body = _http_req(
        live_server_url + "/api/robot/face_tracker",
        method="POST",
        body={"enabled": True, "face_x": 2.5, "face_y": -1.5},
    )
    assert code == 200
    res = json.loads(body.decode("utf-8"))
    assert res["success"] is True and res["tracker"]["measured"] is True

    # Empty/garbage audio to /api/stt returns honest 400/503
    code, _, _ = _http_req(
        live_server_url + "/api/stt?lang=vi",
        method="POST",
        body=b"\x00\x00\x00\x00",
        headers={"Content-Type": "audio/wav"},
    )
    assert code in (400, 503)


def test_oversized_payload_rejected_413(live_server_url):
    code, _, _ = _http_req(
        live_server_url + "/api/chat",
        method="POST",
        body="x" * 70000,
        headers={"Content-Type": "application/json"},
    )
    assert code == 413
