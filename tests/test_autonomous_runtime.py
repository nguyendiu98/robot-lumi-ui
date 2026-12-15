"""Autonomous 24/7 Runtime, Audio Pipeline, ProcessSupervisor, Rollback & JS FSM Tests."""
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import wave

import pytest

import main as launcher_main
from legacy_standalone.runtime_supervisor import RuntimeSupervisor
from legacy_standalone.tts_normalizer import (
    normalize_for_speech,
    normalize_pcm16_wav_bytes,
    segment_multilingual_speech,
    split_sentences_for_streaming,
)
from scripts import rollback_release

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_node() -> str:
    for p in ("/mnt/c/Program Files/nodejs/node.exe", "/usr/bin/node", "/usr/local/bin/node"):
        if os.path.isfile(p):
            return p
    return shutil.which("node") or ""


def test_zero_touch_browser_cmd_and_start_bat():
    cmd = launcher_main.build_zero_touch_browser_cmd(
        "http://127.0.0.1:8085/dialogue_1on1.html?autonomous=1",
        kiosk=False,
        browser_bin="/usr/bin/chromium",
    )
    assert any(a.startswith("--user-data-dir=") for a in cmd)
    assert "--autoplay-policy=no-user-gesture-required" in cmd
    assert "--use-fake-ui-for-media-stream" in cmd
    assert "--no-first-run" in cmd
    assert "--disable-session-crashed-bubble" in cmd
    assert "--app=http://127.0.0.1:8085/dialogue_1on1.html?autonomous=1" in cmd

    kiosk_cmd = launcher_main.build_zero_touch_browser_cmd(
        "http://127.0.0.1:8085/kiosk.html?autonomous=1",
        kiosk=True,
        browser_bin="/usr/bin/chromium",
    )
    assert "--kiosk" in kiosk_cmd

    start_bat = open(os.path.join(ROOT_DIR, "start.bat"), "r", encoding="utf-8").read().lower()
    assert "--autonomous" in start_bat
    assert "pause" not in start_bat
    assert "set /p" not in start_bat


