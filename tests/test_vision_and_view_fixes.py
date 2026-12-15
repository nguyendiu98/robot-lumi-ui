"""Regression tests for camera vision counting, OpenCV cascade lookup, and stable workspace view routing."""

import base64
from pathlib import Path

import cv2
import numpy as np

from lumi_os.ai.engine import EmbodiedReasoningAgent


ROOT = Path(__file__).resolve().parent.parent


def _encode_bgr_data_url(img: np.ndarray) -> str:
    ok, buf = cv2.imencode(".jpg", img)
    assert ok, "cv2.imencode failed"
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def test_opencv_vision_telemetry_handles_apt_opencv_without_cv2_data():
    """get_deep_vision_telemetry must succeed without AttributeError even when cv2.data is absent."""
    bright_frame = np.full((360, 640, 3), 180, dtype=np.uint8)
    data_url = _encode_bgr_data_url(bright_frame)

    metrics = EmbodiedReasoningAgent.get_deep_vision_telemetry(data_url)
    assert metrics["success"] is True, f"Expected OpenCV telemetry success, got: {metrics}"
    assert metrics["brightness"] > 170.0
    assert metrics["optical_metrics"]["lux_est"] > 350.0
    assert metrics["resolution"] == "640x360"


def test_vision_prompt_never_injects_zero_brightness_on_cv_failure():
    """_vision_prompt must not claim 0/255 darkness when cv_metrics failed."""
    failed_metrics = {
        "success": False,
        "entity_count": 0,
        "people_count": 0,
        "error": "simulated error",
    }
    prompt = EmbodiedReasoningAgent._vision_prompt("có mấy người?", "vi", cv_metrics=failed_metrics)
    assert "0/255" not in prompt
    assert "0.0 Lux" not in prompt


def test_answer_with_image_local_opencv_fallback_counts_people_cleanly(monkeypatch):
    """When cloud vision fails or is absent, local OpenCV path should respond cleanly without zero-brightness hallucination."""
    bright_frame = np.full((360, 640, 3), 160, dtype=np.uint8)
    data_url = _encode_bgr_data_url(bright_frame)

    monkeypatch.setattr(EmbodiedReasoningAgent, "_call_vision_openai", classmethod(lambda cls, *a, **kw: None))
    monkeypatch.setattr(EmbodiedReasoningAgent, "_call_vision_gemini", classmethod(lambda cls, *a, **kw: None))

    res = EmbodiedReasoningAgent.answer_with_image("trong camera có mấy người?", "vi", data_url)
    assert res["vision_used"] is True
    assert res["source"] == "opencv_local"
    assert res["cv_telemetry"]["success"] is True
    assert res["cv_telemetry"]["brightness"] > 150.0


def test_frontend_view_stays_put_on_turn_added_and_api_urls_fixed():
    """UI JS must not yank view to dialogue on turn_added and must call valid backend endpoints."""
    app_js = (ROOT / "web" / "assets" / "js" / "lumi-app.js").read_text(encoding="utf-8")
    sensors_js = (ROOT / "web" / "assets" / "js" / "lumi-sensors-hub.js").read_text(encoding="utf-8")
    html = (ROOT / "web" / "dialogue_1on1.html").read_text(encoding="utf-8")

    # No broken 404 endpoints
    assert "/api/robot/sim3d/expression" not in app_js
    assert "/api/robot/sim3d/mode" not in app_js
    assert "/api/robot/expression" in app_js
    assert "/api/robot/mode" in app_js
    assert "/api/robot/sim3d/camera.jpg" in sensors_js

    # turn_added block must NOT unconditionally force dialogue view switch
    sub_idx = app_js.index("if (!IS_KIOSK && reason === 'turn_added')")
    sub_snippet = app_js[sub_idx : sub_idx + 420]
    assert "setActiveWorkspaceView('dialogue')" not in sub_snippet

    # Auto-capture helper and Sensors test-cam QA controls exist
    assert "getActiveLiveCameraFrameDataUrl" in app_js
    assert "liveSensCamOpen" in app_js
    assert "sidebarCamImg.onerror" in app_js
    assert "sensCamAskBtn" in html
    assert "sensCamResult" in html
    assert "analyzeTestCameraNow" in sensors_js

    studio_js = (ROOT / "web" / "assets" / "js" / "lumi-robotics-studio.js").read_text(encoding="utf-8")
    assert "camImg.onerror" in studio_js

    app_py = (ROOT / "lumi_os" / "server" / "app.py").read_text(encoding="utf-8")
    assert "'/api/robot/sim3d/camera'" in app_py


def test_looks_like_visual_query_covers_natural_camera_phrases():
    assert EmbodiedReasoningAgent.looks_like_visual_query("trong camera có mấy người?")
    assert EmbodiedReasoningAgent.looks_like_visual_query("nhìn xem trước mặt có ai không?")
    assert EmbodiedReasoningAgent.looks_like_visual_query("bạn thấy gì trong phòng?")
    assert not EmbodiedReasoningAgent.looks_like_visual_query("cảm ơn Lumi nhé")
