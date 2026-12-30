#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/runtime/supervisor.py
Bo Giam sat Tu van hanh 24/7, Tu kiem tra 10 buoc POST, Tu do 9 nang luc (30s),
Xoay vong log JSONL (5 MB x 5), Sao luu nong SQLite, Quan ly Pin BMS 3 nguong
va Quan ly 16 thong so tinh chinh nong (config/runtime_tuning.json) cho Robot Lumi v9.0.
"""
import concurrent.futures
import copy
import glob
import json
import math
import os
import select
import shutil
import socket
import sqlite3
import tarfile
import tempfile
import threading
import time
import urllib.request
from datetime import datetime


VALID_AI_PERSONA_STYLES = (
    "adaptive",
    "witty_friend",
    "sharp_expert",
    "warm_companion",
    "concise_direct",
)

DEFAULT_RUNTIME_TUNING = {
    "startup_listen_mode": "AUTO_FREE",
    "wake_words": "lumi, ban lumi, hey lumi, lumi oi",
    "followup_window_sec": 25,
    "mic_rms_threshold_db": -38,
    "music_guard_enabled": True,
    "require_wake_word_during_music": True,
    "mic_auto_gain_control": False,
    "utterance_debounce_ms": 650,
    "echo_cooldown_ms": 450,
    "echo_similarity_pct": 70,
    "filler_audio_delay_ms": 1800,
    "tts_speaking_rate": 1.0,
    "tts_volume_pct": 95,
    "privacy_reset_sec": 180,
    "kb_match_threshold": 0.85,
    "history_context_turns": 8,
    "ai_persona_style": "adaptive",
    "daily_cloud_llm_limit": 500,
    "nav_max_linear_vel": 0.22,
    "obstacle_stop_dist_m": 0.45,
}

TUNING_BOUNDS = {
    "followup_window_sec": (10, 120, int),
    "mic_rms_threshold_db": (-55, -20, int),
    "utterance_debounce_ms": (300, 1500, int),
    "echo_cooldown_ms": (200, 1200, int),
    "echo_similarity_pct": (50, 90, int),
    "filler_audio_delay_ms": (800, 5000, int),
    "tts_speaking_rate": (0.75, 1.35, float),
    "tts_volume_pct": (0, 100, int),
    "privacy_reset_sec": (30, 600, int),
    "kb_match_threshold": (0.65, 0.98, float),
    "history_context_turns": (2, 12, int),
    "daily_cloud_llm_limit": (0, 10000, int),
    "nav_max_linear_vel": (0.05, 0.50, float),
    "obstacle_stop_dist_m": (0.25, 1.20, float),
}


def _atomic_replace_retry(src: str, dst: str, retries: int = 4, delay_s: float = 0.025):
    """Atomic os.replace with short backoff for transient Windows Defender/indexer locks (#68)."""
    last_exc = None
    for i in range(max(1, retries)):
        try:
            os.replace(src, dst)
            return
        except PermissionError as exc:
            last_exc = exc
            if i + 1 < retries:
                time.sleep(delay_s * (i + 1))
    if last_exc is not None:
        raise last_exc


def _tcp_probe(host: str, port: int, timeout: float = 0.12) -> bool:
    """Non-blocking TCP port probe with strict select() deadline (never stalls 2s on Windows SYN retry)."""
    sock = None
    try:
        target = "127.0.0.1" if str(host or "").strip().lower() in ("localhost", "::1", "") else str(host).strip()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setblocking(False)
        err = sock.connect_ex((target, int(port)))
        if err == 0:
            return True
        _, w, e = select.select([], [sock], [sock], max(0.03, min(0.25, float(timeout))))
        if w and not e:
            return sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) == 0
        return False
    except OSError:
        return False
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