def test_process_supervisor_auto_restarts_crashing_child(tmp_path):
    marker = tmp_path / "run_count.txt"
    crash_log = tmp_path / "crash.log"
    script = tmp_path / "flaky_child.py"
    script.write_text(
        "import os, sys, time\n"
        f"m = r'{marker}'\n"
        "n = int(open(m).read().strip()) if os.path.exists(m) else 0\n"
        "open(m, 'w').write(str(n + 1))\n"
        "if n == 0:\n"
        "    sys.exit(1)\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )

    sup = launcher_main.ProcessSupervisor(
        cmd=[sys.executable, str(script)],
        cwd=str(tmp_path),
        backoff_schedule=[0.1, 0.2],
        crash_log_path=str(crash_log),
        max_restarts=3,
        poll_interval=0.05,
    )
    sup.start()
    try:
        deadline = time.time() + 5.0
        while time.time() < deadline and sup.restart_count < 1:
            time.sleep(0.05)
        assert sup.restart_count >= 1
        assert crash_log.is_file() and "restarting #1" in crash_log.read_text(encoding="utf-8")
    finally:
        sup.stop()


def test_30_studio_wav_audio_assets_exist_and_valid():
    audio_dir = os.path.join(ROOT_DIR, "robot", "audio_fixed")
    expected = [
        "earcon_boot_ready.wav",
        "earcon_wake_ack.wav",
        "earcon_barge_in.wav",
        "earcon_privacy_clear.wav",
        "earcon_estop_alert.wav",
    ]
    for pref in ("filler", "welcome", "offline", "repeat", "battery_low"):
        for lang in ("vi", "en", "zh", "ko", "ja"):
            expected.append(f"{pref}_{lang}.wav")
    assert len(expected) == 30
    for fname in expected:
        fp = os.path.join(audio_dir, fname)
        assert os.path.isfile(fp), f"Missing WAV: {fname}"
        with wave.open(fp, "rb") as wf:
            assert wf.getnframes() > 0
            assert wf.getframerate() >= 16000
            if not fname.startswith("earcon_"):
                dur_s = wf.getnframes() / float(wf.getframerate())
                assert dur_s >= 2.0, f"Spoken WAV {fname} looks like short beep ({dur_s:.2f}s)"


def test_tts_normalizer_dual_voice_streaming_and_pcm16_loudness():
    spoken = normalize_for_speech("**HPC** mở cửa 07:30-17:00 tại phòng A2-102 (ROS 2 & CNTT).", lang="vi")
    assert "**" not in spoken
    assert "Bách khoa Hà Nội" in spoken
    assert "Công nghệ Thông tin" in spoken
    assert "Rốt hai" in spoken
    assert "đến" in spoken

    segs = segment_multilingual_speech("Bạn hỏi về Artificial Intelligence tại HPC đúng không?", primary_lang="vi", dual_voice_enabled=True)
    langs = {s["lang"] for s in segs}
    assert "vi" in langs and "en" in langs

    # AI command replies stay smooth in Vietnamese without choppy English splits on "Robot Lumi" or raw ports
    cmd_reply = "Dạ vâng! Robot Lumi đang di chuyển tiến về phía trước khoảng 1.5m trên mô phỏng 3D với LiDAR (:9090)."
    cmd_spoken = normalize_for_speech(cmd_reply, lang="vi")
    assert "9090" not in cmd_spoken
    assert "1 phẩy 5 mét" in cmd_spoken
    assert "ra đa la de" in cmd_spoken
    assert "ba đê" in cmd_spoken
    cmd_segs = segment_multilingual_speech(cmd_reply, primary_lang="vi", dual_voice_enabled=True)
    assert len(cmd_segs) == 1 and cmd_segs[0]["lang"] == "vi"

    chunks = split_sentences_for_streaming(
        "Phòng Đào tạo nằm tại Tòa A2 phòng 102 tầng 1 khuôn viên trường HPC. "
        "Giờ làm việc từ thứ Hai đến thứ Bảy để hỗ trợ sinh viên đăng ký tín chỉ."
    )
    assert len(chunks) >= 2

    # Generate 2400 samples (100ms @ 24kHz) quiet PCM16 WAV and verify loudness boost + anti-pop edge ramp
    raw_samples = [int(500 * ((i % 20) - 10) / 10) for i in range(2400)]
    buf_in = io.BytesIO()
    with wave.open(buf_in, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(struct.pack(f"<{len(raw_samples)}h", *raw_samples))
    wav_out = normalize_pcm16_wav_bytes(buf_in.getvalue(), target_lufs=-16.0, fade_in_ms=15, fade_out_ms=25)
    assert wav_out.startswith(b"RIFF")
    with wave.open(io.BytesIO(wav_out), "rb") as owf:
        frames = owf.readframes(owf.getnframes())
    out_samples = struct.unpack(f"<{len(frames) // 2}h", frames)
    assert abs(out_samples[0]) <= 5 and abs(out_samples[-1]) <= 5
    assert max(abs(x) for x in out_samples[600:1800]) > max(abs(x) for x in raw_samples)


def test_runtime_supervisor_post_capabilities_tuning_bms_and_rollback(tmp_path):
    sup = RuntimeSupervisor(root_dir=ROOT_DIR, db_path=str(tmp_path / "rt.db"))
    post = sup.run_post_diagnostics()
    assert len(post["steps"]) == 10
    caps = sup.discover_capabilities(force_refresh=True)
    assert len(caps["capabilities"]) == 9

    # Battery BMS 3-tier policy
    assert sup.update_battery_state(80)["level"] == "NORMAL"
    assert sup.update_battery_state(20)["level"] == "WARN_YELLOW"
    assert sup.update_battery_state(12)["nav_allowed"] is False
    assert sup.update_battery_state(6)["level"] == "CRITICAL_RED"
    assert sup.update_battery_state(6)["safe_shutdown"] is True

    # Atomic backup & rollback round-trip in isolated tmp_path
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "kb_seed.csv").write_text("h\nv1\n", encoding="utf-8")
    (tmp_path / "config" / "runtime_tuning.json").write_text('{"utterance_debounce_ms": 650}', encoding="utf-8")

    snap = rollback_release.create_snapshot(root_dir=str(tmp_path))
    assert snap["success"] is True

    # Mutate files then restore atomically
    (tmp_path / "data" / "kb_seed.csv").write_text("h\ncorrupted\n", encoding="utf-8")
    restored = rollback_release.restore_snapshot(root_dir=str(tmp_path))
    assert restored["success"] is True
    assert "v1" in (tmp_path / "data" / "kb_seed.csv").read_text(encoding="utf-8")


def test_ros2_kb_client_auto_reloads_on_mtime_change(tmp_path):
    lumi_core_path = os.path.join(ROOT_DIR, "robot", "src", "lumi_core")
    if lumi_core_path not in sys.path:
        sys.path.insert(0, lumi_core_path)
    from lumi_core.adapters.kb_client import KbClient

    csv_file = tmp_path / "kb_seed.csv"
    csv_file.write_text(
        "category,lang,title,content,keywords,is_active\n"
        "test,vi,Thư viện cũ,Nội dung cũ,thu vien,1\n",
        encoding="utf-8",
    )
    client = KbClient(api_url="", local_csv_path=str(csv_file))
    assert any("Nội dung cũ" in it["content"] for it in client.search("Thư viện", "vi"))

    # Modify CSV and bump mtime forward so st_mtime definitely changes
    csv_file.write_text(
        "category,lang,title,content,keywords,is_active\n"
        "test,vi,Thư viện mới,Nội dung cập nhật nóng 2026,thu vien,1\n",
        encoding="utf-8",
    )
    future = time.time() + 5.0
    os.utime(csv_file, (future, future))
    hits = client.search("Thư viện", "vi")
    assert any("cập nhật nóng 2026" in it["content"] for it in hits)


def test_js_autonomous_fsm_and_ui_store_via_nodejs():
    node_bin = _find_node()
    if not node_bin:
        pytest.skip("Node.js not installed in environment")

    store_js = os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-ui-store.js")
    auto_js = os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-autonomous.js")

    # Convert WSL path to Windows path if calling node.exe
    def _js_path(p):
        if node_bin.lower().endswith(".exe") and p.startswith("/mnt/") and p[6] == "/":
            return p[5].upper() + ":\\" + p[7:].replace("/", "\\")
        return p

    script = f"""
const assert = require('assert');
const {{ LumiUIStore }} = require({json.dumps(_js_path(store_js))});
const {{
  AutonomousVoiceFSM,
  computeTextOverlap,
  isVirtualLoopbackDeviceLabel,
  isMusicHallucinationText,
  classifyAcousticFrame
}} = require({json.dumps(_js_path(auto_js))});

// 1. UI Store: Smart Auto-Scroll (80px) & DOM Turn Cap (80)
const st = new LumiUIStore({{ maxTurns: 80, scrollThresholdPx: 80 }});
assert.strictEqual(st.updateScrollPosition(1000, 700, 200), true); // 100px away -> scrolled up
assert.strictEqual(st.shouldAutoScroll(), false);
st.addTurn({{ role: 'bot', text: 'Reply 1' }});
assert.strictEqual(st.getState().hasUnreadReply, true);
assert.strictEqual(st.updateScrollPosition(1000, 760, 200), false); // 40px away -> auto-scroll resumed
assert.strictEqual(st.getState().hasUnreadReply, false);
for (let i = 0; i < 95; i++) st.addTurn({{ role: 'user', text: 'T' + i }});
assert.strictEqual(st.getState().turns.length, 80);

// 2. AutonomousVoiceFSM: 2-Layer Echo-Guard
const fsm = new AutonomousVoiceFSM({{ tuning: {{ debounce_ms: 40, echo_cooldown_ms: 450, echo_text_overlap_threshold: 0.70 }} }});
fsm.state = 'LISTENING';
fsm.lastBotSpokenText = 'Phòng Đào tạo nằm ở tòa A2 phòng 102 tầng một';
fsm.lastSpeakEndMs = 10000;
assert.strictEqual(fsm.isEchoBlocked('xin chào', 10200).blocked, true); // Layer 1 cooldown
assert.strictEqual(fsm.isEchoBlocked('phòng đào tạo tòa a2 phòng 102', 11000).blocked, true); // Layer 2 >= 70% overlap
assert.strictEqual(fsm.isEchoBlocked('thư viện ở đâu vậy', 11000).blocked, false); // Genuine user question passes
assert(computeTextOverlap('phòng đào tạo a2', 'phòng đào tạo nằm tại a2') >= 0.7);

// 3. Wake-Word + Follow-Up Window
fsm.applyTuning({{ wake_word_enabled: true, follow_up_window_sec: 25 }});
assert.strictEqual(fsm.evaluateWakeWord('thư viện ở đâu', 20000).accepted, false);
const w1 = fsm.evaluateWakeWord('Lumi ơi thư viện ở đâu', 20000);
assert.strictEqual(w1.accepted, true);
assert(w1.text.toLowerCase().includes('thư viện'));
// Inside 25s follow-up window -> accepted without wake word
assert.strictEqual(fsm.evaluateWakeWord('còn căng tin ở đâu', 30000).accepted, true);
// Past 25s -> rejected again
assert.strictEqual(fsm.evaluateWakeWord('còn ký túc xá', 60000).accepted, false);

// 4. Watchdog recovery count increments when mic silently drops
fsm.sttBackendMode = 'WEB_SPEECH';
fsm.micActive = false;
fsm.state = 'LISTENING';
assert.strictEqual(fsm.runWatchdogTick(), true);
assert.strictEqual(fsm.recoveryCount, 1);

// 5. Utterance Debounce merges fragments into 1 final turn + vocal clarity & repeat prompt API
assert.strictEqual(fsm.tuning.vocal_clarity_boost, true);
assert.strictEqual(typeof fsm.playRepeatPrompt, 'function');
assert.strictEqual(typeof fsm._setMicTracksEnabled, 'function');
let finals = [];
const fsm2 = new AutonomousVoiceFSM({{
  tuning: {{ debounce_ms: 50, wake_word_enabled: false }},
  onFinalUtterance: (evt) => finals.push(evt.text)
}});
fsm2.state = 'LISTENING';
fsm2.handleTranscriptInput('Phòng đào tạo', true, 50000);
fsm2.handleTranscriptInput('A2 102 ở đâu', true, 50010);
// 6. Laptop-Music vs External-Voice Acoustic Separation (4-Layer Guard)
assert.strictEqual(isVirtualLoopbackDeviceLabel('Stereo Mix (Realtek High Definition Audio)'), true);
assert.strictEqual(isVirtualLoopbackDeviceLabel('VoiceMeeter Out B1 (VB-Audio)'), true);
assert.strictEqual(isVirtualLoopbackDeviceLabel('CABLE Output (VB-Audio Virtual Cable)'), true);
assert.strictEqual(isVirtualLoopbackDeviceLabel('Microphone Array (Intel Smart Sound)'), false);
assert.strictEqual(isVirtualLoopbackDeviceLabel('USB Condenser Mic'), false);

assert.strictEqual(isMusicHallucinationText('[Music]'), true);
assert.strictEqual(isMusicHallucinationText('Thank you for watching'), true);
assert.strictEqual(isMusicHallucinationText('Hãy subscribe cho kênh'), true);
assert.strictEqual(isMusicHallucinationText('Lumi ơi phòng đào tạo ở đâu'), false);

// Synthesize 512-bin FFT @ 48kHz (binHz = 24000 / 512 = 46.875 Hz)
const musicFft = new Uint8Array(512);
for (let i = 1; i <= 4; i++) musicFft[i] = 220;    // 47-187 Hz bass
for (let i = 8; i <= 40; i++) musicFft[i] = 65;    // moderate vocal
for (let i = 95; i <= 180; i++) musicFft[i] = 155; // treble cymbals
const voiceFft = new Uint8Array(512);
for (let i = 1; i <= 4; i++) voiceFft[i] = 22;    // minimal bass
for (let i = 8; i <= 58; i++) voiceFft[i] = 195;  // strong human speech formants 375-2700 Hz
for (let i = 95; i <= 180; i++) voiceFft[i] = 18; // minimal treble

const musicFrame = classifyAcousticFrame(musicFft, 0.08, 48000, {{ noiseFloor: 0.01 }}, {{ vadRmsThreshold: 0.012 }});
assert.strictEqual(musicFrame.sourceClass, 'LAPTOP_MUSIC');

const voiceFrame = classifyAcousticFrame(voiceFft, 0.08, 48000, {{ noiseFloor: 0.01 }}, {{ vadRmsThreshold: 0.012 }});
assert.strictEqual(voiceFrame.sourceClass, 'HUMAN_VOICE');

// Warm Vietnamese male laptop mic voice (100-220Hz fundamental + formants, low treble) MUST stay HUMAN_VOICE!
const warmMaleMicFft = new Uint8Array(512);
for (let i = 1; i <= 4; i++) warmMaleMicFft[i] = 135;
for (let i = 8; i <= 52; i++) warmMaleMicFft[i] = 95;
for (let i = 95; i <= 180; i++) warmMaleMicFft[i] = 22;
const warmVoiceFrame = classifyAcousticFrame(warmMaleMicFft, 0.06, 48000, {{ noiseFloor: 0.01 }}, {{ vadRmsThreshold: 0.012 }});
assert.strictEqual(warmVoiceFrame.sourceClass, 'HUMAN_VOICE');

// startListening & toggleListening exist & resumeListening from DEGRADED_TEXT_ONLY never silently fakes LISTENING without STT
assert.strictEqual(typeof fsm.startListening, 'function');
assert.strictEqual(typeof fsm.toggleListening, 'function');
let errCaptured = null;
const fsmDegraded = new AutonomousVoiceFSM({{
  onVoiceError: (e) => {{ errCaptured = e; }}
}});
fsmDegraded.sttBackendMode = 'TEXT_ONLY';
fsmDegraded.setState('DEGRADED_TEXT_ONLY');
fsmDegraded.resumeListening().then((ok) => {{
  assert.strictEqual(ok, false);
  assert.strictEqual(fsmDegraded.state, 'DEGRADED_TEXT_ONLY');
  assert(errCaptured && errCaptured.code === 'no_stt_engine');
  fsmDegraded.destroy();
}});
const fsmToggle = new AutonomousVoiceFSM({{}});
fsmToggle.state = 'LISTENING';
fsmToggle.toggleListening().then((r) => {{
  assert.strictEqual(r.listening, false);
  assert.strictEqual(fsmToggle.state, 'PAUSED_MANUAL');
  fsmToggle.destroy();
}});

// Direct Laptop System-Audio Reference: bleed rejected as LAPTOP_MUSIC; near-field external voice breaks through
const sysBleed = classifyAcousticFrame(voiceFft, 0.05, 48000, {{ noiseFloor: 0.01 }}, {{ vadRmsThreshold: 0.012, sysRefActive: true, sysRms: 0.08 }});
assert.strictEqual(sysBleed.sourceClass, 'LAPTOP_MUSIC');
const sysNearVoice = classifyAcousticFrame(voiceFft, 0.14, 48000, {{ noiseFloor: 0.01 }}, {{ vadRmsThreshold: 0.012, sysRefActive: true, sysRms: 0.04 }});
assert.strictEqual(sysNearVoice.sourceClass, 'HUMAN_VOICE');

const fsm3 = new AutonomousVoiceFSM({{ tuning: {{ music_guard_enabled: true, require_wake_word_during_music: true }} }});
fsm3.state = 'LISTENING';
const tBase = 90000;
for (let k = 0; k < 10; k++) {{
  fsm3.recordAcousticSample({{ sourceClass: 'LAPTOP_MUSIC', sysRefActive: false, rms: 0.08, vocalRatio: 0.25 }}, tBase + k * 80);
}}
const blockedLyric = fsm3.evaluateAcousticGate('anh nhớ em nhiều lắm chiều mưa rơi', 0.92, tBase + 900);
assert.strictEqual(blockedLyric.allowed, false);
assert.strictEqual(blockedLyric.reason, 'laptop_music_requires_wake_word');

const wakeCmd = fsm3.evaluateAcousticGate('Lumi ơi đưa tôi tới Khuê Văn Các', 0.92, tBase + 950);
assert.strictEqual(wakeCmd.allowed, true);
assert.strictEqual(wakeCmd.reason, 'wake_word_over_music');

// Verify playRepeatPrompt is suppressed during laptop music (does not talk back to songs!)
fsm3.recordAcousticSample({{ sourceClass: 'LAPTOP_MUSIC', sysRefActive: true, rms: 0.08, vocalRatio: 0.25 }}, Date.now());
fsm3.playRepeatPrompt('vi', 'low_confidence').then((didPlay) => {{
  assert.strictEqual(didPlay, false);
}});

setTimeout(() => {{
  assert.strictEqual(finals.length, 1);
  assert.strictEqual(finals[0], 'Phòng đào tạo A2 102 ở đâu');
  fsm.destroy();
  fsm2.destroy();
  fsm3.destroy();
  console.log('NODE_FSM_TESTS_OK');
}}, 120);
"""
    res = subprocess.run(
        [node_bin, "-e", script],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert res.returncode == 0, f"Node FSM tests failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}"
    assert "NODE_FSM_TESTS_OK" in res.stdout


def test_companion_3d_command_and_api_contract():
    import main as launcher_main
    from lumi_os.server import sim3d_bridge

    gz_cmd = launcher_main.build_companion_3d_cmd(engine="gazebo", headless=True)
    assert any("run_gazebo_foxglove.sh" in part for part in gz_cmd)
    assert "--headless" in gz_cmd

    # Pure Gazebo Fortress contract: any legacy engine argument must still route to Gazebo Fortress
    legacy_cmd = launcher_main.build_companion_3d_cmd(engine="rviz", headless=True)
    assert any("run_gazebo_foxglove.sh" in part for part in legacy_cmd)
    assert not any("rviz" in part.lower() for part in legacy_cmd)

    # Obsolete RViz launchers/configs must be completely removed
    for removed_rel in [
        ("scripts", "rviz2.bat"),
        ("scripts", "dieu_khien_3d.bat"),
        ("tb3_avoid", "scripts", "run_rviz_simulation.sh"),
        ("tb3_avoid", "scripts", "run_manual_drive_3d.sh"),
        ("tb3_avoid", "launch", "simulation_rviz.launch.py"),
        ("tb3_avoid", "rviz", "tb3_rviz_config.rviz"),
    ]:
        assert not os.path.exists(os.path.join(ROOT_DIR, *removed_rel)), (
            f"Obsolete RViz asset must be deleted: {'/'.join(removed_rel)}"
        )

    for rel, must_contain in [
        (("tb3_avoid", "scripts", "run_gazebo_foxglove.sh"), ["ign gazebo", "ros_gz_bridge", "rosbridge_websocket", "foxglove_bridge", "BRIDGE_HOST"]),
        (("tb3_avoid", "scripts", "gazebo_lumi_controller.py"), ["_detect_bridge_host", "_poll_cmd_inbox", "sim3d_cmd_inbox.jsonl", "bridge_host"]),
        (("tb3_avoid", "worlds", "vietnam_heritage_lumi_world.sdf"), ["robot_lumi", "DiffDrive", "gpu_lidar"]),
        (("tb3_avoid", "worlds", "hpc_campus_lumi_world.sdf"), ["robot_lumi", "DiffDrive", "gpu_lidar", "front_camera"]),
        (("tb3_avoid", "config", "lumi_gazebo_bridge.yaml"), ["/cmd_vel", "/odom", "/scan", "/camera/image_raw"]),
        (("tb3_avoid", "config", "lumi_gazebo_gui.config"), ["MinimalScene", "camera_pose", "WorldControl"]),
        (("tb3_avoid", "config", "lumi_foxglove_layout.json"), ["/camera/image_raw", "/scan", "/robot_hud"]),
    ]:
        fpath = os.path.join(ROOT_DIR, *rel)
        assert os.path.isfile(fpath), f"Missing Pure Gazebo 3D asset: {fpath}"
        with open(fpath, "r", encoding="utf-8") as f:
            src = f.read()
        for token in must_contain:
            assert token in src, f"Missing {token} in {fpath}"
        if fpath.endswith(".sh"):
            assert "\r" not in src, f"CRLF detected in {fpath}"

    # Verify standardized Web HMI is Pure Gazebo Fortress (zero RViz buttons & zero legacy 3D drawer)
    for rel in [
        ("web", "dialogue_1on1.html"),
        ("web", "assets", "js", "lumi-robotics-studio.js"),
        ("web", "assets", "js", "lumi-app.js"),
    ]:
        with open(os.path.join(ROOT_DIR, *rel), "r", encoding="utf-8") as f:
            ui_src = f.read()
        assert "rviz" not in ui_src.lower(), f"RViz reference left in {'/'.join(rel)}"
        assert "renderSim3dDrawer" not in ui_src, f"Legacy 3D drawer left in {'/'.join(rel)}"

    with open(os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"), "r", encoding="utf-8") as f:
        html_src = f.read()
    assert 'id="studioBridgeBadge"' in html_src
    assert 'id="studioFoxgloveBadge"' in html_src

    # Verify standardized Windows <-> WSL2 bridge telemetry contract
    tel = sim3d_bridge.read_sim3d_telemetry()
    assert tel["engine"] in (None, "gazebo_fortress")
    assert tel["bridge_endpoint"].startswith("ws://") and tel["bridge_endpoint"].endswith(":9090")
    assert tel["foxglove_endpoint"].startswith("ws://") and tel["foxglove_endpoint"].endswith(":8765")
    assert callable(sim3d_bridge.resolve_gazebo_bridge_host)
    assert callable(sim3d_bridge._append_cmd_inbox)


def test_voice_3d_motion_parser_vi_and_en():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "lumi_legacy_server_mod",
        os.path.join(ROOT_DIR, "legacy_standalone", "server.py"),
    )
    lumi_srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lumi_srv)

    cases = [
        ("đi về phía trước", "forward", None),
        ("đi về phía trước 2 mét", "forward", 2.0),
        ("tiến lên", "forward", None),
        ("đi thẳng 1.5m", "forward", 1.5),
        ("đi về phía sau", "backward", None),
        ("đi lùi", "backward", None),
        ("lùi lại 2 mét", "backward", 2.0),
        ("lùi", "backward", None),
        ("rẽ trái", "left", None),
        ("xoay sang phải", "right", None),
        ("quay đầu", "turn_around", None),
        ("dừng lại", "stop", None),
        ("bật chế độ tuần tra", "auto_patrol", None),
        ("move forward", "forward", None),
        ("go back", "backward", None),
        ("reverse 1.5 meters", "backward", 1.5),
    ]
    for phrase, expected_act, expected_dist in cases:
        res = lumi_srv.parse_sim3d_voice_motion(phrase)
        assert res.get("action") == expected_act, f"Failed for '{phrase}': got {res}"
        if expected_dist is not None:
            assert res.get("distance_m") == expected_dist, f"Distance mismatch for '{phrase}': got {res}"

    # Pure info questions MUST NOT trigger accidental movement
    for non_motion in [
        "Phòng Đào tạo A2-102 ở đâu?",
        "Giờ mở cửa thư viện trung tâm?",
        "Mật khẩu Wi-Fi khách của trường là gì?",
        "Tòa nhà phía sau là gì?",
    ]:
        assert lumi_srv.parse_sim3d_voice_motion(non_motion) == {}, f"False positive on '{non_motion}'"


def test_capability_registry_1200_expressions_18_and_smart_modes_8():
    from robot.lumi_core.capability_registry import (
        CAPABILITY_CATALOG,
        EXPRESSION_CATALOG,
        SMART_MODE_CATALOG,
        get_capability_summary,
        parse_advanced_motion_command,
        parse_capability_inquiry,
        parse_expression_voice_command,
        parse_smart_mode_voice_command,
        parse_vision_voice_command,
        search_capabilities,
    )

    assert len(CAPABILITY_CATALOG) >= 1200, f"Expected >= 1200 capabilities, got {len(CAPABILITY_CATALOG)}"
    assert len({c["cap_id"] for c in CAPABILITY_CATALOG}) == len(CAPABILITY_CATALOG), "Duplicate cap_ids!"
    assert len(EXPRESSION_CATALOG) == 18
    assert len(SMART_MODE_CATALOG) == 8

    summ = get_capability_summary()
    assert summ["total_domains"] == 12
    assert summ["total_capabilities"] >= 1200

    s_res = search_capabilities(query="biểu cảm", domain="facial_expression", limit=20)
    assert s_res["matched_count"] >= 18

    # Vision, Smart Mode, Expression & Advanced Motion parsers
    assert parse_vision_voice_command("Trước mặt bạn có vật cản hay đồ vật gì?") is not None
    assert parse_smart_mode_voice_command("Bật chế độ thám hiểm tự hành")["mode"] == "SMART_EXPLORE"
    assert parse_smart_mode_voice_command("chế độ trình diễn biểu cảm")["mode"] == "SHOWCASE_DEMO"
    assert parse_expression_voice_command("vẫy tay chào khách")["expression"] == "GREETING"
    assert parse_expression_voice_command("nháy mắt tinh nghịch")["expression"] == "WINK"
    assert parse_expression_voice_command("nhảy múa biểu diễn")["expression"] == "DANCING"
    assert parse_expression_voice_command("cười lên")["expression"] == "HAPPY"
    assert parse_expression_voice_command("chuyển sang biểu cảm vui vẻ")["expression"] == "HAPPY"
    # Natural conversational sentences MUST NOT be hijacked as 3D expression commands
    for convo in (
        "bạn suy nghĩ sao về tình yêu?",
        "hôm nay mình buồn quá",
        "cảm ơn nhiều nha",
        "trời hôm nay tuyệt vời quá",
        "mình tò mò về vũ trụ",
    ):
        assert parse_expression_voice_command(convo) is None, f"Expression hijacked natural chat: {convo}"
    assert parse_advanced_motion_command("quay về điểm xuất phát")["action"] == "return_home"
    assert parse_advanced_motion_command("đi hình vuông")["action"] == "pattern_square"
    assert parse_capability_inquiry("Bạn có những chức năng gì?") is True

    # Verify all 12 articulated face/body joints exist in SDF & Bridge YAML
    with open(os.path.join(ROOT_DIR, "tb3_avoid", "worlds", "hpc_campus_lumi_world.sdf"), "r", encoding="utf-8") as f:
        sdf = f.read()
    with open(os.path.join(ROOT_DIR, "tb3_avoid", "config", "lumi_gazebo_bridge.yaml"), "r", encoding="utf-8") as f:
        br = f.read()
    for jn in (
        "head_yaw", "head_pitch", "arm_left", "arm_right",
        "brow_left", "brow_right", "eyelid_left", "eyelid_right",
        "mouth_center", "mouth_corners", "cheek_blush", "alert_bar",
    ):
        assert f"/lumi/joint/{jn}" in sdf, f"Missing joint {jn} in SDF"
        assert f"/lumi/joint/{jn}" in br, f"Missing joint {jn} in bridge YAML"
    for obj_name in ("visitor_student_1", "safety_cone_1", "book_cart_obstacle", "lobby_bench_west"):
        assert obj_name in sdf, f"Missing lobby perception object {obj_name} in SDF"

    # Verify Vietnamese Heritage 3D World (Van Mieu - Quoc Tu Giam & Iconic Landmarks)
    vn_sdf_path = os.path.join(ROOT_DIR, "tb3_avoid", "worlds", "vietnam_heritage_lumi_world.sdf")
    assert os.path.isfile(vn_sdf_path), "Missing vietnam_heritage_lumi_world.sdf"
    with open(vn_sdf_path, "r", encoding="utf-8") as f:
        vn_sdf = f.read()
    for landmark in (
        "landmark_khue_van_cac",
        "landmark_chua_mot_cot",
        "landmark_ngo_mon_hue",
        "landmark_ho_guom_the_huc",
        "landmark_hoi_an",
        "landmark_bia_tien_si",
        "visitor_ao_dai_1",
        "bamboo_grove_nw",
        "robot_lumi",
        "/lumi/joint/cheek_blush",
        "vietnam_heritage/meshes/khue_van_cac.obj",
        "vietnam_heritage/meshes/chua_mot_cot.obj",
        "vietnam_heritage/meshes/ho_guom_the_huc.obj",
        "vietnam_heritage/meshes/lumi_kiosk_panel.obj",
    ):
        assert landmark in vn_sdf, f"Missing {landmark} in vietnam_heritage_lumi_world.sdf"
    for asset_rel in (
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "khue_van_cac.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "chua_mot_cot.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "ngo_mon_hue.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "ho_guom_the_huc.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "hoi_an_shophouse.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "bia_tien_si.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "meshes", "visitor_ao_dai.obj"),
        ("tb3_avoid", "models", "vietnam_heritage", "textures", "dong_son_drum.png"),
        ("tb3_avoid", "models", "vietnam_heritage", "textures", "khue_van_plaque.png"),
        ("tb3_avoid", "models", "vietnam_heritage", "textures", "roof_ngoi_do.png"),
        ("tb3_avoid", "models", "vietnam_heritage", "textures", "lumi_kiosk_ui.png"),
    ):
        assert os.path.isfile(os.path.join(ROOT_DIR, *asset_rel)), f"Missing 3D studio asset: {asset_rel}"


