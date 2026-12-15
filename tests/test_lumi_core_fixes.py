"""Unit & regression tests covering all bug fixes in robot/src/lumi_core."""
import os
import tempfile

import pytest

from lumi_core.adapters.kb_client import KbClient
from lumi_core.adapters.llm_cloud import CloudLlm
from lumi_core.adapters.tts_cloud import CloudTts
from lumi_core.common import phrases, protocol
from lumi_core.common.reply_parser import parse_reply, shorten
from lumi_core.common.segmenter import Segmenter
from lumi_core.common.state_logic import IDLE, LISTENING, SPEAKING, StateMachine


def test_segmenter_public_reset_exists():
    seg = Segmenter(is_speech=lambda _: True, frame_ms=30, start_frames=2, min_ms=60)
    ev1 = seg.feed(b"\x01\x00" * 480)
    ev2 = seg.feed(b"\x01\x00" * 480)
    assert ev1 == []
    assert ev2 == [("start",)]
    assert seg._active is True
    seg.reset()
    assert seg._active is False
    assert seg._buf == []


def test_state_machine_speaking_timeout_and_idle_cmd_say():
    now = [0.0]
    sm = StateMachine(thinking_timeout_s=20, listening_timeout_s=20, error_hold_s=6, speaking_timeout_s=30, clock=lambda: now[0])
    # Remote cmd/say transitions IDLE -> SPEAKING (disables mic to avoid self-listening)
    assert sm.handle("player_started") is True
    assert sm.state == SPEAKING
    assert sm.mic_enabled is False

    # Speaking timeout prevents permanent deadlock if player crashes
    now[0] = 30.1
    assert sm.check_timeout() is True
    assert sm.state == IDLE
    assert sm.mic_enabled is True

    # LISTENING -> SPEAKING also allowed
    sm.handle("vad_start")
    assert sm.state == LISTENING
    assert sm.handle("player_started") is True
    assert sm.state == SPEAKING


def test_phrases_5_languages_and_whisper_aliases():
    assert "zh" in phrases.SUPPORTED
    for kind in phrases.PHRASES:
        assert phrases.phrase(kind, "zh").strip()
    assert phrases.normalize_lang("vietnamese") == "vi"
    assert phrases.normalize_lang("japanese") == "ja"
    assert phrases.normalize_lang("korean") == "ko"
    assert phrases.normalize_lang("mandarin") == "zh"
    # Unknown kind falls back safely instead of KeyError
    assert phrases.phrase("nonexistent_kind", "en") == phrases.PHRASES["generic"]["en"]


def test_protocol_rejects_bool_version_and_invalid_state():
    with pytest.raises(protocol.ProtocolError):
        protocol.validate("state", {"v": True, "state": "IDLE"})
    with pytest.raises(protocol.ProtocolError):
        protocol.validate("state", {"v": 1, "state": "DANCING"})
    protocol.validate("cmd_say", {"v": 1, "text": "Xin chào"})
    protocol.validate("cmd_estop", {"v": 1, "stop": False})


def test_reply_parser_non_list_kb_ids_and_shorten_decimals():
    parsed = parse_reply('{"reply_text":"OK","kb_ids":"not_a_list"}', default_lang="ja")
    assert parsed["kb_ids"] == []
    assert parsed["reply_lang"] == "ja"

    # Decimals & abbreviations must NOT be split into broken sentences
    text = "Học phí là 7.5 triệu đồng cho Dr. Smith. Xin cảm ơn bạn. Câu thứ ba bỏ."
    short = shorten(text, max_sentences=2)
    assert "7.5 triệu đồng cho Dr. Smith." in short
    assert "Xin cảm ơn bạn." in short
    assert "Câu thứ ba" not in short


def test_kb_client_cjk_search_and_bad_row_tolerance(tmp_path):
    csv_file = tmp_path / "kb.csv"
    csv_file.write_text(
        "\ufeffcategory,lang,title,content,keywords,is_active\n"
        "library,ja,図書館の開館時間,図書館は7時30分から開いています。,図書館,bad_int\n"
        "dorm,vi,Ký túc xá,Ký túc xá HPC sạch đẹp.,ktx,1\n",
        encoding="utf-8",
    )
    kb = KbClient(api_url="", token="", local_csv_path=str(csv_file))
    ja_hits = kb.search("図書館は何時に開きますか？", lang="ja")
    assert len(ja_hits) == 1
    assert "図書館" in ja_hits[0]["title"]


def test_tts_path_traversal_sanitization_and_mqtt_helpers():
    # Pure helper functions should work even without rclpy installed/initialized
    try:
        from lumi_core.nodes.tts_node import safe_audio_out_path, sanitize_turn_id
        from lumi_core.nodes.mqtt_bridge_node import is_mqtt_connect_success, normalize_status_payload, parse_estop_payload
        from lumi_core.nodes.audio_capture_node import _normalize_segmenter_event
    except ImportError:
        pytest.skip("rclpy not on sys.path in this invocation")

    with tempfile.TemporaryDirectory() as td:
        p = safe_audio_out_path(td, "../../etc/passwd")
        assert os.path.realpath(p).startswith(os.path.realpath(td) + os.sep)
        assert ".." not in sanitize_turn_id("../../etc/passwd")

    # C3 fix: state forwarding preserves online=True
    payload = normalize_status_payload('{"v":1,"state":"IDLE"}', "lumi-01")
    assert '"online": true' in payload.lower()
    assert '"robot_id": "lumi-01"' in payload

    # C4 fix: estop JSON with stop=false returns False
    assert parse_estop_payload('{"v":1,"stop":false}') is False
    assert parse_estop_payload('{"v":1,"stop":true}') is True
    assert parse_estop_payload("unlock") is False

    # Connect rc check
    assert is_mqtt_connect_success(0) is True
    assert is_mqtt_connect_success(5) is False

    # Tuple unpacking helper
    ev = _normalize_segmenter_event(("utterance", b"\x00\x01" * 100, 1.25))
    assert ev["event"] == "utterance" and ev["dur_s"] == 1.25
    assert _normalize_segmenter_event(("discard",))["event"] == "discard"


def test_cloud_llm_and_tts_routing(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("LLM_ENDPOINT", raising=False)
    llm_g = CloudLlm(api_key="AIzaFakeKey123456")
    assert llm_g.model == "models/gemini-4-hydrogen"

    llm_aq = CloudLlm(api_key="AQ.Ab8RN6FakeAuthKey1234567890")
    assert llm_aq.model == "models/gemini-4-hydrogen"

    llm_o = CloudLlm(api_key="sk-fake-openai-key")
    assert llm_o.model == "gpt-4o-mini"

    # CloudTts with provider='edge' should NOT hijack GEMINI_API_KEY
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeGeminiOnly")
    monkeypatch.delenv("TTS_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    tts = CloudTts(provider="edge")
    assert tts.api_key == ""
