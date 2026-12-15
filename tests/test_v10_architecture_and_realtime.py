"""Comprehensive v10.0 Architecture, Real-Time SSE, Streaming Chat, 3D World & Vector Charts Tests."""
import json
import os
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

os.environ["LUMI_DISABLE_PREWARM"] = "1"
os.environ["LUMI_DISABLE_RATE_LIMIT"] = "1"

import lumi_os  # noqa: E402
import lumi_os.ai as lumi_ai  # noqa: E402
import lumi_os.runtime as lumi_rt  # noqa: E402
import lumi_os.server.app as app_srv  # noqa: E402
import legacy_standalone.server as legacy_srv  # noqa: E402
import legacy_standalone.intelligence as legacy_intel  # noqa: E402
from scripts import deploy_verify  # noqa: E402

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def v10_live_url():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), app_srv.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
    httpd.server_close()


def _req(url, method="GET", body=None, headers=None):
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8") if isinstance(body, (dict, list)) else body
        if isinstance(body, (dict, list)):
            hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as he:
        return he.code, dict(he.headers), he.read()


def _find_node() -> str:
    for p in ("/mnt/c/Program Files/nodejs/node.exe", "/usr/bin/node", "/usr/local/bin/node"):
        if os.path.isfile(p):
            return p
    return shutil.which("node") or ""


def test_v10_modular_architecture_and_legacy_shim_identity():
    assert lumi_os.__version__ == "10.0.0"
    # Singleton & class identity preserved across lumi_os and legacy_standalone shims
    assert legacy_srv.Handler is app_srv.Handler
    assert legacy_srv.CONVERSATION_ENGINE is app_srv.CONVERSATION_ENGINE
    assert legacy_intel.EmbodiedReasoningAgent is lumi_ai.EmbodiedReasoningAgent
    assert hasattr(lumi_rt, "ProviderVault")
    assert hasattr(lumi_rt, "TrainingEngine")
    assert hasattr(lumi_rt, "SecurityGuard")
    assert hasattr(lumi_rt, "RuntimeSupervisor")

    # Corrupted duplicate root audio_fixed/ must stay deleted; canonical robot/audio_fixed/ intact
    assert not os.path.exists(os.path.join(ROOT_DIR, "audio_fixed"))
    assert os.path.isdir(os.path.join(ROOT_DIR, "robot", "audio_fixed"))


def test_realtime_sse_telemetry_stream_activity_and_architecture_endpoints(v10_live_url):
    # 1. Single-shot SSE telemetry stream verifies RFC 8895 wire frames
    code, headers, raw = _req(v10_live_url + "/api/events/stream?once=1")
    assert code == 200
    assert "text/event-stream" in headers.get("Content-Type", "").lower()
    text = raw.decode("utf-8")
    assert "event: system\n" in text
    assert "event: sim3d\n" in text
    assert "event: activity_init\n" in text
    assert "event: sparkline\n" in text

    # 2. Activity ring buffer & sparkline history
    code, _, raw = _req(v10_live_url + "/api/activity?limit=15")
    assert code == 200
    act = json.loads(raw.decode("utf-8"))
    assert act["success"] is True
    assert isinstance(act["items"], list) and len(act["items"]) >= 1
    assert isinstance(act["telemetry_history"], list)

    # 3. System architecture endpoint
    code, _, raw = _req(v10_live_url + "/api/system/architecture")
    assert code == 200
    arch = json.loads(raw.decode("utf-8"))
    assert arch["success"] is True
    assert arch["version"] == "10.0.0"
    assert set(arch["modules"].keys()) == {"runtime", "ai", "server", "frontend"}