def test_backend_stt_music_isolation_and_tuning_keys(tmp_path):
    import importlib.util
    import math

    # 1. Verify config defaults and RuntimeSupervisor validation for acoustic isolation
    with open(os.path.join(ROOT_DIR, "config", "runtime_tuning.json"), "r", encoding="utf-8") as f:
        rt_cfg = json.load(f)
    assert rt_cfg.get("music_guard_enabled") is True
    assert rt_cfg.get("require_wake_word_during_music") is True
    assert rt_cfg.get("mic_auto_gain_control") is False

    with open(os.path.join(ROOT_DIR, "config", "audio_params.json"), "r", encoding="utf-8") as f:
        ap_cfg = json.load(f)
    assert ap_cfg.get("acoustic_isolation", {}).get("music_guard_enabled") is True
    assert ap_cfg.get("acoustic_isolation", {}).get("reject_virtual_loopback_devices") is True

    # 2. Verify backend STT music hallucination & spectral WAV classifier
    spec = importlib.util.spec_from_file_location(
        "lumi_legacy_server_ac_mod",
        os.path.join(ROOT_DIR, "legacy_standalone", "server.py"),
    )
    lumi_srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lumi_srv)

    assert lumi_srv._clean_stt_music_hallucinations("[Music]") == ""
    assert lumi_srv._clean_stt_music_hallucinations("Thank you for watching") == ""
    assert lumi_srv._clean_stt_music_hallucinations("Hãy đăng ký kênh") == ""
    assert lumi_srv._clean_stt_music_hallucinations("Phòng Đào tạo ở đâu") == "Phòng Đào tạo ở đâu"

    def _make_wav(samples, sr=16000):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        return buf.getvalue()

    sr = 16000
    n = int(sr * 1.2)
    # Continuous bass-heavy laptop music (90Hz + 140Hz)
    music_samples = [
        int(12000 * (0.6 * math.sin(2 * math.pi * 90.0 * i / sr) + 0.4 * math.sin(2 * math.pi * 140.0 * i / sr)))
        for i in range(n)
    ]
    assert lumi_srv._is_probable_music_wav(_make_wav(music_samples, sr)) is True

    # Pulsed human speech-band formants (1000Hz + 1800Hz with 45% silent pauses between syllables)
    speech_samples = []
    for i in range(n):
        t = i / float(sr)
        in_syllable = (int(t * 4) % 2) == 0
        if in_syllable:
            v = 0.6 * math.sin(2 * math.pi * 1000.0 * t) + 0.4 * math.sin(2 * math.pi * 1800.0 * t)
            speech_samples.append(int(12000 * v))
        else:
            speech_samples.append(0)
    assert lumi_srv._is_probable_music_wav(_make_wav(speech_samples, sr)) is False


