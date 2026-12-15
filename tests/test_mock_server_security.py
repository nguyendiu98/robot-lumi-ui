"""Security & API parity regression tests for server/mock_server.py."""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

os.environ["LUMI_QUIET_HTTP"] = "1"
from server import mock_server  # noqa: E402


@pytest.fixture(scope="module")
def mock_url():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), mock_server.LumiServerHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
    httpd.server_close()


def _req(url, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if isinstance(body, dict) else None
    headers = {"Content-Type": "application/json"} if data else {}
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as he:
        return he.code, he.read()


def test_path_traversal_blocked(mock_url):
    # Direct unit test of safe resolver
    assets_dir = os.path.join(mock_server.WEB_DIR, "assets")
    assert mock_server.resolve_safe_asset_path(assets_dir, "../../main.py") is None
    assert mock_server.resolve_safe_asset_path(assets_dir, "%2e%2e/%2e%2e/.env") is None
    assert mock_server.resolve_safe_asset_path(assets_dir, "js/lumi-app.js") is not None

    # Live HTTP traversal attempt
    code, _ = _req(mock_url + "/assets/%2e%2e/%2e%2e/main.py")
    assert code in (403, 404)


def test_dashboard_escapes_stored_xss(mock_url):
    xss = '<script>alert("pwned")</script>'
    code, _ = _req(
        mock_url + "/api/v1/turns",
        method="POST",
        body={
            "turn_uid": "xss-test-01",
            "mode": "qa",
            "lang_in": "vi",
            "text_in": xss,
            "lang_out": "vi",
            "text_out": "Safe reply",
            "latency_ms": {"total": 42},
        },
    )
    assert code == 200

    code, html_bytes = _req(mock_url + "/admin")
    assert code == 200
    text = html_bytes.decode("utf-8")
    assert xss not in text
    assert "&lt;script&gt;alert(&quot;pwned&quot;)&lt;/script&gt;" in text


def test_mock_server_api_parity(mock_url):
    for ep in ("/api/system_stats", "/api/voices", "/api/weather", "/api/metrics", "/api/robot/arbiter", "/api/pedagogy/drills", "/api/pedagogy/profile", "/api/vision/telemetry"):
        code, body = _req(mock_url + ep)
        assert code == 200, f"{ep} returned {code}"
        data = json.loads(body.decode("utf-8"))
        assert isinstance(data, dict)

    # E-Stop & Nav endpoints
    code, body = _req(mock_url + "/api/robot/arbiter", method="POST", body={"action": "release_estop"})
    assert code == 200
    code, _ = _req(mock_url + "/api/robot/nav_goal", method="POST", body={"name": "Thư viện", "x": 4.0, "y": 2.0})
    assert code == 200
    code, _ = _req(mock_url + "/api/robot/nav_cancel", method="POST", body={})
    assert code == 200
    code, _ = _req(mock_url + "/api/stt", method="POST", body={})
    assert code == 503