class RuntimeSupervisor:
    def __init__(self, root_dir: str, db_path: str = None, security_guard=None, training_engine=None, provider_vault=None):
        self._lock = threading.RLock()
        self.root_dir = root_dir
        self.db_path = db_path or os.path.join(root_dir, "data", "robot_local_store.db")
        self.tuning_path = os.path.join(root_dir, "config", "runtime_tuning.json")
        self.runtime_tuning_path = os.path.join(root_dir, "data", "runtime", "runtime_tuning.json")
        self.audio_params_path = os.path.join(root_dir, "config", "audio_params.json")
        self.log_path = os.path.join(root_dir, "logs", "session_metrics.jsonl")
        self.backup_dir = os.path.join(root_dir, "data", "backups")
        self.audio_fixed_dir = os.path.join(root_dir, "robot", "audio_fixed")
        self.kb_csv_path = os.path.join(root_dir, "data", "kb_seed.csv")

        self.security_guard = security_guard
        self.training_engine = training_engine
        self.provider_vault = provider_vault

        self.started_monotonic = time.monotonic()
        self.started_at_iso = datetime.now().isoformat(timespec="seconds")
        self.log_rotations = 0
        self.client_recovery_count = 0
        self.last_client_heartbeat = None
        self.client_fsm_state = "BOOTING"
        self.hardware_mute_detected = False
        self.battery_pct = None  # None when running on AC / desktop without BMS

        self._cap_cache = {"ts": 0.0, "data": None, "refreshing": False}
        self._post_report = None
        self._tuning_cache = self._load_tuning()

    def get_uptime_seconds(self) -> float:
        return round(max(0.0, time.monotonic() - self.started_monotonic), 1)

    # ----------------- 16 Live-Tunable Runtime Parameters -----------------

    def _load_tuning(self) -> dict:
        data = dict(DEFAULT_RUNTIME_TUNING)
        for path in (self.tuning_path, getattr(self, "runtime_tuning_path", "")):
            if path and os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    if isinstance(raw, dict):
                        for k in DEFAULT_RUNTIME_TUNING:
                            if k in raw:
                                data[k] = raw[k]
                except Exception:
                    pass
        return data

    def get_tuning(self) -> dict:
        with self._lock:
            return dict(self._tuning_cache)

    def update_tuning(self, updates: dict, reset_defaults: bool = False) -> dict:
        with self._lock:
            merged = dict(DEFAULT_RUNTIME_TUNING) if reset_defaults else dict(self._tuning_cache)
            if isinstance(updates, dict) and not reset_defaults:
                for k, v in updates.items():
                    if k not in DEFAULT_RUNTIME_TUNING:
                        continue
                    if k == "startup_listen_mode":
                        mode = str(v).strip().upper()
                        if mode not in ("AUTO_FREE", "WAKE_WORD"):
                            raise ValueError("startup_listen_mode phải là AUTO_FREE hoặc WAKE_WORD")
                        merged[k] = mode
                    elif k == "wake_words":
                        merged[k] = str(v).strip()[:200] or DEFAULT_RUNTIME_TUNING["wake_words"]
                    elif k == "ai_persona_style":
                        p_style = str(v).strip().lower()
                        if p_style not in VALID_AI_PERSONA_STYLES:
                            raise ValueError(
                                f"ai_persona_style phải thuộc {', '.join(VALID_AI_PERSONA_STYLES)}"
                            )
                        merged[k] = p_style
                    elif k in ("music_guard_enabled", "require_wake_word_during_music", "mic_auto_gain_control"):
                        if isinstance(v, str):
                            merged[k] = v.strip().lower() in ("1", "true", "yes", "on")
                        else:
                            merged[k] = bool(v)
                    elif k in TUNING_BOUNDS:
                        if isinstance(v, bool) or v is None:
                            raise ValueError(f"Thông số {k} phải là số hợp lệ")
                        lo, hi, caster = TUNING_BOUNDS[k]
                        f_check = float(v)
                        if not math.isfinite(f_check):
                            raise ValueError(f"Thông số {k} phải là số hữu hạn trong [{lo}, {hi}]")
                        num = caster(f_check) if caster is int else caster(v)
                        if num < lo or num > hi:
                            raise ValueError(f"Thông số {k} phải nằm trong [{lo}, {hi}]")
                        merged[k] = round(num, 3) if caster is float else num

            target_path = getattr(self, "runtime_tuning_path", self.tuning_path)
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".tuning_", suffix=".json", dir=os.path.dirname(target_path), text=True)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tf:
                    json.dump(merged, tf, ensure_ascii=False, indent=2)
                    tf.write("\n")
                    tf.flush()
                    os.fsync(tf.fileno())
                _atomic_replace_retry(tmp, target_path)
            except Exception:
                if os.path.exists(tmp):
                    os.unlink(tmp)
                raise

            self._tuning_cache = merged
            os.environ["DAILY_CLOUD_LLM_LIMIT"] = str(merged["daily_cloud_llm_limit"])
            return dict(merged)

    # ----------------- Audio Profile (config/audio_params.json) -----------------

    def get_audio_profile(self) -> dict:
        if os.path.isfile(self.audio_params_path):
            try:
                st = os.stat(self.audio_params_path)
                sig = (st.st_mtime_ns, st.st_size)
                cached = getattr(self, "_audio_prof_cache", None)
                if cached and cached[0] == sig:
                    return copy.deepcopy(cached[1])
                with open(self.audio_params_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._audio_prof_cache = (sig, data)
                return copy.deepcopy(data)
            except Exception:
                pass
        return {}

    def update_audio_profile(self, updates: dict) -> dict:
        if not isinstance(updates, dict):
            raise ValueError("Audio profile updates must be a JSON object.")
        with self._lock:
            current = self.get_audio_profile()
            for section in ("hardware", "earcons", "dual_voice_code_switching", "language_voices", "styles", "default_gender"):
                if section in updates:
                    if isinstance(updates[section], dict) and isinstance(current.get(section), dict):
                        current[section].update(updates[section])
                    else:
                        current[section] = updates[section]
            os.makedirs(os.path.dirname(self.audio_params_path), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".audio_", suffix=".json", dir=os.path.dirname(self.audio_params_path), text=True)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tf:
                    json.dump(current, tf, ensure_ascii=False, indent=2)
                    tf.write("\n")
                    tf.flush()
                    os.fsync(tf.fileno())
                _atomic_replace_retry(tmp, self.audio_params_path)
            except Exception:
                if os.path.exists(tmp):
                    os.unlink(tmp)
                raise
            return current

    # ----------------- Battery BMS 3-Tier Policy -----------------

    def update_battery_state(self, pct: float) -> dict:
        with self._lock:
            try:
                val = float(pct)
            except (ValueError, TypeError):
                return self.get_battery_policy()
            if not math.isfinite(val):
                return self.get_battery_policy()
            self.battery_pct = max(0.0, min(100.0, val))
            return self.get_battery_policy()

    def get_battery_policy(self) -> dict:
        pct = self.battery_pct
        if pct is None:
            return {"measured": False, "pct": None, "level": "AC_POWER", "nav_allowed": True, "dim_screen": False, "safe_shutdown": False}
        if pct <= 8.0:
            self.wal_checkpoint()
            return {"measured": True, "pct": pct, "level": "CRITICAL_RED", "nav_allowed": False, "dim_screen": True, "safe_shutdown": True}
        if pct <= 15.0:
            return {"measured": True, "pct": pct, "level": "LOW_ORANGE", "nav_allowed": False, "dim_screen": True, "safe_shutdown": False}
        if pct <= 25.0:
            return {"measured": True, "pct": pct, "level": "WARN_YELLOW", "nav_allowed": False, "dim_screen": False, "safe_shutdown": False}
        return {"measured": True, "pct": pct, "level": "NORMAL", "nav_allowed": True, "dim_screen": False, "safe_shutdown": False}

    # ----------------- 10-Step Power-On Self-Test (POST) -----------------

    def run_post_diagnostics(self, estop_locked: bool = False, check_internet: bool = False) -> dict:
        steps = []
        now_dt = datetime.now()

        # POST-01: System Clock Sanity
        clock_ok = now_dt.year >= 2024
        steps.append({"step": "POST-01", "name": "System Clock Sanity", "ok": clock_ok, "detail": now_dt.isoformat(timespec="seconds")})

        # POST-02: Audio Ownership & Sink/Source Pinning
        owner = os.environ.get("LUMI_AUDIO_OWNER", "WEB_BROWSER")
        in_m = os.environ.get("AUDIO_INPUT_MATCH", "ReSpeaker|Jabra|USB")
        out_m = os.environ.get("AUDIO_OUTPUT_MATCH", "Speaker|Jabra|USB")
        steps.append({"step": "POST-02", "name": "Audio Pinning & Owner", "ok": owner in ("WEB_BROWSER", "ROS2_BOARD"), "detail": f"owner={owner}, in={in_m}, out={out_m}"})

        # POST-03: Hardware Mute Detection
        steps.append({"step": "POST-03", "name": "Hardware Mute Guard", "ok": not self.hardware_mute_detected, "detail": "Hardware Mute đang bật" if self.hardware_mute_detected else "Không phát hiện kẹt tắt âm vật lý"})

        # POST-04: SQLite Integrity & Free Disk Space
        db_ok = True
        disk_gb = 0.0
        try:
            usage = shutil.disk_usage(self.root_dir)
            disk_gb = round(usage.free / (1024 ** 3), 2)
            if os.path.isfile(self.db_path):
                conn = sqlite3.connect(self.db_path, timeout=3.0)
                try:
                    res = conn.execute("PRAGMA quick_check").fetchone()
                    db_ok = bool(res and str(res[0]).lower() == "ok")
                finally:
                    conn.close()
        except Exception:
            db_ok = False
        steps.append({"step": "POST-04", "name": "SQLite & Disk Health", "ok": db_ok and disk_gb >= 0.5, "detail": f"SQLite={'OK' if db_ok else 'ERR'}, free={disk_gb} GB"})

        # POST-05: True Internet / Captive Portal Probe (HTTP 204)
        inet_detail = "Bỏ qua khi offline/test"
        inet_ok = True
        if check_internet:
            try:
                req = urllib.request.Request("http://connectivitycheck.gstatic.com/generate_204")
                with urllib.request.urlopen(req, timeout=1.5) as resp:
                    inet_ok = resp.status == 204
                    inet_detail = "HTTP 204 OK (Không bị Captive Portal)" if inet_ok else f"Phát hiện Captive Portal (HTTP {resp.status})"
            except Exception:
                inet_ok = False
                inet_detail = "Ngoại tuyến — kích hoạt tự vận hành cục bộ"
        steps.append({"step": "POST-05", "name": "Captive Portal / Internet Probe", "ok": inet_ok, "detail": inet_detail})

        # POST-06: Offline 5-Language WAV & Earcons Audit
        wavs = glob.glob(os.path.join(self.audio_fixed_dir, "*.wav"))
        has_zh = os.path.isfile(os.path.join(self.audio_fixed_dir, "filler_zh.wav"))
        has_earcon = os.path.isfile(os.path.join(self.audio_fixed_dir, "earcon_boot_ready.wav"))
        wav_ok = len(wavs) >= 25 and has_zh and has_earcon
        steps.append({"step": "POST-06", "name": "Offline 5-Lang WAV & Earcons", "ok": wav_ok, "detail": f"{len(wavs)} tệp WAV (zh={'OK' if has_zh else 'MISS'}, earcons={'OK' if has_earcon else 'MISS'})"})

        # POST-07: E-Stop Initial State
        steps.append({"step": "POST-07", "name": "E-Stop Safety State", "ok": not estop_locked, "detail": "Đang khóa E-Stop" if estop_locked else "Sẵn sàng an toàn (SAFE)"})

        # POST-08: Local Model / KB Warm-Up Readiness
        kb_exists = os.path.isfile(self.kb_csv_path)
        steps.append({"step": "POST-08", "name": "Local KB & Model Readiness", "ok": kb_exists, "detail": "kb_seed.csv + FTS5 sẵn sàng" if kb_exists else "Thiếu data/kb_seed.csv"})

        # POST-09: Local Discovery / Host Address
        host = os.environ.get("LUMI_SERVER_HOST", "127.0.0.1")
        port = os.environ.get("LUMI_SERVER_PORT", os.environ.get("UI_PORT", "8085"))
        steps.append({"step": "POST-09", "name": "Local Discovery", "ok": True, "detail": f"http://{host}:{port} (lumi-hpc.local:{port})"})

        # POST-10: Client Autonomous Heartbeat
        hb_ok = self.last_client_heartbeat is not None
        steps.append({"step": "POST-10", "name": "Autonomous Browser Heartbeat", "ok": True, "detail": f"FSM={self.client_fsm_state}" if hb_ok else "Chờ nhịp tim đầu tiên từ giao diện"})

        report = {
            "checked_at": now_dt.isoformat(timespec="seconds"),
            "passed": sum(1 for s in steps if s["ok"]),
            "total": len(steps),
            "all_ok": all(s["ok"] for s in steps),
            "steps": steps,
        }
        self._post_report = report
        return report

    def record_client_heartbeat(self, fsm_state: str = "", recovery_count: int = 0, hardware_mute: bool = False):
        with self._lock:
            self.last_client_heartbeat = datetime.now().isoformat(timespec="seconds")
            if fsm_state:
                self.client_fsm_state = str(fsm_state)[:40]
            try:
                self.client_recovery_count = max(0, int(recovery_count))
            except (TypeError, ValueError):
                pass
            self.hardware_mute_detected = bool(hardware_mute)

    # ----------------- 30-Second Live 9-Capability Discovery -----------------

    def discover_capabilities(self, force_refresh: bool = False) -> dict:
        now = time.monotonic()
        stale_data = None
        trigger_bg = False
        with self._lock:
            cached = self._cap_cache.get("data")
            age = now - float(self._cap_cache.get("ts") or 0.0)
            if not force_refresh and cached and age < 30.0:
                return cached
            if not force_refresh and cached and age >= 30.0:
                stale_data = cached
                if not self._cap_cache.get("refreshing"):
                    self._cap_cache["refreshing"] = True
                    trigger_bg = True

        if stale_data is not None:
            if trigger_bg:
                def _bg_cap():
                    try:
                        self._compute_capabilities()
                    finally:
                        with self._lock:
                            self._cap_cache["refreshing"] = False
                threading.Thread(target=_bg_cap, daemon=True, name="lumi-cap-refresh").start()
            return stale_data

        return self._compute_capabilities()

    def _compute_capabilities(self) -> dict:
        now = time.monotonic()
        # 1. Cloud LLM (Trung thực 100%: loại bỏ khóa mẫu placeholder & kiểm tra cổng cục bộ 9Router)
        _placeholders = ("local_mock", "your_", "your-", "changeme", "placeholder", "sk-xxx", "example")

        def _is_real_key(k: str) -> bool:
            s = (k or "").strip()
            if len(s) < 16:
                return False
            low = s.lower()
            return not any(m in low for m in _placeholders)

        gem_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
        has_gemini = _is_real_key(gem_key) and gem_key.startswith(("AIza", "AQ."))

        oai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
        oai_url = (os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "").strip()
        has_openai = _is_real_key(oai_key)
        oai_local_port = None
        if oai_url:
            try:
                from urllib.parse import urlparse
                pu = urlparse(oai_url if "://" in oai_url else f"http://{oai_url}")
                if pu.hostname in ("127.0.0.1", "localhost", "::1"):
                    oai_local_port = pu.port or (443 if pu.scheme == "https" else 80)
            except Exception:
                pass

        ollama_url = (os.environ.get("LOCAL_LLM_URL") or "http://127.0.0.1:11434").rstrip("/")
        ollama_host, ollama_port = "127.0.0.1", 11434
        try:
            from urllib.parse import urlparse
            po = urlparse(ollama_url if "://" in ollama_url else f"http://{ollama_url}")
            ollama_host = po.hostname or "127.0.0.1"
            ollama_port = po.port or (443 if po.scheme == "https" else 80)
        except Exception:
            pass

        try:
            from lumi_os.server.sim3d_bridge import resolve_gazebo_bridge_host
            ros_host = resolve_gazebo_bridge_host()
        except Exception:
            ros_host = os.environ.get("ROS2_BRIDGE_HOST", "127.0.0.1")
        ros_port = int(os.environ.get("ROS2_BRIDGE_PORT", "9090"))

        mqtt_host = os.environ.get("MQTT_BROKER_HOST", "127.0.0.1")
        mqtt_port = int(os.environ.get("MQTT_BROKER_PORT", "1883"))

        # Run all 4 independent local port probes IN PARALLEL with strict 120ms non-blocking select() ceiling
        def _probe_ollama():
            if not _tcp_probe(ollama_host, ollama_port, timeout=0.12):
                return False
            try:
                with urllib.request.urlopen(f"{ollama_url}/api/tags", timeout=0.35) as resp:
                    return resp.status == 200
            except Exception:
                return False

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            f_oai = pool.submit(_tcp_probe, "127.0.0.1", oai_local_port, 0.12) if oai_local_port else None
            f_oll = pool.submit(_probe_ollama)
            f_ros = pool.submit(_tcp_probe, ros_host, ros_port, 0.12)
            f_mqt = pool.submit(_tcp_probe, mqtt_host, mqtt_port, 0.12)
            oai_local_ok = f_oai.result() if f_oai is not None else True
            ollama_ok = f_oll.result()
            ros_ok = f_ros.result()
            mqtt_ok = f_mqt.result()

        oai_local_down = False
        if oai_local_port is not None and not oai_local_ok:
            has_openai = False
            oai_local_down = True

        usage = self.security_guard.get_daily_usage() if self.security_guard else {"cloud_llm_calls": 0, "daily_limit": 500, "exhausted": False}
        cloud_ready = (has_gemini or has_openai) and not usage.get("exhausted", False)
        fo_raw = (os.environ.get("LLM_FAILOVER_ORDER") or "kb,gemini,openai").lower()
        prefer_oai = fo_raw.find("openai") != -1 and (fo_raw.find("gemini") == -1 or fo_raw.find("openai") < fo_raw.find("gemini"))
        if has_openai and (prefer_oai or not has_gemini):
            active_mdl = os.environ.get("LLM_MODEL", "gpt-4o-mini")
        elif has_gemini:
            active_mdl = os.environ.get("GEMINI_MODEL", "models/gemini-4-hydrogen")
        else:
            active_mdl = ""
        if cloud_ready:
            cloud_detail = f"{active_mdl} ({usage['cloud_llm_calls']}/{usage['daily_limit']} lượt hôm nay)"
        elif oai_local_down:
            cloud_detail = f"Chưa bật 9Router/Proxy tại {oai_url} (đang chạy kịch bản ngoại tuyến)"
        else:
            cloud_detail = "Chưa có API Key hợp lệ (đang chạy kịch bản ngoại tuyến)"

        # 3. Server STT
        has_groq_stt = bool((os.environ.get("GROQ_API_KEY") or "").strip())
        has_faster_whisper = False
        try:
            import importlib.util
            has_faster_whisper = importlib.util.find_spec("faster_whisper") is not None
        except Exception:
            pass
        stt_ready = has_faster_whisper or has_groq_stt or has_openai or has_gemini
        if has_faster_whisper:
            stt_detail = "faster-whisper cục bộ"
        elif has_groq_stt or has_openai:
            stt_detail = "Groq/OpenAI Whisper Cloud"
        elif has_gemini:
            stt_detail = "Gemini Multimodal Audio STT + Web Speech API"
        else:
            stt_detail = "Web Speech API trình duyệt (chưa cấu hình STT Cloud/Local)"

        # 5. Offline KB & LearnedKnowledge
        kb_rows = 0
        if os.path.isfile(self.kb_csv_path):
            try:
                with open(self.kb_csv_path, "r", encoding="utf-8-sig") as f:
                    kb_rows = max(0, sum(1 for _ in f) - 1)
            except Exception:
                pass
        learned_cnt = self.training_engine.get_counts()["learned_count"] if self.training_engine else 0

        # 6. Offline Audio (30 WAVs)
        wav_files = glob.glob(os.path.join(self.audio_fixed_dir, "*.wav"))

        # 7. Camera OpenCV check (non-blocking check of /dev/video0 on Linux or cv2 availability)
        has_video_dev = os.path.exists("/dev/video0") or os.name == "nt"

        result = {
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "audio_owner": os.environ.get("LUMI_AUDIO_OWNER", "WEB_BROWSER"),
            "capabilities": {
                "microphone": {"ready": True, "detail": "Quản lý qua trình duyệt WebRTC / PortAudio (tự xác nhận phía client)"},
                "camera": {"ready": has_video_dev, "detail": "Sẵn sàng nguồn camera cục bộ/WebRTC" if has_video_dev else "Không phát hiện /dev/video0 — dùng Tải ảnh"},
                "cloud_llm": {"ready": cloud_ready, "detail": cloud_detail},
                "local_llm": {"ready": ollama_ok, "detail": f"Ollama sẵn sàng tại {ollama_url}" if ollama_ok else f"Chưa kết nối Ollama tại {ollama_url}"},
                "stt_server": {"ready": stt_ready, "detail": stt_detail},
                "ros2_bridge": {"ready": ros_ok, "detail": f"Đã kết nối {ros_host}:{ros_port}" if ros_ok else f"Chưa kết nối {ros_host}:{ros_port}"},
                "mqtt_broker": {"ready": mqtt_ok, "detail": f"Đã kết nối {mqtt_host}:{mqtt_port}" if mqtt_ok else f"Chưa kết nối {mqtt_host}:{mqtt_port}"},
                "offline_kb": {"ready": kb_rows > 0, "detail": f"{kb_rows} mục CSV + {learned_cnt} mục đã huấn luyện (FTS5)"},
                "offline_audio": {"ready": len(wav_files) >= 20, "detail": f"{len(wav_files)} tệp WAV dự phòng 5 ngôn ngữ & Earcons"},
            },
        }
        with self._lock:
            self._cap_cache["ts"] = time.monotonic()
            self._cap_cache["data"] = result
        return result

    # ----------------- 24/7 Resource Hygiene: Log Rotation, WAL, Hot-Backup -----------------

    @staticmethod
    def _sanitize_jsonl_val(val, _depth: int = 0):
        if _depth > 8:
            return None
        if isinstance(val, bool) or val is None:
            return val
        if isinstance(val, float):
            return val if math.isfinite(val) else None
        if isinstance(val, int):
            return val
        if isinstance(val, str):
            try:
                from lumi_os.runtime.security import scrub_secrets
                return scrub_secrets(val)
            except Exception:
                return val
        if isinstance(val, dict):
            return {str(k): RuntimeSupervisor._sanitize_jsonl_val(v, _depth + 1) for k, v in val.items()}
        if isinstance(val, (list, tuple)):
            return [RuntimeSupervisor._sanitize_jsonl_val(x, _depth + 1) for x in val]
        return str(val)

    def append_metric_jsonl(self, record: dict, max_bytes: int = 5 * 1024 * 1024, max_backups: int = 5):
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        safe_rec = self._sanitize_jsonl_val(record)
        with self._lock:
            if os.path.isfile(self.log_path) and os.path.getsize(self.log_path) >= max_bytes:
                self._rotate_log(max_backups=max_backups)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(safe_rec, ensure_ascii=False, allow_nan=False) + "\n")

    def _rotate_log(self, max_backups: int = 5):
        for idx in range(max_backups, 0, -1):
            src = f"{self.log_path}.{idx}"
            dst = f"{self.log_path}.{idx + 1}"
            if idx == max_backups and os.path.exists(src):
                os.unlink(src)
            elif os.path.exists(src):
                _atomic_replace_retry(src, dst)
        if os.path.exists(self.log_path):
            _atomic_replace_retry(self.log_path, f"{self.log_path}.1")
            self.log_rotations += 1

    def wal_checkpoint(self) -> bool:
        if not os.path.isfile(self.db_path):
            return False
        try:
            conn = sqlite3.connect(self.db_path, timeout=5.0)
            try:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                return True
            finally:
                conn.close()
        except Exception:
            return False

    def create_hot_backup(self, retention_days: int = 14) -> str:
        """Sao lưu nóng an toàn qua sqlite3.Connection.backup() + kb_seed.csv + runtime_tuning.json."""
        os.makedirs(self.backup_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_path = os.path.join(self.backup_dir, f"lumi_backup_{stamp}.tar.gz")

        with tempfile.TemporaryDirectory(prefix="lumi_bak_") as tmpdir:
            if os.path.isfile(self.db_path):
                dst_db = os.path.join(tmpdir, "robot_local_store.db")
                src_conn = sqlite3.connect(self.db_path, timeout=5.0)
                dst_conn = sqlite3.connect(dst_db)
                try:
                    src_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    src_conn.close()
            for extra in (self.kb_csv_path, self.tuning_path, self.audio_params_path):
                if os.path.isfile(extra):
                    shutil.copy2(extra, os.path.join(tmpdir, os.path.basename(extra)))
            with tarfile.open(archive_path, "w:gz") as tar:
                for fn in os.listdir(tmpdir):
                    tar.add(os.path.join(tmpdir, fn), arcname=fn)

        # Enforce retention cap (keep latest N backups)
        archives = sorted(glob.glob(os.path.join(self.backup_dir, "lumi_backup_*.tar.gz")))
        while len(archives) > retention_days:
            oldest = archives.pop(0)
            try:
                os.unlink(oldest)
            except OSError:
                pass
        return archive_path