def test_adaptive_super_intelligent_communication_styles_and_anti_repetition(tmp_path):
    from legacy_standalone.intelligence import ConversationEngine, EmbodiedReasoningAgent
    from legacy_standalone.runtime_supervisor import RuntimeSupervisor

    # 1. Tuning persistence & validation for ai_persona_style
    sup = RuntimeSupervisor(root_dir=str(tmp_path))
    assert sup.get_tuning().get("ai_persona_style") == "adaptive"
    saved = sup.update_tuning({"ai_persona_style": "sharp_expert"})
    assert saved["ai_persona_style"] == "sharp_expert"
    with pytest.raises(ValueError):
        sup.update_tuning({"ai_persona_style": "invalid_robot_mode"})

    # 2. Vibe analyzer precision (including false-positive guards)
    assert EmbodiedReasoningAgent.analyze_user_vibe("sao nói chuyện cứng nhắc 1 kiểu vậy")["vibe"] == "META_STYLE_CRITIQUE"
    assert EmbodiedReasoningAgent.analyze_user_vibe("thật ko")["vibe"] == "QUICK_REACTION"
    assert EmbodiedReasoningAgent.analyze_user_vibe("hôm nay mình mệt và áp lực quá")["vibe"] == "EMPATHETIC_VENT"
    assert EmbodiedReasoningAgent.analyze_user_vibe("tại sao con người hay trì hoãn")["vibe"] == "DEEP_ANALYTICAL"
    assert EmbodiedReasoningAgent.analyze_user_vibe("nên chọn nghề nào cho tương lai")["vibe"] == "PRACTICAL_SOLVER"
    # False-positive guard: "buồn ngủ" and "phòng rộng 20 mét" must NOT trigger EMPATHETIC_VENT
    assert EmbodiedReasoningAgent.analyze_user_vibe("trưa nay buồn ngủ quá")["vibe"] != "EMPATHETIC_VENT"
    assert EmbodiedReasoningAgent.analyze_user_vibe("căn phòng này rộng 20 mét")["vibe"] != "EMPATHETIC_VENT"

    # 3. Clean LLM output strips markdown & "Robot Lumi:" prefix & unwraps JSON
    txt1, exp1, _ = EmbodiedReasoningAgent._clean_llm_output(
        "Robot Lumi: **Tình yêu** là sự bình yên.", "về tình yêu", "GENERAL_CHAT"
    )
    assert txt1 == "Tình yêu là sự bình yên."
    assert exp1 in ("SPEAKING", "HAPPY", "THINKING", "PRAISING", "EMPATHETIC", "CONFUSED")
    txt2, exp2, _ = EmbodiedReasoningAgent._clean_llm_output(
        '{"text": "Đi thẳng vào vấn đề nhé.", "expression": "THINKING"}', "phân tích", "DEEP_ANALYTICAL"
    )
    assert txt2 == "Đi thẳng vào vấn đề nhé."
    assert exp2 == "THINKING"

    # 4. System prompt adapts per style and includes recent opener bans
    eng = ConversationEngine()
    sess = eng.get_or_create_session("test_prompt_sess")
    sess.recent_openers = ["nghe giọng là", "tình yêu đẹp"]
    p_sharp = EmbodiedReasoningAgent._build_natural_system_prompt(
        "tiếng Việt", persona_style="sharp_expert",
        vibe_info={"vibe": "DEEP_ANALYTICAL", "formality": "neutral", "prefer_question_ending": False},
        session=sess,
    )
    assert "Chuyên gia sắc sảo" in p_sharp
    assert "nghe giọng là" in p_sharp
    assert "KHÔNG kết thúc bằng câu hỏi" in p_sharp
    assert "kim loại và vi mạch" in p_sharp

    # 5. Distinct replies across persona styles + zero stiff clichés
    love_replies = {}
    for st in ("witty_friend", "sharp_expert", "warm_companion", "concise_direct"):
        r = eng.process_turn(
            session_id=f"test_style_{st}",
            turn_id=f"t_{st}",
            user_text="bạn nghĩ sao về tình yêu",
            target_lang="vi",
            persona_style=st,
        )
        love_replies[st] = r["text"]
        assert "kim loại và vi mạch" not in r["text"].lower()
        assert "câu hỏi rất sâu sắc" not in r["text"].lower()
    assert len(set(love_replies.values())) == 4

    # 6. Cliché-free empathy & meta-style critique handling & anti-monotone rhythm
    r_emp = eng.process_turn(
        session_id="test_rhythm_sess", turn_id="t1",
        user_text="hôm nay mình hơi mệt", target_lang="vi", persona_style="adaptive"
    )
    assert "nước ấm" not in r_emp["text"].lower()
    assert "hít thở thật sâu" not in r_emp["text"].lower()

    r_meta = eng.process_turn(
        session_id="test_rhythm_sess", turn_id="t2",
        user_text="sao cách giao tiếp của bạn cứ cứng nhắc 1 kiểu thế",
        target_lang="vi", persona_style="adaptive"
    )
    assert r_meta["intent"] == "meta_style_adaptation"
    assert not r_meta["text"].endswith("?")

    r_react = eng.process_turn(
        session_id="test_rhythm_sess", turn_id="t3",
        user_text="thật ko", target_lang="vi", persona_style="adaptive"
    )
    assert r_react["intent"] == "quick_conversational_reaction"
    assert not r_react["text"].endswith("?")