def test_streaming_chat_sse_and_3d_world_tour_endpoints(v10_live_url):
    # 1. Real-time streaming chat via SSE
    code, headers, raw = _req(
        v10_live_url + "/api/chat/stream",
        method="POST",
        body={"text": "Phòng Đào tạo A2-102 ở đâu?", "lang": "vi", "session_id": "pytest_v10_stream"},
    )
    assert code == 200
    assert "text/event-stream" in headers.get("Content-Type", "").lower()
    body = raw.decode("utf-8")
    assert "event: meta\n" in body
    assert "event: chunk\n" in body
    assert "event: done\n" in body

    # Parse the final `done` frame and verify full JSON contract
    done_blocks = [b for b in body.split("\n\n") if "event: done" in b]
    assert len(done_blocks) == 1
    data_line = [ln for ln in done_blocks[0].splitlines() if ln.startswith("data:")][0]
    done_payload = json.loads(data_line[5:].strip())
    assert done_payload["success"] is True
    assert len(done_payload.get("display_text", "").strip()) > 0
    assert "spoken_text" in done_payload

    # 2. World switcher endpoint (vietnam <-> hpc)
    code, _, raw = _req(
        v10_live_url + "/api/robot/sim3d/world",
        method="POST",
        body={"world": "hpc"},
    )
    assert code == 200
    w_hpc = json.loads(raw.decode("utf-8"))
    assert w_hpc["success"] is True
    assert w_hpc["world"] == "hpc"
    assert len(w_hpc["stations"]) == 5

    code, _, raw = _req(
        v10_live_url + "/api/robot/sim3d/world",
        method="POST",
        body={"world": "vietnam"},
    )
    assert code == 200
    w_vn = json.loads(raw.decode("utf-8"))
    assert w_vn["world"] == "vietnam"
    assert len(w_vn["stations"]) == 6

    # 3. Guided tour endpoint (unlock E-Stop first if active)
    _req(
        v10_live_url + "/api/robot/estop/unlock",
        method="POST",
        body={"confirm_hardware_clear": True},
        headers={"X-Robot-Token": app_srv.get_active_admin_token()},
    )
    code, _, raw = _req(
        v10_live_url + "/api/robot/nav_tour",
        method="POST",
        body={"world": "vietnam"},
    )
    assert code == 200
    tour = json.loads(raw.decode("utf-8"))
    assert tour["success"] is True
    assert tour["world"] == "vietnam"
    assert len(tour["stations"]) == 6


def test_v10_frontend_icons_charts_and_sse_parser_via_nodejs():
    node_bin = _find_node()
    if not node_bin:
        pytest.skip("Node.js not installed in environment")

    def _p(rel):
        fp = os.path.join(ROOT_DIR, "web", "assets", "js", rel)
        if node_bin.lower().endswith(".exe") and fp.startswith("/mnt/") and fp[6] == "/":
            return fp[5].upper() + ":\\" + fp[7:].replace("/", "\\")
        return fp

    script = f"""
const assert = require('assert');
const Icons = require({json.dumps(_p('lumi-icons.js'))});
const Charts = require({json.dumps(_p('lumi-charts.js'))});
const SSE = require({json.dumps(_p('lumi-sse.js'))});
const SensorsHub = require({json.dumps(_p('lumi-sensors-hub.js'))});

// 1. Monochrome SVG icon library
assert(Object.keys(Icons.PATHS).length >= 20);
const ico = Icons.svg('radar', 18);
assert(ico.includes('<svg') && ico.includes('viewBox="0 0 24 24"'));
assert(!ico.includes('<script'));

// 2. 360-deg Polar LiDAR Radar SVG (both 36-bin contour and 5-sector fallback)
const radar36 = Charts.renderLidarRadarSvg({{
  scan_received: true,
  lidar_bins_36: new Array(36).fill(2.4),
  detected_objects: [{{ name_vi: 'Khach', category: 'PERSON', distance_m: 1.8, angle_deg: 20 }}]
}});
assert(radar36.includes('<polygon') && radar36.includes('1.8m'));

const radar5 = Charts.renderLidarRadarSvg({{
  front_min: 1.2, front_left_min: 2.1, front_right_min: 0.5, left_min: 2.5, right_min: 2.2
}});
assert(radar5.includes('<path') && radar5.includes('var(--status-danger)'));

// 3. 2D Station Waypoint Map SVG with trajectory
const mapSvg = Charts.renderStationMapSvg(
  {{ x: 0.5, y: -0.4, theta_deg: 45, trajectory: [[0,0],[0.3,-0.2],[0.5,-0.4]] }},
  [{{ id: 'khue_van_cac', name: 'Khuê Văn Các', x: -3.4, y: 0.8 }}]
);
assert(mapSvg.includes('<polyline') && mapSvg.includes('Khuê Văn Các'));

// 4. Sparkline & 12-LED Ring SVG
const spark = Charts.renderSparklineSvg([12, 25, 19, 32, 28]);
assert(spark.includes('<polyline') && spark.includes('<polygon'));
const led = Charts.renderLedRingSvg('HAPPY', 'LISTENING');
assert((led.match(/<circle /g) || []).length === 13);

// 5. SSE Frame Parser (handles chunk boundaries & multi-events)
const parsed = SSE.parseSseFrames('event: meta\\ndata: {{"id":1}}\\n\\nevent: chunk\\ndata: {{"delta":"Xin chào"}}\\n\\npartial');
assert.strictEqual(parsed.events.length, 2);
assert.strictEqual(parsed.events[0].event, 'meta');
assert.strictEqual(parsed.events[0].data.id, 1);
assert.strictEqual(parsed.events[1].data.delta, 'Xin chào');
assert.strictEqual(parsed.remainder, 'partial');

// 6. Sensors Hub pure SVG helpers (Audio Spectrum & Face Tracker Pan/Tilt)
const specSvg = SensorsHub.renderAudioSpectrumSvg([10, 40, 80, 65, 30, 15, 20, 45, 70, 50, 25, 18, 12, 8, 6, 4], 'HUMAN_VOICE');
assert(specSvg.includes('<svg') && (specSvg.match(/<rect /g) || []).length === 16);
const trackSvg = SensorsHub.renderFaceTrackerSvg(105, 80, true, true);
assert(trackSvg.includes('<svg') && trackSvg.includes('<circle'));
console.log('V10_NODE_TESTS_OK');
"""
    res = subprocess.run([node_bin, "-e", script], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
    assert res.returncode == 0, f"Node v10 tests failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}"
    assert "V10_NODE_TESTS_OK" in res.stdout


def test_deploy_verify_gates_1_2_3_pass():
    ok1, err1 = deploy_verify.gate_1_static_code()
    assert ok1, f"Gate 1 failed: {err1}"
    ok2, err2 = deploy_verify.gate_2_ui_vector_standard()
    assert ok2, f"Gate 2 failed: {err2}"
    ok3, err3 = deploy_verify.gate_3_audio_configs_db()
    assert ok3, f"Gate 3 failed: {err3}"


def test_direct_app_launch_fast_healthz_and_lf_shell_script():
    import socket
    import sys
    import time
    import main as launcher_main

    # 1. check_healthz on closed port must fail fast (< 0.8s), never stall on Windows TCP SYN retry
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        unused_port = s.getsockname()[1]
    t0 = time.perf_counter()
    assert launcher_main.check_healthz(port=unused_port, timeout=1.0) is False
    assert (time.perf_counter() - t0) < 0.8

    # 2. Direct execution of lumi_os/server/app.py without PYTHONPATH must boot cleanly & answer /api/healthz
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["NO_BROWSER"] = "1"
    env["LUMI_DISABLE_PREWARM"] = "1"
    env["UI_PORT"] = str(unused_port)
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT_DIR, "lumi_os", "server", "app.py")],
        cwd=ROOT_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.perf_counter() + 8.0
        ready = False
        while time.perf_counter() < deadline:
            if proc.poll() is not None:
                err_txt = (proc.stderr.read() or b"").decode("utf-8", errors="replace")
                pytest.fail(f"lumi_os/server/app.py exited early (rc={proc.returncode}): {err_txt[:400]}")
            if launcher_main.check_healthz(port=unused_port, timeout=0.6):
                ready = True
                break
            time.sleep(0.12)
        assert ready, "lumi_os/server/app.py did not answer /api/healthz within 8s"
    finally:
        launcher_main._terminate_proc_tree(proc, timeout=2.0)

    # 3. WSL Gazebo shell script must retain pure LF line endings
    sh_bytes = open(os.path.join(ROOT_DIR, "tb3_avoid", "scripts", "run_gazebo_foxglove.sh"), "rb").read()
    assert b"\r\n" not in sh_bytes, "run_gazebo_foxglove.sh must use LF line endings for WSL bash"