def test_brain_driven_dynamic_mp3_bar_any_random_song_and_controls():
    from legacy_standalone.intelligence import ConversationEngine, EmbodiedReasoningAgent
    from legacy_standalone.media_engine import _clean_track_meta, _pick_best_audio_format

    eng = ConversationEngine()
    sid = "test_mp3_brain_sess"

    # 1. Explicit popular song AND arbitrary unseen song both route dynamically to mp3_bar (no hardcoded embed_url)
    for idx, phrase in enumerate((
        "mở bài nơi này có anh",
        "mở bài tháng tư là lời nói dối của em",
        "bật nhạc lofi học bài",
        "mở một bài ngẫu nhiên đi",
    ), 1):
        res = eng.process_turn(session_id=sid, turn_id=f"mp3_{idx}", user_text=phrase, target_lang="vi")
        act = res.get("action") or {}
        assert act.get("type") == "OPEN_MEDIA", f"Failed OPEN_MEDIA for {phrase}: {res}"
        assert act.get("player_mode") == "mp3_bar"
        assert act.get("dynamic_brain") is True
        assert str(act.get("resolve_url", "")).startswith("/api/media/resolve?q=")
        assert not act.get("embed_url")

    # 2. Chatting normally while MP3 bar is active must NOT append legacy interruption nag
    r_chat = eng.process_turn(session_id=sid, turn_id="mp3_chat", user_text="bạn nghĩ sao về tình yêu", target_lang="vi")
    assert "đang nghe dở không" not in r_chat["text"].lower()

    # 3. Voice media controls: next, pause, resume, stop
    r_next = eng.process_turn(session_id=sid, turn_id="mp3_next", user_text="đổi bài khác", target_lang="vi")
    assert (r_next.get("action") or {}).get("type") == "OPEN_MEDIA"
    assert (r_next.get("action") or {}).get("player_mode") == "mp3_bar"
    assert (r_next.get("action") or {}).get("is_next") is True

    r_pause = eng.process_turn(session_id=sid, turn_id="mp3_pause", user_text="tạm dừng nhạc", target_lang="vi")
    assert (r_pause.get("action") or {}).get("type") == "STOP_MEDIA"

    r_resume = eng.process_turn(session_id=sid, turn_id="mp3_resume", user_text="tiếp tục phát nhạc", target_lang="vi")
    assert (r_resume.get("action") or {}).get("type") == "RESUME_MEDIA"

    r_stop = eng.process_turn(session_id=sid, turn_id="mp3_stop", user_text="tắt nhạc đi", target_lang="vi")
    assert (r_stop.get("action") or {}).get("type") == "STOP_MEDIA"
    assert (r_stop.get("action") or {}).get("status") == "STOPPED"

    # 4. LLM Brain native [PLAY_MUSIC: ...] / [PAUSE_MUSIC] / [NEXT_MUSIC] directive parsing
    txt, act = EmbodiedReasoningAgent._extract_llm_media_directive(
        "Mưa thế này nghe bài này cực hợp luôn. [PLAY_MUSIC: Thành Phố Buồn Đan Nguyên]"
    )
    assert "[PLAY_MUSIC" not in txt
    assert act["type"] == "OPEN_MEDIA"
    assert act["player_mode"] == "mp3_bar"
    assert act["brain_source"] == "llm"
    assert "Th%C3%A0nh" in act["resolve_url"] or "Thanh" in act["resolve_url"]

    # 5. Media engine metadata cleaner & direct audio format selector (rejects m3u8/HLS)
    t_clean, a_clean = _clean_track_meta("NƠI NÀY CÓ ANH | OFFICIAL MUSIC VIDEO | SƠN TÙNG M-TP", "Sơn Tùng M-TP Official")
    assert t_clean == "NƠI NÀY CÓ ANH"
    assert "OFFICIAL MUSIC VIDEO" not in t_clean.upper()
    assert "Official" not in a_clean
    url, ct, _ = _pick_best_audio_format({
        "formats": [
            {"url": "https://ex/hls.m3u8", "protocol": "m3u8_native", "acodec": "mp4a", "vcodec": "none", "ext": "mp4", "abr": 256},
            {"url": "https://ex/good.m4a", "protocol": "https", "acodec": "mp4a.40.2", "vcodec": "none", "ext": "m4a", "abr": 128},
        ]
    })
    assert url == "https://ex/good.m4a"
    assert ct == "audio/mp4"
    # Direct HLS m3u8 fallback must also be rejected for browser <audio> compatibility
    hls_url, _, _ = _pick_best_audio_format({
        "url": "https://cf-hls-media.sndcdn.com/playlist.m3u8",
        "protocol": "m3u8_native",
        "formats": [],
    })
    assert hls_url == ""

    # 6. Media voice commands must NEVER be hijacked by 3D robot motion stop parser
    from legacy_standalone.server import parse_sim3d_voice_motion
    assert parse_sim3d_voice_motion("tạm dừng nhạc") == {}
    assert parse_sim3d_voice_motion("mở bài đi về nhà") == {}
    assert parse_sim3d_voice_motion("dừng lại").get("action") == "stop"


def test_model_ai_provider_vault_and_openai_compat_resilience(tmp_path, monkeypatch):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading
    from legacy_standalone.provider_vault import ProviderVault, is_real_secret, normalize_openai_api_root
    from legacy_standalone.intelligence import EmbodiedReasoningAgent

    # 1. Placeholder keys like local_mock must NEVER show as configured/ready
    assert is_real_secret("local_mock") is False
    assert is_real_secret("your_api_key_here") is False
    assert is_real_secret("AIzaSyD1234567890abcdef1234567890") is True

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "local_mock")
    monkeypatch.setenv("GOOGLE_GENERATIVE_AI_API_KEY", "local_mock")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("LLM_API_KEY", "")
    vault = ProviderVault(root_dir=str(tmp_path), env_path=str(tmp_path / ".env"))
    st = vault.get_masked_status()
    assert st["providers"]["gemini"]["configured"] is False
    assert st["providers"]["gemini"]["masked_key"] == ""
    assert st["active_status"]["ready"] is False

    # 2. Base URL normalization must preserve /v4, /v1beta/openai, /api/v1 and only add /v1 on bare hosts
    assert normalize_openai_api_root("http://127.0.0.1:20128") == "http://127.0.0.1:20128/v1"
    assert normalize_openai_api_root("https://open.bigmodel.cn/api/paas/v4") == "https://open.bigmodel.cn/api/paas/v4"
    assert normalize_openai_api_root("https://generativelanguage.googleapis.com/v1beta/openai") == "https://generativelanguage.googleapis.com/v1beta/openai"
    assert EmbodiedReasoningAgent._normalize_openai_chat_url("https://open.bigmodel.cn/api/paas/v4") == "https://open.bigmodel.cn/api/paas/v4/chat/completions"

    # 3. _call_openai sends User-Agent, omits frequency_penalty, and auto-retries with max_completion_tokens on HTTP 400
    seen_requests = []

    class _MockLLMHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            seen_requests.append({"ua": self.headers.get("User-Agent", ""), "body": body})
            if "max_tokens" in body:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":{"message":"Unsupported parameter: max_tokens"}}')
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "choices": [{"message": {"content": "Xin chào, kết nối Model AI thành công rồi nhé!"}}]
            }).encode("utf-8"))

    srv = HTTPServer(("127.0.0.1", 0), _MockLLMHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{port}/v1")
        monkeypatch.setenv("LLM_MODEL", "reasoning-test-model")
        res = EmbodiedReasoningAgent._call_openai("chào bạn", "vi", "sk-test-real-key-1234567890", None)
        assert res is not None
        assert res["source"] == "live_llm"
        assert "kết nối Model AI thành công" in res["text"]
        assert len(seen_requests) == 2
        assert "RobotLumi" in seen_requests[0]["ua"]
        assert "frequency_penalty" not in seen_requests[0]["body"]
        assert "presence_penalty" not in seen_requests[0]["body"]
        assert "max_completion_tokens" in seen_requests[1]["body"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 4. Exclusive replace_provider deletes ALL old provider keys from .env, robot/.env, and os.environ
    (tmp_path / "robot").mkdir(parents=True, exist_ok=True)
    v2 = ProviderVault(
        root_dir=str(tmp_path),
        env_path=str(tmp_path / ".env"),
        robot_env_path=str(tmp_path / "robot" / ".env"),
    )
    r_oai = v2.save_updates(
        {
            "OPENAI_API_KEY": "sk-old-9router-key-1234567890",
            "LLM_API_KEY": "sk-old-9router-key-1234567890",
            "OPENAI_BASE_URL": "http://127.0.0.1:20128/v1",
            "LLM_ENDPOINT": "http://127.0.0.1:20128/v1/chat/completions",
            "LLM_MODEL": "gh/gpt-4o-mini",
            "LLM_FAILOVER_ORDER": "kb,openai,offline_rules",
        },
        replace_provider="openai",
    )
    assert "OPENAI_API_KEY" in r_oai["updated_keys"]
    assert os.environ.get("OPENAI_API_KEY") == "sk-old-9router-key-1234567890"

    # Now save Gemini -> old OpenAI/9Router keys MUST be physically purged!
    r_gem = v2.save_updates(
        {
            "GEMINI_API_KEY": "AIzaSyNewExclusiveGeminiKey987654321",
            "GEMINI_MODEL": "gemini-2.5-flash",
            "GEMINI_VISION_MODEL": "gemini-2.5-flash",
            "LLM_FAILOVER_ORDER": "kb,gemini,offline_rules",
        },
        replace_provider="gemini",
    )
    assert "OPENAI_API_KEY" in r_gem["removed_keys"]
    assert not os.environ.get("OPENAI_API_KEY")
    assert not os.environ.get("OPENAI_BASE_URL")
    assert not os.environ.get("LLM_MODEL")
    env_txt = (tmp_path / ".env").read_text(encoding="utf-8")
    robot_env_txt = (tmp_path / "robot" / ".env").read_text(encoding="utf-8")
    assert "OPENAI_API_KEY=" not in env_txt
    assert "sk-old-9router-key" not in env_txt
    assert "OPENAI_API_KEY=" not in robot_env_txt
    assert "GEMINI_API_KEY=AIzaSyNewExclusiveGeminiKey987654321" in env_txt
    st2 = v2.get_masked_status()
    assert st2["providers"]["gemini"]["configured"] is True
    assert st2["providers"]["openai"]["configured"] is False

    # Now switch to Ollama -> Gemini key MUST be physically purged too!
    r_oll = v2.save_updates(
        {
            "LOCAL_LLM_URL": "http://127.0.0.1:11434",
            "LOCAL_LLM_MODEL": "qwen2.5:3b",
            "LLM_FAILOVER_ORDER": "kb,ollama,offline_rules",
        },
        replace_provider="ollama",
    )
    assert "GEMINI_API_KEY" in r_oll["removed_keys"]
    assert not os.environ.get("GEMINI_API_KEY")
    assert "GEMINI_API_KEY=" not in (tmp_path / ".env").read_text(encoding="utf-8")
    st3 = v2.get_masked_status()
    assert st3["providers"]["gemini"]["configured"] is False
    assert st3["providers"]["openai"]["configured"] is False


def test_google_ai_studio_aq_auth_key_support(tmp_path, monkeypatch):
    from legacy_standalone.provider_vault import ProviderVault, is_gemini_key
    from legacy_standalone.intelligence import EmbodiedReasoningAgent
    from legacy_standalone.runtime_supervisor import RuntimeSupervisor
    from legacy_standalone.security_guard import scrub_secrets

    aq_key = "AQ.Ab8RN6DemoAuthKey1234567890_abcdefgh"
    assert is_gemini_key(aq_key) is True
    assert is_gemini_key("AIzaSyDemoStandardKey1234567890abcdef") is True
    assert is_gemini_key("sk-not-gemini-1234567890abcdef") is False
    assert is_gemini_key("local_mock") is False

    # Secret scrubber must redact AQ. Google AI Studio auth keys
    scrubbed = scrub_secrets(f"leaked key {aq_key} in output")
    assert aq_key not in scrubbed
    assert "Ab8RN6DemoAuthKey" not in scrubbed

    monkeypatch.setenv("GEMINI_API_KEY", aq_key)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("LLM_FAILOVER_ORDER", "kb,gemini,offline_rules")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_ENDPOINT", raising=False)

    vault = ProviderVault(root_dir=str(tmp_path), env_path=str(tmp_path / ".env"))
    st = vault.get_masked_status()
    assert st["providers"]["gemini"]["configured"] is True
    assert st["providers"]["gemini"]["ready"] is True
    assert st["active_status"]["ready"] is True
    assert st["active_status"]["provider"] == "gemini"
    assert st["active_status"]["model"] == "gemini-3.5-flash-lite"
    assert aq_key not in json.dumps(st)
    assert st["providers"]["gemini"]["masked_key"].startswith("AQ.A")
    assert st["providers"]["gemini"]["masked_key"].endswith("efgh")

    monkeypatch.setattr(EmbodiedReasoningAgent, "is_test_environment", classmethod(lambda cls: False))
    assert EmbodiedReasoningAgent.has_live_llm_backend() is True

    sup = RuntimeSupervisor(root_dir=str(tmp_path))
    caps = sup.discover_capabilities(force_refresh=True)["capabilities"]
    assert caps["cloud_llm"]["ready"] is True
    assert "gemini-3.5-flash-lite" in caps["cloud_llm"]["detail"]


def test_gemini_4_hydrogen_interactions_api_standard_config(monkeypatch):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading
    from legacy_standalone.intelligence import EmbodiedReasoningAgent, SessionState

    seen = []

    class _MockInteractionsHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            seen.append({"key": self.headers.get("x-goog-api-key", ""), "body": body})
            turn = len(seen)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "id": f"v1_inter_turn_{turn}",
                "status": "completed",
                "model": body.get("model"),
                "steps": [
                    {"type": "thought", "signature": "sig_demo"},
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": f"Xin chào từ Gemini 4 Hydrogen lượt {turn}!"}],
                    },
                ],
            }).encode("utf-8"))

    srv = HTTPServer(("127.0.0.1", 0), _MockInteractionsHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("GEMINI_INTERACTIONS_URL", f"http://127.0.0.1:{port}/v1beta/interactions")
        monkeypatch.setenv("GEMINI_MODEL", "models/gemini-4-hydrogen")
        monkeypatch.setenv("GEMINI_THINKING_LEVEL", "high")
        sess = SessionState("inter_test_sess")

        r1 = EmbodiedReasoningAgent._call_gemini("Chào Lumi!", "vi", "AQ.Ab8RN6TestKey1234567890_demo", sess)
        assert r1 is not None
        assert r1["source"] == "live_llm"
        assert r1["model"] == "models/gemini-4-hydrogen"
        assert "Gemini 4 Hydrogen lượt 1" in r1["text"]
        assert seen[0]["key"] == "AQ.Ab8RN6TestKey1234567890_demo"
        assert seen[0]["body"]["model"] == "models/gemini-4-hydrogen"
        assert seen[0]["body"]["tools"] == [{"type": "url_context"}]
        assert seen[0]["body"]["generation_config"] == {"max_output_tokens": 65536, "thinking_level": "high"}
        assert sess.gemini_interaction_id == "v1_inter_turn_1"

        # Turn 2 must chain previous_interaction_id automatically
        r2 = EmbodiedReasoningAgent._call_gemini("Tiếp tục nhé", "vi", "AQ.Ab8RN6TestKey1234567890_demo", sess)
        assert r2 is not None
        assert "lượt 2" in r2["text"]
        assert seen[1]["body"].get("previous_interaction_id") == "v1_inter_turn_1"
        assert sess.gemini_interaction_id == "v1_inter_turn_2"
    finally:
        srv.shutdown()
        srv.server_close()


def test_live_crypto_briefing_synthesis_and_paragraph_preservation(monkeypatch):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading
    from legacy_standalone.intelligence import EmbodiedReasoningAgent, LiveWebSearchTool

    # 1. _clean_llm_output preserves crisp multi-paragraph breaks while stripping Markdown
    multi = (
        "Sáng nay (07/12/2026), **Bitcoin (BTC)** tăng khoảng 7,57% trong 24 giờ qua.\n\n"
        "Lý do chính là thị trường phục hồi kỹ thuật và tâm lý tích cực trở lại.\n\n"
        "Bạn có muốn xem thêm ETH và SOL không?"
    )
    cleaned, _, _ = EmbodiedReasoningAgent._clean_llm_output(multi, "btc tăng bao nhiêu", "DEEP_ANALYTICAL")
    assert "**" not in cleaned
    assert cleaned.count("\n") == 2
    assert cleaned.startswith("Sáng nay (07/12/2026), Bitcoin (BTC)")

    # 2. Compact VND & USD Vietnamese formatting helpers
    assert LiveWebSearchTool._format_vnd_compact(1_218_071_070) == "~1,22 tỷ VNĐ"
    assert LiveWebSearchTool._format_usd_vn(46958.0) == "$46.958"

    # 3. _synthesize_live_web_answer feeds live CoinGecko + Google News RSS into Gemini Interactions API
    captured = []

    class _MockBriefingHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            captured.append(body)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "id": "v1_brief_1",
                "status": "completed",
                "steps": [{
                    "type": "model_output",
                    "content": [{
                        "type": "text",
                        "text": (
                            "Sáng nay (07/12/2026), Bitcoin (BTC) tăng khoảng 7,57% trong 24 giờ qua, giao dịch quanh mức $46.958 USD (~1,22 tỷ VNĐ).\n"
                            "Lý do chính là thị trường giải tỏa tâm lý lo ngại bảo mật lượng tử cùng lực mua bắt đáy.\n"
                            "Bạn có muốn xem nhanh mức tăng của ETH và SOL không?"
                        ),
                    }],
                }],
            }).encode("utf-8"))

    srv = HTTPServer(("127.0.0.1", 0), _MockBriefingHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("GEMINI_API_KEY", "AQ.Ab8RN6BriefingTestKey1234567890")
        monkeypatch.setenv("GEMINI_MODEL", "models/gemini-4-hydrogen")
        monkeypatch.setenv("GEMINI_INTERACTIONS_URL", f"http://127.0.0.1:{port}/v1beta/interactions")
        mock_search_res = {
            "mode": "crypto",
            "date_vn": "07/12/2026",
            "time_of_day_vn": "Sáng nay",
            "retrieved_at": "09:30:00 07/12/2026 (GMT+7)",
            "market_snapshot": {
                "token_name": "Bitcoin",
                "symbol": "BTC",
                "price_usd": 46958.0,
                "price_vnd": 1_218_000_000.0,
                "price_vnd_compact": "~1,22 tỷ VNĐ",
                "change_24h_pct": 7.57,
                "low_24h_usd": 43426.0,
                "high_24h_usd": 47139.0,
                "peers": [{"symbol": "ETH", "price_usd": 1455.96, "change_24h": 6.81}],
            },
            "news_headlines": [
                {"pub_date": "Mon, 07 Dec 2026", "title": "Bitcoin phục hồi trên 46.000 USD, tìm giải pháp khắc chế máy tính lượng tử"}
            ],
        }
        out = EmbodiedReasoningAgent._synthesize_live_web_answer(
            "hôm nay thị trường crypto khởi sắc btc tăng bn %", mock_search_res, "vi", None
        )
        assert "Dữ liệu trực tuyến mới nhất" not in out
        assert "[1]" not in out
        assert "Sáng nay (07/12/2026)" in out
        assert "~1,22 tỷ VNĐ" in out
        assert "lượng tử" in out
        assert "ETH" in out
        assert len(captured) == 1
        assert "46,958" in captured[0]["input"]
        assert "lượng tử" in captured[0]["input"]
    finally:
        srv.shutdown()
        srv.server_close()