def test_native_host_telemetry_sensors_snapshot_arbiter_and_kb_export(v10_live_url):
    # 1. Native host hardware metrics must be genuinely measured (even without psutil)
    code, _, body = _req(v10_live_url + "/api/system_stats")
    assert code == 200
    stats = json.loads(body.decode("utf-8"))
    assert stats["measured"] is True
    assert isinstance(stats["cpu_pct"], (int, float))
    assert isinstance(stats["ram_pct"], (int, float)) and stats["ram_total_gb"] > 0
    assert isinstance(stats["disk_pct"], (int, float)) and stats["disk_total_gb"] > 0
    assert stats["uptime"]

    # 2. Unified /api/sensors/snapshot endpoint returns complete live sensor & data store metrics
    code, _, body = _req(v10_live_url + "/api/sensors/snapshot")
    assert code == 200
    snap = json.loads(body.decode("utf-8"))
    assert snap["success"] is True
    assert snap["host"]["measured"] is True
    assert "lidar" in snap and "arbiter" in snap and "bridge" in snap and "vision" in snap
    assert len(snap["capabilities"]) >= 9
    assert snap["data_store"]["kb_csv_count"] >= 40
    assert snap["data_store"]["audio_wav_count"] >= 30

    # 3. Live LiDAR Arbiter calibration via POST /api/sensors/arbiter
    code, _, body = _req(
        v10_live_url + "/api/sensors/arbiter",
        method="POST",
        body={"safe_distance": 0.75, "stop_distance": 0.40},
    )
    assert code == 200
    arb = json.loads(body.decode("utf-8"))
    assert arb["success"] is True
    assert abs(arb["status"]["safe_distance"] - 0.75) < 1e-4
    assert abs(arb["status"]["stop_distance"] - 0.40) < 1e-4

    # 4. Knowledge Base CSV export endpoint
    code, _, body = _req(v10_live_url + "/api/data/export_kb")
    assert code == 200
    assert b"," in body and len(body) > 500


