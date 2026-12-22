#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/server/app.py
Robot LUMI Autonomous OS v10.0 — Unified Modular HTTP & Real-Time SSE Server.
"""
# ruff: noqa: F401
import base64
import ctypes
import glob
import ipaddress
import json
import math
import os
import platform
import re
import secrets
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

_BOOT_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _BOOT_REPO_ROOT not in sys.path:
    sys.path.insert(0, _BOOT_REPO_ROOT)

from lumi_os import __version__ as LUMI_OS_VERSION
from lumi_os.paths import DB_PATH, REPO_ROOT as ROOT, ensure_repo_sys_path

ensure_repo_sys_path()

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

from lumi_os.ai import (
    AIAgentEngine,
    CAMPUS_LOCATIONS,
    CognitiveSkillsEngine,
    ConversationEngine,
    DailyBriefingBuilder,
    DevAndLifeSkillsEngine,
    EmbodiedReasoningAgent,
    LearnerProfileManager,
    LiveWeatherEngine,
    PersonalFlashcardStore,
    PhoneticAssessmentEngine,
    QuizFlashcardEngine,
    ReminderTimerManager,
    RobotChoreographyEngine,
    SmartConverterEngine,
    SmartTaskListManager,
    StandardErrorCodes,
    StudyStreakTracker,
    UserMemoryStore,
    detect_language,
    get_flashcard_store,
    get_reminder_manager,
    get_study_tracker,
    get_task_manager,
    get_user_memory_store,
    is_language_neutral_short,
    strip_accents,
)
from lumi_os.ai.signature_engines import (
    EmbodiedRoutineEngine,
    LiveInterpreterBridge,
    _is_unsafe_or_secret as _is_sig_unsafe_or_secret,
)
from lumi_os.ai.path_planner import AStarPathPlanner
from lumi_os.ai.kinematics_twin import KinematicsDigitalTwin
from lumi_os.ai.scientific_eval import (
    format_evaluation_csv,
    format_evaluation_markdown,
    run_scientific_evaluation,
)
from lumi_os.runtime import (
    OutboxSyncWorker,
    ProviderVault,
    RuntimeSupervisor,
    SecurityGuard,
    TrainingEngine,
    UNIVERSAL_AUDIO_RESOLVER,
    detect_prompt_injection,
    get_injection_block_reply,
    get_voice_style_preset,
    normalize_for_speech,
    run_auto_backend_qa,
    scrub_secrets,
    segment_multilingual_speech,
    split_sentences_for_streaming,
)
from lumi_os.runtime.kiosk_extensions import (
    HandoffTicketStore,
    SessionFeedbackStore,
    build_estop_escalation_notice,
    build_offline_status_snapshot,
)
from lumi_os.runtime.mcp_registry import MCPRegistry
from lumi_os.server.camera import HardwareCameraManager
from lumi_os.server.ros2_hw_client import get_ros2_hardware_client
from lumi_os.server.scene_worlds_3d import (
    get_world_meta,
    normalize_world_id,
    read_configured_scene_world,
)
from lumi_os.server.sim3d_bridge import (
    ACTIVE_NAV_TOUR,
    NAV_DESTINATIONS,
    SIM3D_CAM_FILE,
    SIM3D_STATE_FILE,
    STATE_LOCK,
    _build_enriched_nav_destinations,
    _norm_vn_ascii,
    _ws_pack_masked_text,
    build_sim3d_command,
    build_sim3d_motion_reply,
    build_vision_report_reply,
    dispatch_voice_to_sim3d,
    execute_robot_capability,
    get_world_stations,
    is_rosbridge_online,
    is_tcp_port_open,
    launch_sim3d_window,
    parse_sim3d_voice_motion,
    publish_rosbridge,
    publish_rosbridge_async,
    read_sim3d_telemetry,
    start_guided_tour,
    switch_sim3d_world,
    sync_sim3d_with_scene,
)
from lumi_os.server.speech import (
    AUDIO_CACHE,
    AUDIO_CACHE_LOCK,
    HAS_EDGE_TTS,
    IN_FLIGHT_LOCK,
    IN_FLIGHT_TTS,
    MAX_AUDIO_CACHE,
    VOICE_PROFILES,
    AsyncTTSWorker,
    _cache_audio,
    _clean_stt_music_hallucinations,
    _enhance_tts_clarity_mp3,
    _find_tts_ffmpeg,
    _get_tts_worker,
    _is_probable_music_wav,
    _isolate_voice_wav_for_stt,
    _normalize_tts_pitch_key,
    _normalize_tts_rate_key,
    _post_whisper_multipart,
    _synthesize_audio_internal,
    analyze_phonetics,
    convert_to_natural_ssml,
    detect_audio_mime,
    fetch_fpt_tts,
    fetch_google_tts,
    fetch_tiktok_tts,
    fetch_vbee_tts,
    generate_edge_tts,
    get_audio_bytes,
    list_voice_profiles_by_lang,
    prewarm_stt_model,
    prewarm_tts_cache,
    prewarm_tts_connections,
    recognize_speech_audio,
    resolve_voice_profile,
)
from lumi_os.server.telemetry_sse import TELEMETRY_HUB

try:
    from tb3_avoid.robot_control_dashboard import GLOBAL_ROBOT_ARBITER
    from tb3_avoid.robot_expression_ui import EXPRESSION_PROFILES
except ImportError:
    from robot_control_dashboard import GLOBAL_ROBOT_ARBITER
    from robot_expression_ui import EXPRESSION_PROFILES

from robot.lumi_core.capability_registry import (
    CAPABILITY_BY_ID,
    EXPRESSION_BY_ID,
    EXPRESSION_CATALOG,
    SMART_MODE_BY_ID,
    SMART_MODE_CATALOG,
    get_capability_summary,
    parse_advanced_motion_command,
    parse_capability_inquiry,
    parse_expression_voice_command,
    parse_smart_mode_voice_command,
    parse_vision_voice_command,
    search_capabilities,
)

METRICS_LOCK = threading.Lock()
WEATHER_CACHE = {"ts": 0.0, "data": None, "by_city": {}}
SESSION_REQUEST_IDS = {}
_LAST_BROWSER_CLIENT_SEEN_TS = 0.0

FACE_TRACKER_STATE = {
    "enabled": False,
    "face_detected": False,
    "measured": False,
    "pan": 90.0,
    "tilt": 85.0,
    "x": None,
    "y": None,
    "faces": [],
    "status": "STANDBY",
}

SECURITY_GUARD = SecurityGuard(db_path=DB_PATH)
PROVIDER_VAULT = ProviderVault(root_dir=ROOT)
MCP_REGISTRY = MCPRegistry(root_dir=ROOT, provider_vault=PROVIDER_VAULT)
TRAINING_ENGINE = TrainingEngine(root_dir=ROOT, db_path=DB_PATH)
OUTBOX_SYNC = OutboxSyncWorker(db_path=DB_PATH)
RUNTIME_SUPERVISOR = RuntimeSupervisor(
    root_dir=ROOT,
    db_path=DB_PATH,
    security_guard=SECURITY_GUARD,
    training_engine=TRAINING_ENGINE,
    provider_vault=PROVIDER_VAULT,
)

_BG_SQLITE_LOCK = threading.Lock()
CONVERSATION_ENGINE = ConversationEngine()
CONVERSATION_ENGINE.training_engine = TRAINING_ENGINE
CONVERSATION_ENGINE.security_guard = SECURITY_GUARD
_init_tuning = RUNTIME_SUPERVISOR.get_tuning()
CONVERSATION_ENGINE.kb_match_threshold = float(_init_tuning.get("kb_match_threshold", 0.85))
CONVERSATION_ENGINE.default_persona_style = str(_init_tuning.get("ai_persona_style", "adaptive"))
EmbodiedReasoningAgent.set_custom_persona(
    name=_init_tuning.get("ai_persona_name", "Lumi"),
    role=_init_tuning.get("ai_persona_role", ""),
    traits=_init_tuning.get("ai_persona_traits", ""),
    pronouns=_init_tuning.get("ai_persona_pronouns", ""),
)
REMINDER_MANAGER = get_reminder_manager(db_path=DB_PATH)
AIAgentEngine.reminder_manager = REMINDER_MANAGER
USER_MEMORY = get_user_memory_store(db_path=DB_PATH)
AIAgentEngine.user_memory = USER_MEMORY
TASK_MANAGER = get_task_manager(db_path=DB_PATH)
AIAgentEngine.task_manager = TASK_MANAGER
STUDY_TRACKER = get_study_tracker(db_path=DB_PATH)
AIAgentEngine.study_tracker = STUDY_TRACKER
FLASHCARD_STORE = get_flashcard_store(db_path=DB_PATH)
AIAgentEngine.flashcard_store = FLASHCARD_STORE
SESSION_FEEDBACK_STORE = SessionFeedbackStore(db_path=DB_PATH)
HANDOFF_TICKET_STORE = HandoffTicketStore(db_path=DB_PATH)
ROS2_HW_CLIENT = get_ros2_hardware_client()
_SERVER_BOOT_TS = time.time()
_LAST_WAL_CHECKPOINT_TS = 0.0


def _on_reminder_due(item: dict):
    try:
        lbl = str(item.get("label") or "Hẹn giờ")
        lang = str(item.get("lang") or "vi").lower()[:2]
        spoken_alert = (
            f"Time is up! Reminder: {lbl}."
            if lang == "en" else
            f"Đến giờ rồi bạn ơi! Nhắc nhở: {lbl}."
        )
        payload = dict(item)
        payload["spoken_alert"] = spoken_alert
        TELEMETRY_HUB.publish("reminder_due", payload)
        TELEMETRY_HUB.record_activity(
            category="reminder",
            message=f"Đến giờ nhắc nhở: {lbl} ({item.get('trigger_time_str', '')})",
            status="warn",
            meta={"reminder_id": item.get("id"), "kind": item.get("kind"), "label": lbl},
        )
    except Exception:
        pass


REMINDER_MANAGER.register_due_callback(_on_reminder_due)
_WEAK_PLACEHOLDER_TOKENS = {"", "change_this_demo_admin_token", "lumi_demo_admin_token"}
_EPHEMERAL_ADMIN_TOKEN = secrets.token_urlsafe(24)


def _resolve_configured_admin_token() -> str:
    raw = (os.environ.get("ADMIN_TOKEN") or os.environ.get("ROBOT_ADMIN_TOKEN") or "").strip()
    return "" if raw in _WEAK_PLACEHOLDER_TOKENS else raw


ADMIN_TOKEN = _resolve_configured_admin_token() or _EPHEMERAL_ADMIN_TOKEN
ROBOT_ADMIN_TOKEN = ADMIN_TOKEN


def get_active_admin_token() -> str:
    cfg_tok = _resolve_configured_admin_token()
    return cfg_tok if cfg_tok else ADMIN_TOKEN


if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DEFAULT_CFG = os.path.join(ROOT, "config")
CFG = os.environ.get("ROBOT_CONFIG_DIR", DEFAULT_CFG if os.path.isdir(DEFAULT_CFG) else "/opt/robot-ai/config")
PORT = int(os.environ.get("UI_PORT", "8085"))

SCENE_CONFIG_PATH = os.path.join(DEFAULT_CFG, "lumi_scene.json")
VALID_LIGHT_SCENES = (
    "daylight-slate",
    "hanoi-sunrise",
    "spring-blossom",
    "bamboo-mist",
    "halong-breeze",
)
VALID_DARK_SCENES = (
    "obsidian-core",
    "mid-autumn-night",
    "hoian-lanterns",
    "aurora-borealis",
    "milky-galaxy",
)
VALID_SCENES = VALID_LIGHT_SCENES + VALID_DARK_SCENES
VALID_GALAXY_PALETTES = ("classic", "arctic", "violet", "gold")
DEFAULT_SCENE_CONFIG = {
    "scene_id": "obsidian-core",
    "intensity": "vivid",
    "surface_style": "glass",
    "motion": True,
    "auto_schedule": False,
    "day_scene_id": "hanoi-sunrise",
    "night_scene_id": "milky-galaxy",
    "day_start_hour": 6,
    "night_start_hour": 18,
    "contrast": "standard",
    "sync_kiosk": True,
    "galaxy_palette": "classic",
    "galaxy_speed": 1.0,
    "galaxy_brightness": 1.0,
}


def _safe_str(val, default: str = "") -> str:
    if val is None or isinstance(val, (dict, list, tuple, set)):
        return default
    return str(val).strip()


def _safe_float(val, default: float, lo: float = None, hi: float = None) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        if not math.isfinite(num):
            return default
    except (ValueError, TypeError):
        return default
    if lo is not None:
        num = max(lo, num)
    if hi is not None:
        num = min(hi, num)
    return num


def _safe_int(val, default: int, lo: int = None, hi: int = None) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        if isinstance(val, str) and "." in val:
            fnum = float(val)
            if not math.isfinite(fnum):
                return default
            num = int(round(fnum))
        elif isinstance(val, float):
            if not math.isfinite(val):
                return default
            num = int(round(val))
        else:
            num = int(val)
    except (ValueError, TypeError, OverflowError):
        return default
    if lo is not None:
        num = max(lo, num)
    if hi is not None:
        num = min(hi, num)
    return num


def _sanitize_json_value(obj):
    """Recursively replace non-finite floats (NaN/Inf) with None for strict RFC-8259 JSON (#62)."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json_value(v) for v in obj]
    if isinstance(obj, tuple):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _sanitize_scene_config(raw: dict) -> dict:
    cfg = dict(DEFAULT_SCENE_CONFIG)
    if not isinstance(raw, dict):
        return cfg
    scene_id = str(raw.get("scene_id") or cfg["scene_id"]).strip().lower()
    if scene_id in VALID_SCENES:
        cfg["scene_id"] = scene_id
    intensity = str(raw.get("intensity") or cfg["intensity"]).strip().lower()
    if intensity in ("off", "subtle", "vivid"):
        cfg["intensity"] = intensity
    surface_style = str(raw.get("surface_style") or cfg["surface_style"]).strip().lower()
    if surface_style in ("solid", "glass"):
        cfg["surface_style"] = surface_style
    if "motion" in raw:
        cfg["motion"] = bool(raw.get("motion"))
    if "auto_schedule" in raw:
        cfg["auto_schedule"] = bool(raw.get("auto_schedule"))
    day_sid = str(raw.get("day_scene_id") or cfg["day_scene_id"]).strip().lower()
    if day_sid in VALID_LIGHT_SCENES:
        cfg["day_scene_id"] = day_sid
    night_sid = str(raw.get("night_scene_id") or cfg["night_scene_id"]).strip().lower()
    if night_sid in VALID_DARK_SCENES:
        cfg["night_scene_id"] = night_sid
    for hk, lo, hi in (("day_start_hour", 4, 11), ("night_start_hour", 16, 22)):
        if hk in raw:
            try:
                cfg[hk] = max(lo, min(hi, int(raw.get(hk))))
            except (TypeError, ValueError):
                pass
    contrast = str(raw.get("contrast") or cfg["contrast"]).strip().lower()
    if contrast in ("standard", "sunlight"):
        cfg["contrast"] = contrast
    if "sync_kiosk" in raw:
        cfg["sync_kiosk"] = bool(raw.get("sync_kiosk"))
    g_pal = str(raw.get("galaxy_palette") or cfg["galaxy_palette"]).strip().lower()
    if g_pal in VALID_GALAXY_PALETTES:
        cfg["galaxy_palette"] = g_pal
    if "galaxy_speed" in raw:
        cfg["galaxy_speed"] = round(_safe_float(raw.get("galaxy_speed"), cfg["galaxy_speed"], 0.2, 2.5), 2)
    if "galaxy_brightness" in raw:
        cfg["galaxy_brightness"] = round(_safe_float(raw.get("galaxy_brightness"), cfg["galaxy_brightness"], 0.4, 1.6), 2)
    return cfg


def _load_scene_config_unlocked() -> dict:
    if os.path.isfile(SCENE_CONFIG_PATH):
        try:
            with open(SCENE_CONFIG_PATH, "r", encoding="utf-8") as f:
                return _sanitize_scene_config(json.load(f))
        except Exception:
            pass
    return dict(DEFAULT_SCENE_CONFIG)


def load_scene_config() -> dict:
    with STATE_LOCK:
        return _load_scene_config_unlocked()


def save_scene_config(updates: dict, reset_defaults: bool = False) -> dict:
    with STATE_LOCK:
        base = dict(DEFAULT_SCENE_CONFIG) if reset_defaults else _load_scene_config_unlocked()
        if isinstance(updates, dict) and not reset_defaults:
            base.update(updates)
        clean = _sanitize_scene_config(base)
        os.makedirs(os.path.dirname(SCENE_CONFIG_PATH), exist_ok=True)
        tmp_path = SCENE_CONFIG_PATH + f".tmp.{os.getpid()}"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, SCENE_CONFIG_PATH)
        return clean


ALLOWED_CONFIGS = {
    "dialogue_rules.yaml",
    "hardware_pins.yaml",
    "audio_params.json",
    "nav2_params.yaml",
    "diff_drive_controllers.yaml",
    "lumi.yaml",
    "runtime_tuning.json",
    "mcp_servers.json",
}
CONFIG_PATH_OVERRIDES = {
    "lumi.yaml": os.path.join(ROOT, "robot", "src", "lumi_core", "config", "lumi.yaml"),
}

METRICS_STORE = []
METRICS_LOG_PATH = os.path.join(ROOT, "logs", "session_metrics.jsonl")

def record_turn_metric(metric: dict):
    with METRICS_LOCK:
        METRICS_STORE.append(metric)
        if len(METRICS_STORE) > 1000:
            METRICS_STORE.pop(0)
    try:
        RUNTIME_SUPERVISOR.append_metric_jsonl(metric)
    except Exception:
        pass

def get_metrics_summary():
    with METRICS_LOCK:
        snapshot = list(METRICS_STORE)
    if not snapshot:
        return {
            "success": True,
            "total_turns": 0,
            "latency_p50_ms": 0,
            "latency_p95_ms": 0,
            "latency_avg_ms": 0,
            "pass_rate_under_1500ms": "100%",
            "recent_turns": []
        }
    latencies = sorted([m.get("latency_ms", 0) for m in snapshot])
    n = len(latencies)
    p50 = latencies[int(n * 0.50)]
    p95 = latencies[min(n - 1, int(n * 0.95))]
    avg = sum(latencies) / n
    passed = sum(1 for l in latencies if l <= 1500)
    return {
        "success": True,
        "total_turns": n,
        "latency_p50_ms": round(p50, 2),
        "latency_p95_ms": round(p95, 2),
        "latency_avg_ms": round(avg, 2),
        "pass_rate_under_1500ms": f"{round(passed / n * 100, 1)}%",
        "recent_turns": snapshot[-20:]
    }


def get_nav_tour_snapshot():
    """Trả về trạng thái dẫn đường trung thực 100% (chỉ cập nhật progress từ khoảng cách đo thật của 3D ROS 2)."""
    with STATE_LOCK:
        if GLOBAL_ROBOT_ARBITER.estop_triggered:
            if ACTIVE_NAV_TOUR["status"] in ("NAVIGATING", "DISPATCHED_ROS2", "QUEUED_NO_ROS2_BRIDGE"):
                ACTIVE_NAV_TOUR["status"] = "E_STOPPED"
                ACTIVE_NAV_TOUR["message"] = "Hành trình đã dừng khẩn cấp do kích hoạt E-Stop an toàn"
        snap = dict(ACTIVE_NAV_TOUR)
    if snap.get("ros2_connected") and snap.get("status") == "DISPATCHED_ROS2":
        sim = read_sim3d_telemetry()
        tel = sim.get("telemetry")
        if sim["running"] and tel and tel.get("active_goal"):
            snap["progress"] = int(tel.get("progress_pct", 0))
    return snap


_WEATHER_REFRESHING = set()
_CACHED_DB_JOURNAL_MODE = None


def get_cached_weather(city: str = "hà nội", non_blocking: bool = False):
    now = time.time()
    clean_city = _safe_str(city, "hà nội") or "hà nội"
    city_key = clean_city.lower()
    with STATE_LOCK:
        by_city = WEATHER_CACHE.setdefault("by_city", {})
        cached = by_city.get(city_key)
        if isinstance(cached, dict) and cached.get("data"):
            ttl = 600.0 if cached["data"].get("success") else 60.0
            if (now - cached.get("ts", 0.0)) < ttl:
                return cached["data"]
        if non_blocking:
            should_fetch = city_key not in _WEATHER_REFRESHING
            if should_fetch:
                _WEATHER_REFRESHING.add(city_key)
            if should_fetch:
                def _bg_weather():
                    try:
                        get_cached_weather(clean_city, non_blocking=False)
                    finally:
                        with STATE_LOCK:
                            _WEATHER_REFRESHING.discard(city_key)
                threading.Thread(target=_bg_weather, daemon=True, name="lumi-weather-bg").start()
            return {
                "success": False,
                "pending": True,
                "location": clean_city.title() if clean_city.isascii() else clean_city,
                "temp_c": None,
                "condition": "Đang cập nhật",
                "measured": False,
            }
    try:
        res = LiveWeatherEngine.fetch_weather(clean_city)
        if isinstance(res, dict) and (res.get("success") or res.get("status") == "SUCCESS"):
            data_block = res.get("data") if isinstance(res.get("data"), dict) else {}
            temp_val = res.get("temp_c")
            if temp_val is None:
                temp_val = data_block.get("temperature_current")
            if temp_val is None:
                temp_val = data_block.get("temperature_max")
            cond_val = res.get("condition") or data_block.get("condition") or "Ổn định"
            normalized = {
                **res,
                "success": True,
                "location": res.get("location") or res.get("city") or data_block.get("city") or clean_city,
                "temp_c": temp_val,
                "condition": cond_val,
                "humidity": data_block.get("humidity"),
                "wind_kph": data_block.get("wind_speed"),
                "measured": True,
            }
            with STATE_LOCK:
                by_city = WEATHER_CACHE.setdefault("by_city", {})
                if len(by_city) >= 32:
                    oldest_key = min(by_city.keys(), key=lambda k: by_city[k].get("ts", 0.0))
                    by_city.pop(oldest_key, None)
                by_city[city_key] = {"ts": now, "data": normalized}
                WEATHER_CACHE["ts"] = now
                WEATHER_CACHE["data"] = normalized
            return normalized
    except Exception:
        pass
    offline_res = {
        "success": False,
        "location": clean_city.title() if clean_city.isascii() else clean_city,
        "temp_c": None,
        "condition": "Ngoại tuyến",
        "measured": False,
    }
    with STATE_LOCK:
        by_city = WEATHER_CACHE.setdefault("by_city", {})
        by_city[city_key] = {"ts": now, "data": offline_res}
    return offline_res


_SSE_SAMPLER_LOCK = threading.Lock()
_SSE_SAMPLER_RUNNING = False
_NATIVE_CPU_LOCK = threading.Lock()
_NATIVE_CPU_PREV = None
_NATIVE_CPU_LAST_PCT = None


def _read_win_cpu_times():
    class _FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

    idle, kernel, user = _FILETIME(), _FILETIME(), _FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    to_i = lambda ft: (ft.dwHighDateTime << 32) | ft.dwLowDateTime
    return (to_i(idle), to_i(kernel), to_i(user))


def _read_native_host_metrics() -> dict:
    """Thu thập CPU%, RAM GB/%, Disk GB/%, Uptime thật qua Win32/POSIX API không cần psutil."""
    global _NATIVE_CPU_PREV, _NATIVE_CPU_LAST_PCT
    out = {}
    try:
        du = shutil.disk_usage(ROOT)
        if du.total > 0:
            out["disk_used_gb"] = round(du.used / (1024 ** 3), 1)
            out["disk_total_gb"] = round(du.total / (1024 ** 3), 1)
            out["disk_pct"] = round((du.used / du.total) * 100.0, 1)
    except Exception:
        pass

    if os.name == "nt":
        try:
            class _MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_uint32),
                    ("dwMemoryLoad", ctypes.c_uint32),
                    ("ullTotalPhys", ctypes.c_uint64),
                    ("ullAvailPhys", ctypes.c_uint64),
                    ("ullTotalPageFile", ctypes.c_uint64),
                    ("ullAvailPageFile", ctypes.c_uint64),
                    ("ullTotalVirtual", ctypes.c_uint64),
                    ("ullAvailVirtual", ctypes.c_uint64),
                    ("ullAvailExtendedVirtual", ctypes.c_uint64),
                ]
            ms = _MEMORYSTATUSEX()
            ms.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)) and ms.ullTotalPhys > 0:
                used_b = max(0, ms.ullTotalPhys - ms.ullAvailPhys)
                pct = round((used_b / ms.ullTotalPhys) * 100.0, 1)
                out["ram_gb"] = round(used_b / (1024 ** 3), 2)
                out["ram_total_gb"] = round(ms.ullTotalPhys / (1024 ** 3), 2)
                out["ram_percent"] = pct
                out["ram_pct"] = pct
        except Exception:
            pass
        try:
            with _NATIVE_CPU_LOCK:
                t1 = _read_win_cpu_times()
                prev = _NATIVE_CPU_PREV
                if prev is None and t1 is not None:
                    time.sleep(0.04)
                    t2 = _read_win_cpu_times()
                    prev, t1 = t1, t2
                if prev is not None and t1 is not None:
                    d_idle = t1[0] - prev[0]
                    d_total = (t1[1] - prev[1]) + (t1[2] - prev[2])
                    if d_total > 0:
                        cpu_v = round(max(0.0, min(100.0, (1.0 - (d_idle / d_total)) * 100.0)), 1)
                        _NATIVE_CPU_LAST_PCT = cpu_v
                        _NATIVE_CPU_PREV = t1
                    if _NATIVE_CPU_LAST_PCT is not None:
                        out["cpu"] = _NATIVE_CPU_LAST_PCT
                        out["cpu_pct"] = _NATIVE_CPU_LAST_PCT
        except Exception:
            pass
        try:
            up_s = int(ctypes.windll.kernel32.GetTickCount64() // 1000)
            out["uptime"] = "%d ngày %02d:%02d:%02d" % (
                up_s // 86400, (up_s % 86400) // 3600, (up_s % 3600) // 60, up_s % 60
            )
        except Exception:
            pass
    else:
        try:
            mem = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as mf:
                for ln in mf:
                    parts = ln.split(":")
                    if len(parts) == 2:
                        tok = parts[1].strip().split()
                        if tok and tok[0].isdigit():
                            mem[parts[0].strip()] = int(tok[0]) * 1024
            tot = mem.get("MemTotal", 0)
            avail = mem.get("MemAvailable", mem.get("MemFree", 0))
            if tot > 0:
                used_b = max(0, tot - avail)
                pct = round((used_b / tot) * 100.0, 1)
                out["ram_gb"] = round(used_b / (1024 ** 3), 2)
                out["ram_total_gb"] = round(tot / (1024 ** 3), 2)
                out["ram_percent"] = pct
                out["ram_pct"] = pct
        except Exception:
            pass
        try:
            def _read_proc_stat():
                with open("/proc/stat", "r", encoding="utf-8") as sf:
                    nums = [int(x) for x in sf.readline().split()[1:8]]
                return nums[3], sum(nums)

            with _NATIVE_CPU_LOCK:
                c1 = _read_proc_stat()
                prev = _NATIVE_CPU_PREV
                if prev is None:
                    time.sleep(0.04)
                    c2 = _read_proc_stat()
                    prev, c1 = c1, c2
                d_idle = c1[0] - prev[0]
                d_tot = c1[1] - prev[1]
                if d_tot > 0:
                    cpu_v = round(max(0.0, min(100.0, (1.0 - (d_idle / d_tot)) * 100.0)), 1)
                    out["cpu"] = cpu_v
                    out["cpu_pct"] = cpu_v
                _NATIVE_CPU_PREV = c1
        except Exception:
            pass
        try:
            with open("/proc/uptime", "r", encoding="utf-8") as uf:
                up_s = int(float(uf.read().split()[0]))
            out["uptime"] = "%d ngày %02d:%02d:%02d" % (
                up_s // 86400, (up_s % 86400) // 3600, (up_s % 3600) // 60, up_s % 60
            )
        except Exception:
            pass
    return out


def collect_system_stats(record_sample: bool = False) -> dict:
    """Thu thập chỉ số phần cứng thực (psutil hoặc Win32/POSIX API gốc) + trạng thái Arbiter/Nav/Budget/SSE."""
    arbiter_status = GLOBAL_ROBOT_ARBITER.get_status()
    nav_tour = get_nav_tour_snapshot()
    budget = SECURITY_GUARD.get_daily_usage()
    metrics = get_metrics_summary()
    stats = {
        "success": True,
        "os_version": LUMI_OS_VERSION,
        "platform": f"{platform.system()} {platform.release()}",
        "python_version": platform.python_version(),
        "cpu": None,
        "cpu_pct": None,
        "ram_gb": None,
        "ram_total_gb": None,
        "ram_pct": None,
        "disk_used_gb": None,
        "disk_total_gb": None,
        "disk_pct": None,
        "temp_c": None,
        "uptime": None,
        "uptime_s": RUNTIME_SUPERVISOR.get_uptime_seconds(),
        "recovery_count": RUNTIME_SUPERVISOR.client_recovery_count,
        "operating_profile": RUNTIME_SUPERVISOR.get_tuning().get("startup_listen_mode", "AUTO_FREE"),
        "audio_owner": os.environ.get("LUMI_AUDIO_OWNER", "WEB_BROWSER"),
        "cloud_budget_used": budget["cloud_llm_calls"],
        "cloud_budget_limit": budget["daily_limit"],
        "battery": RUNTIME_SUPERVISOR.get_battery_policy(),
        "status": "UNKNOWN",
        "measured": False,
        "estop_triggered": arbiter_status["estop_triggered"],
        "estop_locked": arbiter_status["estop_triggered"],
        "arbiter_mode": arbiter_status["mode"],
        "nav_status": nav_tour["status"],
        "nav_progress": nav_tour["progress"],
        "sse_clients": TELEMETRY_HUB.active_client_count(),
        "latency_p50_ms": metrics.get("latency_p50_ms", 0),
        "latency_p95_ms": metrics.get("latency_p95_ms", 0),
        "total_turns": metrics.get("total_turns", 0),
        "detail": "Đang khởi tạo bộ đo phần cứng hệ điều hành.",
    }
    used_psutil = False
    try:
        import psutil
        vm = psutil.virtual_memory()
        cpu_v = psutil.cpu_percent(interval=0.05)
        du = psutil.disk_usage(ROOT)
        stats.update({
            "cpu": cpu_v,
            "cpu_pct": cpu_v,
            "ram_gb": round(vm.used / (1024 ** 3), 2),
            "ram_total_gb": round(vm.total / (1024 ** 3), 2),
            "ram_percent": vm.percent,
            "ram_pct": vm.percent,
            "disk_used_gb": round(du.used / (1024 ** 3), 1),
            "disk_total_gb": round(du.total / (1024 ** 3), 1),
            "disk_pct": round(float(du.percent), 1),
            "uptime": "%d ngày %02d:%02d:%02d" % (
                int((time.time() - psutil.boot_time()) // 86400),
                int((time.time() - psutil.boot_time()) % 86400 // 3600),
                int((time.time() - psutil.boot_time()) % 3600 // 60),
                int((time.time() - psutil.boot_time()) % 60)),
            "status": "HEALTHY",
            "measured": True,
            "detail": "Số liệu đo trực tiếp từ máy chủ bằng psutil.",
        })
        used_psutil = True
        try:
            groups = getattr(psutil, "sensors_temperatures", lambda: {})() or {}
            for entries in groups.values():
                if entries:
                    stats["temp_c"] = round(float(entries[0].current), 1)
                    break
        except Exception:
            pass
    except Exception:
        pass

    if not used_psutil:
        native = _read_native_host_metrics()
        if native:
            stats.update(native)
            stats["status"] = "HEALTHY"
            stats["measured"] = True
            stats["detail"] = "Số liệu đo trực tiếp từ phần cứng hệ điều hành (Win32/POSIX API)."

    if record_sample:
        TELEMETRY_HUB.record_telemetry_sample(
            cpu_pct=stats.get("cpu_pct"),
            ram_pct=stats.get("ram_pct"),
            latency_ms=metrics.get("latency_p50_ms"),
        )
    stats["telemetry_history"] = TELEMETRY_HUB.get_telemetry_history(40)
    return stats


def collect_sensors_snapshot() -> dict:
    """Tổng hợp toàn diện dữ liệu cảm biến & kho dữ liệu thực tế cho Trung tâm Cảm biến và Dữ liệu."""
    host = collect_system_stats(record_sample=False)
    sim = read_sim3d_telemetry()
    tel = sim.get("telemetry") or {}
    caps_raw = RUNTIME_SUPERVISOR.discover_capabilities()
    caps = caps_raw.get("capabilities", caps_raw) if isinstance(caps_raw, dict) else {}
    arbiter = GLOBAL_ROBOT_ARBITER.get_status()
    metrics = get_metrics_summary()
    counts = TRAINING_ENGINE.get_counts()

    kb_csv_path = os.path.join(ROOT, "data", "kb_seed.csv")
    kb_csv_count = 0
    if os.path.isfile(kb_csv_path):
        try:
            with open(kb_csv_path, "r", encoding="utf-8-sig") as f:
                kb_csv_count = max(0, sum(1 for _ in f) - 1)
        except Exception:
            pass

    db_size_kb = round(os.path.getsize(DB_PATH) / 1024.0, 1) if os.path.isfile(DB_PATH) else 0.0
    journal_mode = "unknown"
    outbox_pending = 0
    if os.path.isfile(DB_PATH):
        conn = None
        try:
            conn = sqlite3.connect(DB_PATH, timeout=2.0)
            row = conn.execute("PRAGMA journal_mode").fetchone()
            if row:
                journal_mode = str(row[0]).upper()
            tbls = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "OutboxSyncQueue" in tbls:
                r_ob = conn.execute(
                    "SELECT COUNT(*) FROM OutboxSyncQueue WHERE sync_status IN ('PENDING', 'FAILED_RETRY')"
                ).fetchone()
                outbox_pending = int(r_ob[0]) if r_ob else 0
            elif "outbox_events" in tbls:
                r_ob = conn.execute("SELECT COUNT(*) FROM outbox_events WHERE synced = 0").fetchone()
                outbox_pending = int(r_ob[0]) if r_ob else 0
        except Exception:
            pass
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    audio_wav_count = len(glob.glob(os.path.join(ROOT, "robot", "audio_fixed", "*.wav")))
    cam_ready = os.path.isfile(SIM3D_CAM_FILE) and (time.time() - os.path.getmtime(SIM3D_CAM_FILE)) < 5.0
    with STATE_LOCK:
        vision_snap = dict(FACE_TRACKER_STATE)
    vision_snap["sim3d_cam_ready"] = bool(cam_ready)

    lidar_sectors = {
        "front_m": tel.get("front_dist"),
        "front_left_m": tel.get("front_left_dist"),
        "left_m": tel.get("left_dist"),
        "front_right_m": tel.get("front_right_dist"),
        "right_m": tel.get("right_dist"),
        "min_m": tel.get("min_dist"),
        "alert": tel.get("alert_level") or ("SAFE" if sim["running"] else "STANDBY"),
        "running": bool(sim["running"]),
        "world": tel.get("world") or os.environ.get("LUMI_GAZEBO_WORLD", "vietnam"),
        "pose": {
            "x": tel.get("x", 0.0),
            "y": tel.get("y", 0.0),
            "yaw_deg": tel.get("yaw_deg", 0.0),
            "vx": tel.get("vx", 0.0),
            "wz": tel.get("wz", 0.0),
        },
        "objects": tel.get("objects") or [],
    }

    return {
        "success": True,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "host": host,
        "lidar": lidar_sectors,
        "arbiter": arbiter,
        "bridge": {
            "host": sim.get("bridge_host"),
            "ros2_bridge_active": bool(sim.get("ros2_bridge_active")),
            "foxglove_bridge_active": bool(sim.get("foxglove_bridge_active")),
            "bridge_endpoint": sim.get("bridge_endpoint"),
            "foxglove_endpoint": sim.get("foxglove_endpoint"),
        },
        "vision": vision_snap,
        "capabilities": caps,
        "data_store": {
            "db_file": "data/robot_local_store.db",
            "db_size_kb": db_size_kb,
            "sqlite_journal_mode": journal_mode,
            "kb_csv_count": kb_csv_count,
            "learned_count": counts.get("learned_count", 0),
            "pending_review_count": counts.get("pending_review_count", 0),
            "audio_wav_count": audio_wav_count,
            "outbox_pending": outbox_pending,
            "total_turns": metrics.get("total_turns", 0),
            "latency_p50_ms": metrics.get("latency_p50_ms", 0),
            "latency_p95_ms": metrics.get("latency_p95_ms", 0),
            "latency_avg_ms": metrics.get("latency_avg_ms", 0),
            "pass_rate_under_1500ms": metrics.get("pass_rate_under_1500ms", "100.0%"),
            "recent_turns": metrics.get("recent_turns", [])[-10:],
        },
    }


def _resolve_effective_scene_id(scene_cfg: dict) -> str:
    cfg = scene_cfg if isinstance(scene_cfg, dict) else load_scene_config()
    if cfg.get("auto_schedule"):
        hr = time.localtime().tm_hour
        day_h = int(cfg.get("day_start_hour", 6))
        night_h = int(cfg.get("night_start_hour", 18))
        is_day = (day_h <= hr < night_h)
        sid = cfg.get("day_scene_id") if is_day else cfg.get("night_scene_id")
        if sid in VALID_SCENES:
            return sid
    sid = str(cfg.get("scene_id") or DEFAULT_SCENE_CONFIG["scene_id"]).strip().lower()
    return sid if sid in VALID_SCENES else DEFAULT_SCENE_CONFIG["scene_id"]


def _build_sim3d_payload(sim_snap: dict = None, override_world: str = None) -> dict:
    snap = dict(sim_snap) if isinstance(sim_snap, dict) else read_sim3d_telemetry()
    tel_world = ((snap.get("telemetry") or {}).get("world") or "").strip().lower()
    cur_world = normalize_world_id(override_world or tel_world or os.environ.get("LUMI_GAZEBO_WORLD") or read_configured_scene_world())
    meta = get_world_meta(cur_world)
    snap["world"] = cur_world
    snap["world_name"] = meta["name_vi"]
    snap["world_mode"] = meta["mode"]
    snap["sdf_file"] = meta["sdf_file"]
    snap["stations"] = get_world_stations(cur_world)
    snap["camera_available"] = os.path.isfile(SIM3D_CAM_FILE)
    snap["estop_locked"] = GLOBAL_ROBOT_ARBITER.estop_triggered
    snap["active_tour"] = get_nav_tour_snapshot()
    return snap


def _perform_wal_checkpoint(db_path: str = None) -> dict:
    """Safely run SQLite PRAGMA wal_checkpoint(PASSIVE) so WAL stays compact during 24/7 operation."""
    target = db_path or DB_PATH
    if not target or not os.path.isfile(target):
        return {"ok": False, "reason": "no_db"}
    conn = None
    try:
        conn = sqlite3.connect(target, timeout=2.0)
        row = conn.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
        return {
            "ok": True,
            "busy": int(row[0]) if row and len(row) > 0 else 0,
            "log_frames": int(row[1]) if row and len(row) > 1 else 0,
            "checkpointed_frames": int(row[2]) if row and len(row) > 2 else 0,
        }
    except Exception as exc:
        return {"ok": False, "error": scrub_secrets(str(exc))[:160]}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _build_diagnostics_bundle() -> dict:
    """Build a strictly redacted 24/7 health & capacity diagnostics snapshot (zero secrets)."""
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    global _CACHED_DB_JOURNAL_MODE
    now = time.time()
    db_info = {"exists": bool(DB_PATH and os.path.isfile(DB_PATH)), "journal_mode": _CACHED_DB_JOURNAL_MODE or "unknown", "size_kb": 0.0}
    if db_info["exists"]:
        try:
            db_info["size_kb"] = round(os.path.getsize(DB_PATH) / 1024.0, 1)
            if not _CACHED_DB_JOURNAL_MODE:
                conn = sqlite3.connect(DB_PATH, timeout=2.0)
                try:
                    jm = conn.execute("PRAGMA journal_mode").fetchone()
                    if jm:
                        _CACHED_DB_JOURNAL_MODE = str(jm[0]).upper()
                        db_info["journal_mode"] = _CACHED_DB_JOURNAL_MODE
                finally:
                    conn.close()
        except Exception:
            pass

    with AUDIO_CACHE_LOCK:
        tts_cache_len = len(AUDIO_CACHE)
    media_stats = UNIVERSAL_AUDIO_RESOLVER.get_cache_stats() if hasattr(UNIVERSAL_AUDIO_RESOLVER, "get_cache_stats") else {}
    outbox_stats = OUTBOX_SYNC.get_queue_stats() if hasattr(OUTBOX_SYNC, "get_queue_stats") else {}
    task_counts = TASK_MANAGER.get_summary_counts() if hasattr(TASK_MANAGER, "get_summary_counts") else {}
    study_stats = STUDY_TRACKER.get_stats() if hasattr(STUDY_TRACKER, "get_stats") else {}
    cooldowns = {
        str(k): round(max(0.0, float(v) - now), 1)
        for k, v in getattr(EmbodiedReasoningAgent, "_PROVIDER_COOLDOWN_UNTIL", {}).items()
        if float(v) > now
    }
    return {
        "success": True,
        "version": LUMI_OS_VERSION,
        "generated_at": _dt.now(_tz(_td(hours=7))).isoformat(timespec="seconds"),
        "uptime_sec": round(max(0.0, now - _SERVER_BOOT_TS), 1),
        "sqlite": db_info,
        "caches": {
            "tts_audio_entries": tts_cache_len,
            "tts_audio_max": MAX_AUDIO_CACHE,
            "media": media_stats,
            "conversation_sessions": len(getattr(CONVERSATION_ENGINE, "sessions", {})),
            "quiz_sessions": QuizFlashcardEngine.get_active_session_count(),
            "sse_subscribers": TELEMETRY_HUB.active_client_count(),
            "endpoint_probe_entries": len(getattr(EmbodiedReasoningAgent, "_ENDPOINT_CACHE", {})),
        },
        "provider_cooldowns_sec": cooldowns,
        "outbox": outbox_stats,
        "camera": HardwareCameraManager.get_status() if hasattr(HardwareCameraManager, "get_status") else {},
        "productivity": {
            "tasks": task_counts,
            "study": study_stats,
            "flashcards": FLASHCARD_STORE.get_summary() if hasattr(FLASHCARD_STORE, "get_summary") else {},
            "active_reminders": len(REMINDER_MANAGER.list_reminders(status="ACTIVE", limit=100)),
        },
        "metrics": get_metrics_summary(),
    }


def _ensure_sse_sampler():
    global _SSE_SAMPLER_RUNNING
    with _SSE_SAMPLER_LOCK:
        if _SSE_SAMPLER_RUNNING:
            return
        _SSE_SAMPLER_RUNNING = True

    def _loop():
        global _SSE_SAMPLER_RUNNING, _LAST_WAL_CHECKPOINT_TS
        try:
            while TELEMETRY_HUB.active_client_count() > 0:
                try:
                    sys_snap = collect_system_stats(record_sample=True)
                    TELEMETRY_HUB.publish("system", sys_snap)
                    sim_snap = _build_sim3d_payload()
                    TELEMETRY_HUB.publish("sim3d", sim_snap)
                    now_ts = time.time()
                    if (now_ts - _LAST_WAL_CHECKPOINT_TS) >= 600.0:
                        _LAST_WAL_CHECKPOINT_TS = now_ts
                        _perform_wal_checkpoint()
                except Exception:
                    pass
                time.sleep(2.0)
        finally:
            with _SSE_SAMPLER_LOCK:
                _SSE_SAMPLER_RUNNING = False

    threading.Thread(target=_loop, daemon=True, name="lumi-sse-sampler").start()


_TRUSTED_LAN_NETWORKS = (
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.168.0.0/16'),
    ipaddress.ip_network('169.254.0.0/16'),
    ipaddress.ip_network('::1/128'),
    ipaddress.ip_network('fc00::/7'),
    ipaddress.ip_network('fe80::/10'),
)


def _enrich_agent_status_5phases(raw_status: dict) -> dict:
    """Ánh xạ trạng thái tool hiện tại sang tiến độ 5 pha (Phát hiện -> Cô lập -> Vá -> Kiểm thử -> Áp dụng)."""
    st = dict(raw_status or {})
    tool = str(st.get('tool') or '').strip().lower()
    active = bool(st.get('active'))
    finished = float(st.get('finished_at') or 0.0) > 0.0

    phase_defs = [
        (1, 'discover', 'Phát hiện'),
        (2, 'isolate', 'Cô lập'),
        (3, 'patch', 'Vá'),
        (4, 'verify', 'Kiểm thử'),
        (5, 'apply', 'Áp dụng'),
    ]
    phase_idx = 0
    if active:
        if tool in ('list_files', 'search_code', 'get_file_outline', 'read_file', ''):
            phase_idx = 1
        elif tool in ('edit_file', 'apply_patch_batch', 'write_file', 'delete_files'):
            phase_idx = 3
        elif tool in ('run_readonly_test', 'check_syntax', 'run_safe_command'):
            phase_idx = 4
        elif tool in ('rollback_last_change',):
            phase_idx = 5
        else:
            phase_idx = 1
    elif finished and int(st.get('step') or 0) > 0:
        phase_idx = 5

    phases = []
    for idx, key, label in phase_defs:
        if phase_idx == 0:
            p_state = 'pending'
        elif not active and finished and phase_idx == 5:
            p_state = 'done'
        elif idx < phase_idx:
            p_state = 'done'
        elif idx == phase_idx:
            p_state = 'active'
        else:
            p_state = 'pending'
        phases.append({'index': idx, 'key': key, 'label': label, 'status': p_state})

    cur_phase = next((p for p in phases if p['index'] == phase_idx), None)
    st['phase'] = cur_phase['key'] if cur_phase else ''
    st['phase_index'] = phase_idx
    st['phase_label'] = cur_phase['label'] if cur_phase else ''
    st['phases'] = phases
    return st


def _has_py_extension(files_list) -> bool:
    for item in (files_list or []):
        name = str(item.get('file') or '') if isinstance(item, dict) else str(item or '')
        low = name.strip().lower()
        if low.endswith('.py') or '.py (' in low:
            return True
    return False


def _snapshot_code_history_head():
    try:
        from lumi_os.ai.code_editor import _load_history
        hist = _load_history()
        return len(hist), (hist[-1] if hist else None)
    except Exception:
        return 0, None


def _attach_code_turn_metadata(res: dict, before_snap, session_id: str) -> None:
    """Bổ sung requires_restart, code_diff_summary, can_rollback và pending_confirmation vào payload chat."""
    if not isinstance(res, dict):
        return
    before_len, before_head = before_snap if isinstance(before_snap, tuple) else (0, None)
    after_len, after_head = _snapshot_code_history_head()

    before_tx = (before_head or {}).get('tx_id') or (before_head or {}).get('timestamp')
    after_tx = (after_head or {}).get('tx_id') or (after_head or {}).get('timestamp')

    changed_batch = None
    rolled_back_batch = None
    if after_len > before_len or (after_head and after_tx != before_tx):
        changed_batch = after_head
    elif after_len < before_len and before_head:
        rolled_back_batch = before_head

    if changed_batch:
        files_meta = list(changed_batch.get('files') or [])
        m_path = str(changed_batch.get('manifest_path') or '')
        if m_path and os.path.isfile(m_path):
            try:
                with open(m_path, 'r', encoding='utf-8') as mf:
                    m_obj = json.load(mf)
                if m_obj.get('status') == 'committed':
                    files_meta = list(m_obj.get('files') or files_meta)
            except Exception:
                pass
        res['edited_files'] = [f.get('file') for f in files_meta if f.get('file')]
        res['can_rollback'] = bool(files_meta)
        res['code_diff_summary'] = {
            'tx_id': changed_batch.get('tx_id', ''),
            'summary': changed_batch.get('summary', ''),
            'files': [
                {
                    'file': f.get('file', ''),
                    'action': f.get('action', 'edit'),
                    'added': int(f.get('added') or 0),
                    'removed': int(f.get('removed') or 0),
                }
                for f in files_meta
            ],
        }
        if _has_py_extension(files_meta):
            res['requires_restart'] = True

    if rolled_back_batch and _has_py_extension(rolled_back_batch.get('files') or []):
        res['requires_restart'] = True

    act = res.get('action')
    if isinstance(act, dict):
        act_res = act.get('result') if isinstance(act.get('result'), dict) else {}
        if _has_py_extension(act.get('files') or act_res.get('files')):
            res['requires_restart'] = True

    try:
        from lumi_os.ai.agent_tools import REGISTRY as _AGENT_REG
        pend = _AGENT_REG.get_pending(session_id or 'default')
        if pend:
            res['pending_confirmation'] = {
                'id': pend.get('id', ''),
                'tool': pend.get('tool', ''),
                'queue_size': _AGENT_REG.pending_count(session_id or 'default'),
                'args': pend.get('args', {}),
            }
    except Exception:
        pass


UI_BUILD_VERSION = "v32"
_MJPEG_SEMAPHORE = threading.BoundedSemaphore(4)
_TTS_BURST_LOCK = threading.Lock()
_TTS_BURST_HITS = {}


def _allow_tts_burst(client_ip: str, max_per_min: int = 160) -> bool:
    if os.environ.get("LUMI_DISABLE_RATE_LIMIT") == "1":
        return True
    now = time.monotonic()
    cutoff = now - 60.0
    ip_key = client_ip or "127.0.0.1"
    with _TTS_BURST_LOCK:
        hits = _TTS_BURST_HITS.get(ip_key)
        if hits is None:
            hits = []
            _TTS_BURST_HITS[ip_key] = hits
        else:
            hits[:] = [ts for ts in hits if ts >= cutoff]
        if len(hits) >= max_per_min:
            return False
        hits.append(now)
        if len(_TTS_BURST_HITS) > 512:
            for k in [k for k, v in _TTS_BURST_HITS.items() if not v or v[-1] < cutoff]:
                _TTS_BURST_HITS.pop(k, None)
        return True


class Handler(SimpleHTTPRequestHandler):
    timeout = 30

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.join(ROOT, 'web'), **kwargs)

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def finish(self):
        try:
            super().finish()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def address_string(self):
        # Tránh tra cứu ngược DNS (Reverse DNS Lookup) gây độ trễ 2 giây trên Windows
        return str(self.client_address[0])

    def log_message(self, format, *args):
        try:
            super().log_message(format, *args)
        except Exception:
            pass

    def end_headers(self):
        # Đảm bảo HTML/JS/CSS luôn tải bản mới nhất khi F5 & chèn HTTP Security Headers (#56 + v27 CSP)
        p = urlparse(getattr(self, 'path', '') or '').path.lower()
        if p in ('', '/', '/index.html') or p.endswith(('.html', '.js', '.css', '.webmanifest')):
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.send_header('Pragma', 'no-cache')
        if p in ('', '/', '/index.html') or p.endswith('.html'):
            self.send_header(
                'Content-Security-Policy',
                "default-src 'self'; img-src 'self' data: blob:; media-src 'self' data: blob: https:; "
                "connect-src 'self' ws: wss:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com data:; script-src 'self'; frame-src 'self'; "
                "object-src 'none'; base-uri 'self'",
            )
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
        super().end_headers()

    def _is_loopback_ip(self) -> bool:
        return self._client_ip() in ('127.0.0.1', '::1', 'localhost', '::ffff:127.0.0.1')

    def _is_cross_site_browser_request(self) -> bool:
        sec_site = (self.headers.get('Sec-Fetch-Site') or '').strip().lower()
        if sec_site == 'cross-site':
            return True
        raw_host = (self.headers.get('Host') or '').strip()
        h_host = ''
        h_port = PORT
        if raw_host:
            hp = urlparse('http://' + raw_host)
            h_host = (hp.hostname or '').strip().lower().rstrip('.')
            h_port = hp.port or PORT
            # Chống DNS Rebinding: nếu Host không phải localhost hay IP literal hợp lệ thì chặn request không kèm token
            if h_host and h_host not in ('127.0.0.1', 'localhost', '::1'):
                try:
                    ipaddress.ip_address(h_host)
                except ValueError:
                    return True
        origin = (self.headers.get('Origin') or '').strip()
        if origin:
            if origin.lower() == 'null':
                return True
            op = urlparse(origin)
            o_host = (op.hostname or '').strip().lower().rstrip('.')
            o_port = op.port or (443 if (op.scheme or '').lower() == 'https' else 80)
            if not o_host:
                return True
            loopbacks = {'127.0.0.1', 'localhost', '::1'}
            if h_host:
                same_host = (o_host == h_host) or (o_host in loopbacks and h_host in loopbacks)
                if not (same_host and o_port == h_port):
                    return True
            elif o_host not in loopbacks:
                return True
        return False

    def _apply_cors_headers(self):
        origin = (self.headers.get('Origin') or '').strip()
        if origin and not self._is_cross_site_browser_request():
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Vary', 'Origin')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Robot-Token, X-Admin-Key, X-Lumi-Local-UI, Authorization')

    def _reply(self, code, body, ctype='application/json', extra_headers=None):
        if not isinstance(body, bytes):
            if isinstance(body, dict):
                body.setdefault("trace_id", f"tr_{int(time.time()*1000)}")
            safe_body = _sanitize_json_value(body)
            body = json.dumps(safe_body, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(code)
        if ctype == 'application/json':
            ctype = 'application/json; charset=utf-8'
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        if ctype.startswith('audio/'):
            self.send_header('Cache-Control', 'private, max-age=300')
        self._apply_cors_headers()
        if extra_headers:
            for hk, hv in extra_headers.items():
                self.send_header(hk, str(hv))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def _stream_mjpeg_camera(self):
        if not _MJPEG_SEMAPHORE.acquire(blocking=False):
            return self._reply(503, {'success': False, 'error': 'Luồng camera MJPEG đã đạt giới hạn kết nối đồng thời'})
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.send_header('Pragma', 'no-cache')
            self._apply_cors_headers()
            self.end_headers()
            empty_since = time.monotonic()
            while True:
                frame = HardwareCameraManager.get_frame()
                if frame:
                    empty_since = time.monotonic()
                    self.wfile.write(b'--frame\r\n')
                    self.wfile.write(b'Content-Type: image/jpeg\r\n')
                    self.wfile.write(f'Content-Length: {len(frame)}\r\n\r\n'.encode('utf-8'))
                    self.wfile.write(frame)
                    self.wfile.write(b'\r\n')
                    self.wfile.flush()
                elif (time.monotonic() - empty_since) >= 5.0:
                    break
                time.sleep(0.06)
        except Exception:
            pass
        finally:
            _MJPEG_SEMAPHORE.release()

    def _stream_sse_events(self, once: bool = False):
        """Real-time Server-Sent Events (SSE) push stream for system/sim3d/activity telemetry."""
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Connection', 'close' if once else 'keep-alive')
        self.send_header('X-Accel-Buffering', 'no')
        self._apply_cors_headers()
        self.end_headers()

        cid, q = TELEMETRY_HUB.subscribe()
        try:
            sys_snap = collect_system_stats(record_sample=True)
            sim_snap = _build_sim3d_payload()
            init_frames = [
                ("system", sys_snap),
                ("sim3d", sim_snap),
                ("activity_init", {"items": TELEMETRY_HUB.get_recent_activity(40)}),
                ("sparkline", {"history": TELEMETRY_HUB.get_telemetry_history(40)}),
            ]
            for ev_type, payload in init_frames:
                self.wfile.write(TELEMETRY_HUB.format_sse(ev_type, payload))
            self.wfile.flush()
            if once:
                return
            _ensure_sse_sampler()
            while True:
                try:
                    frame = q.get(timeout=12.0)
                    self.wfile.write(TELEMETRY_HUB.format_sse(frame["event"], frame["data"], frame.get("id")))
                    self.wfile.flush()
                except Exception as exc:
                    if exc.__class__.__name__ == "Empty":
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
                    else:
                        break
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            TELEMETRY_HUB.unsubscribe(cid)

    def do_OPTIONS(self):
        if self._is_cross_site_browser_request():
            self.send_response(403)
            self.end_headers()
            return
        self.send_response(200)
        self._apply_cors_headers()
        self.end_headers()

    def _cfg_path(self):
        name = parse_qs(urlparse(self.path).query).get('file', [''])[0]
        if name not in ALLOWED_CONFIGS:
            return None
        if name in CONFIG_PATH_OVERRIDES:
            return CONFIG_PATH_OVERRIDES[name]
        return os.path.join(CFG, name)

    def _read_body_json(self, content_length):
        if not content_length or content_length <= 0:
            return {}
        try:
            raw = self.rfile.read(content_length)
            if not raw:
                return {}
            try:
                body = raw.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    body = raw.decode('utf-8-sig')
                except Exception:
                    try:
                        body = raw.decode('latin-1')
                    except Exception:
                        body = raw.decode('utf-8', errors='replace')
            parsed = json.loads(body)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    def _client_ip(self) -> str:
        return self.client_address[0] if self.client_address else '127.0.0.1'

    def _is_trusted_lan_ui_request(self) -> bool:
        """Chỉ cấp quyền quản trị ngầm cho UI cùng nguồn trên loopback (hoặc LAN khi bật rõ LUMI_ALLOW_UNAUTH_LAN_ADMIN=1), chặn tuyệt đối CSRF & IP lạ."""
        if (self.headers.get('X-Lumi-Local-UI') or '').strip() != '1':
            return False
        if self._is_cross_site_browser_request():
            return False
        allow_lan_admin = str(os.environ.get('LUMI_ALLOW_UNAUTH_LAN_ADMIN') or '').strip().lower() in ('1', 'true', 'yes')
        if not allow_lan_admin:
            xff = (self.headers.get('X-Forwarded-For') or '').strip()
            if xff:
                for raw_ip in (p.strip() for p in xff.split(',') if p.strip()):
                    if raw_ip not in ('127.0.0.1', '::1', 'localhost', '::ffff:127.0.0.1'):
                        return False
            return self._is_loopback_ip()
        xff = (self.headers.get('X-Forwarded-For') or '').strip()
        candidates = [p.strip() for p in xff.split(',') if p.strip()] if xff else []
        candidates.append(self._client_ip())
        for raw_ip in candidates:
            norm_ip = '127.0.0.1' if raw_ip == 'localhost' else raw_ip
            if '%' in norm_ip:
                norm_ip = norm_ip.split('%', 1)[0]
            try:
                addr = ipaddress.ip_address(norm_ip)
                if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
                    addr = addr.ipv4_mapped
                if not any(addr in net for net in _TRUSTED_LAN_NETWORKS):
                    return False
            except ValueError:
                return False
        return True

    def _extract_explicit_token(self) -> str:
        tok = self.headers.get('X-Robot-Token') or ''
        if not tok:
            auth = self.headers.get('Authorization') or ''
            if auth.lower().startswith('bearer '):
                tok = auth[7:].strip()
        if not tok:
            tok = parse_qs(urlparse(self.path).query).get('token', [''])[0]
        return tok.strip()

    def _extract_token(self) -> str:
        tok = self._extract_explicit_token()
        if not tok and self._is_trusted_lan_ui_request():
            return get_active_admin_token()
        return tok

    def _require_admin_token(self):
        """Xác thực chặt bằng X-Robot-Token (hmac.compare_digest + khóa 15 phút sau 5 lần sai)."""
        if self._is_cross_site_browser_request() and not self._extract_explicit_token():
            try:
                clen = int(self.headers.get('Content-Length') or 0)
                if 0 < clen <= 65536:
                    self.rfile.read(clen)
            except Exception:
                pass
            self._reply(403, {
                'success': False,
                'error': {'code': 'E_FORBIDDEN_CROSS_SITE', 'message': 'Từ chối yêu cầu quản trị khác nguồn (CSRF Blocked).'},
                'error_code': StandardErrorCodes.E_UNAUTHORIZED,
            }, extra_headers={'Connection': 'close'})
            self.close_connection = True
            return False
        ok, status_code, msg = SECURITY_GUARD.verify_admin_token(
            self._extract_token(), get_active_admin_token(), client_ip=self._client_ip()
        )
        if not ok:
            # Drain small unread POST/PUT body on Windows loopback so client receives 401/429 cleanly instead of TCP RST
            try:
                clen = int(self.headers.get('Content-Length') or 0)
                if 0 < clen <= 65536:
                    self.rfile.read(clen)
            except Exception:
                pass
            self._reply(status_code, {
                'success': False,
                'error': {'code': 'E_UNAUTHORIZED' if status_code == 401 else 'E_AUTH_LOCKED', 'message': msg},
                'error_code': StandardErrorCodes.E_UNAUTHORIZED,
            }, extra_headers={'Connection': 'close'})
            self.close_connection = True
            return False
        return True

    def _is_localhost_or_admin(self) -> bool:
        explicit_tok = self._extract_explicit_token()
        if explicit_tok:
            ok, _, _ = SECURITY_GUARD.verify_admin_token(
                explicit_tok, get_active_admin_token(), client_ip=self._client_ip()
            )
            return ok
        if self._is_cross_site_browser_request():
            return False
        cmd = getattr(self, 'command', 'GET')
        if cmd in ('POST', 'DELETE'):
            is_browser_ua = bool(
                self.headers.get('Origin')
                or self.headers.get('Sec-Fetch-Site')
                or ('Mozilla/' in (self.headers.get('User-Agent') or ''))
            )
            if is_browser_ua:
                has_local_hdr = (self.headers.get('X-Lumi-Local-UI') or '').strip() == '1'
                ctype_low = (self.headers.get('Content-Type') or '').strip().lower()
                if not (has_local_hdr or ctype_low.startswith('application/json')):
                    return False
        if self._is_loopback_ip():
            return True
        if self._is_trusted_lan_ui_request():
            return True
        return False

    def _is_authorized(self):
        ok, _, _ = SECURITY_GUARD.verify_admin_token(
            self._extract_token(), get_active_admin_token(), client_ip=self._client_ip()
        )
        return ok

    def _reply_internal_error(self, method: str, exc: Exception):
        """Global HTTP JSON 500 safety net without leaking stack traces (#60/#61)."""
        tid = f"err_{int(time.time()*1000)}"
        try:
            print(f"[HTTP 500 {method} {tid}] {type(exc).__name__}: {exc}", flush=True)
        except Exception:
            pass
        try:
            self._reply(500, {
                'success': False,
                'trace_id': tid,
                'error': {
                    'code': 'E_INTERNAL_SERVER_ERROR',
                    'message': 'Hệ thống gặp sự cố nội bộ tạm thời. Vui lòng thử lại sau.',
                },
            })
        except Exception:
            pass

    def do_DELETE(self):
        try:
            return self._handle_delete()
        except Exception as exc:
            return self._reply_internal_error('DELETE', exc)

    def _handle_delete(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        if path == '/api/training/knowledge':
            if not self._require_admin_token():
                return
            raw_id = qs.get('id', [''])[0].strip()
            if not raw_id.isdigit():
                return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_ID', 'message': 'Thiếu tham số id hợp lệ'}})
            deleted = TRAINING_ENGINE.delete_knowledge(int(raw_id))
            if not deleted:
                return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy bản ghi'}})
            return self._reply(200, {'success': True, 'deleted_id': int(raw_id)})
        if path == '/api/reminders':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            cancel_all = qs.get('all', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            kw = qs.get('keyword', [''])[0].strip() or None
            rid = int(raw_id) if raw_id.isdigit() else None
            res = REMINDER_MANAGER.cancel_reminder(reminder_id=rid, keyword=kw, cancel_all=cancel_all)
            return self._reply(200, {'success': True, **res})
        if path == '/api/memory':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            profile_id = qs.get('profile_id', ['default'])[0].strip() or 'default'
            raw_id = qs.get('id', [''])[0].strip()
            mem_key = qs.get('key', [''])[0].strip() or None
            clear_all = qs.get('all', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            deleted = USER_MEMORY.delete_memory(
                mem_key=mem_key,
                memory_id=int(raw_id) if raw_id.isdigit() else None,
                clear_all=clear_all,
                profile_id=profile_id,
            )
            return self._reply(200, {'success': True, 'deleted_count': deleted})
        if path == '/api/tasks':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            kw = qs.get('keyword', [''])[0].strip() or None
            clear_done = qs.get('clear_done', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            clear_all = qs.get('all', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            res = TASK_MANAGER.delete_task(
                task_id=int(raw_id) if raw_id.isdigit() else None,
                keyword=kw,
                clear_done=clear_done,
                clear_all=clear_all,
            )
            return self._reply(200, {'success': True, **res})
        if path == '/api/flashcards':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            clear_all = qs.get('all', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            cnt = FLASHCARD_STORE.delete_card(
                card_id=int(raw_id) if raw_id.isdigit() else None,
                clear_all=clear_all,
            )
            return self._reply(200, {'success': True, 'deleted_count': cnt})
        if path == '/api/routines':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            trig = qs.get('trigger', [''])[0].strip()
            target_key = int(raw_id) if raw_id.isdigit() else trig
            if not target_key:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu id hoặc trigger kịch bản cần xóa'}})
            removed = CONVERSATION_ENGINE.routine_engine.delete_routine(target_key)
            return self._reply(200 if removed else 404, {'success': removed, 'deleted': removed})
        if path == '/api/learned_facts':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            if not raw_id.isdigit():
                return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_ID', 'message': 'Thiếu id kiến thức hợp lệ'}})
            removed = CONVERSATION_ENGINE.voice_learner.delete_fact(int(raw_id))
            return self._reply(200 if removed else 404, {'success': removed, 'deleted_id': int(raw_id)})
        if path == '/api/rag/documents':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            raw_id = qs.get('id', [''])[0].strip()
            title = qs.get('title', [''])[0].strip() or None
            deleted = CONVERSATION_ENGINE.rag_engine.delete_custom_document(
                doc_id=int(raw_id) if raw_id.isdigit() else None,
                title=title,
            )
            return self._reply(200 if deleted > 0 else 404, {'success': deleted > 0, 'deleted_chunks': deleted})

        if path == '/api/mcp/servers':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            sid = qs.get('id', [''])[0].strip()
            purge_rag = qs.get('purge_rag', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            try:
                res = MCP_REGISTRY.delete_server(sid, rag_engine=CONVERSATION_ENGINE.rag_engine, purge_rag_docs=purge_rag)
                return self._reply(200 if res.get('deleted') else 404, {'success': bool(res.get('deleted')), **res})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_MCP_ID', 'message': str(exc)}})
        return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Endpoint DELETE không tồn tại'}})

    def do_GET(self):
        global _LAST_BROWSER_CLIENT_SEEN_TS
        if 'Mozilla/' in (self.headers.get('User-Agent') or ''):
            _LAST_BROWSER_CLIENT_SEEN_TS = time.monotonic()
        try:
            return self._handle_get()
        except Exception as exc:
            return self._reply_internal_error('GET', exc)

    def _handle_get(self):
        raw_path = str(self.path or '')
        unquoted_path = urllib.parse.unquote(raw_path)
        if '..' in unquoted_path or '\x00' in unquoted_path or '\\' in unquoted_path:
            return self._reply(403, {
                'success': False,
                'error': {'code': 'E_FORBIDDEN_PATH', 'message': 'Đường dẫn không hợp lệ (Path Traversal Blocked)'},
            })
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        # 0. Điều hướng trang chủ: mở thẳng Lumi Voice Orb Studio mới; các đường dẫn legacy chuyển sang Lumi Start -> MCP Hub
        if path in ('/', '/index.html', '/kiosk.html'):
            ui_param = qs.get('ui', [''])[0].strip().lower()
            env_ui = os.environ.get('LUMI_UI', 'new').strip().lower()
            target_ui = '/lumi_start.html' if (ui_param == 'legacy' or (env_ui == 'legacy' and ui_param != 'new')) else '/lumi_studio.html?autonomous=1'
            self.send_response(302)
            self.send_header('Location', target_ui)
            self.end_headers()
            return

        if path in ('/legacy', '/start', '/welcome', '/dialogue_1on1.html'):
            self.send_response(302)
            self.send_header('Location', '/lumi_start.html')
            self.end_headers()
            return

        if path == '/studio':
            self.send_response(302)
            self.send_header('Location', '/lumi_studio.html')
            self.end_headers()
            return

        if path in ('/mcp', '/config', '/hub'):
            self.send_response(302)
            self.send_header('Location', '/lumi_mcp_hub.html')
            self.end_headers()
            return

        if path == '/favicon.ico':
            fav_svg = os.path.join(ROOT, 'web', 'assets', 'img', 'favicon.svg')
            if os.path.isfile(fav_svg):
                with open(fav_svg, 'rb') as f:
                    return self._reply(200, f.read(), 'image/svg+xml')
            self.send_response(204)
            self.end_headers()
            return

        if path == '/api/live/ws':
            from lumi_os.server.live_stream import handle_live_websocket_upgrade
            handle_live_websocket_upgrade(self, qs)
            return

        # 1. API TTS TỔNG HỢP ÂM THANH: /api/tts?lang=vi&gender=nam&style=adam&engine=auto&text=...
        if path == '/api/tts':
            if not _allow_tts_burst(self._client_ip()):
                return self._reply(429, {'error': 'Quá nhiều yêu cầu tổng hợp âm thanh trong thời gian ngắn', 'error_code': 'E_RATE_LIMIT'}, extra_headers={'Retry-After': '5'})
            text = qs.get('text', [''])[0].strip()[:600]
            lang = qs.get('lang', ['vi'])[0].strip().lower()
            gender = qs.get('gender', [''])[0].strip().lower()
            style = qs.get('style', [''])[0].strip().lower()
            engine = qs.get('engine', ['auto'])[0].strip().lower()
            instructions = qs.get('instructions', [''])[0].strip()[:300]
            rate = qs.get('rate', [''])[0].strip()
            pitch = qs.get('pitch', [''])[0].strip()
            vbee_token = qs.get('vbee_token', [''])[0].strip() or None
            fpt_token = qs.get('fpt_token', [''])[0].strip() or None
            fast = qs.get('fast', ['0'])[0].strip().lower() in ['1', 'true', 'yes'] or engine in ['fast', 'turbo']

            if not text:
                return self._reply(400, {'error': 'Thiếu tham số text', 'error_code': StandardErrorCodes.E_INPUT_EMPTY})

            prefer_tiktok = (engine == 'tiktok' or 'tiktok' in style)
            audio_bytes = get_audio_bytes(
                text, lang, gender, style,
                prefer_tiktok=prefer_tiktok,
                custom_rate=rate if rate else None,
                custom_pitch=pitch if pitch else None,
                vbee_token=vbee_token,
                fpt_token=fpt_token,
                prefer_fast=fast,
                engine=engine,
                voice_instructions=instructions,
            )
            if audio_bytes and len(audio_bytes) > 0:
                return self._reply(200, audio_bytes, detect_audio_mime(audio_bytes))
            return self._reply(500, {'error': 'Lỗi sinh âm thanh TTS', 'error_code': StandardErrorCodes.E_TTS_UNAVAILABLE})

        # 1a. API Kiểm tra sống siêu nhẹ (< 5 ms): /api/healthz (#66)
        if path == '/api/agent/status':
            try:
                from lumi_os.ai.agent_tools import get_live_agent_status
                return self._reply(200, _enrich_agent_status_5phases(get_live_agent_status()))
            except Exception:
                return self._reply(200, _enrich_agent_status_5phases({'active': False, 'step': 0, 'tool': '', 'label': '', 'steps': []}))

        if path == '/api/healthz':
            try:
                _sess_cnt = len(getattr(CONVERSATION_ENGINE, 'sessions', {}) or {})
            except Exception:
                _sess_cnt = 0
            try:
                _rem_cnt = len(REMINDER_MANAGER.list_reminders(status='ACTIVE', limit=100))
            except Exception:
                _rem_cnt = 0
            try:
                _mem_cnt = len(USER_MEMORY.list_memories())
            except Exception:
                _mem_cnt = 0
            return self._reply(200, {
                'ok': True,
                'success': True,
                'version': LUMI_OS_VERSION,
                'ui_build': UI_BUILD_VERSION,
                'pid': os.getpid(),
                'uptime_s': RUNTIME_SUPERVISOR.get_uptime_seconds(),
                'sse_clients': TELEMETRY_HUB.active_client_count(),
                'active_sessions': _sess_cnt,
                'active_reminders': _rem_cnt,
                'memory_items': _mem_cnt,
            })

        # 1a1. API Real-Time Telemetry & Activity Push Stream (SSE): /api/events/stream
        if path == '/api/events/stream':
            once = qs.get('once', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            return self._stream_sse_events(once=once)

        # 1a1b. API Nhật ký hoạt động thời gian thực (Sanitized Ring Buffer): /api/activity
        if path == '/api/activity':
            try:
                lim = int(qs.get('limit', ['50'])[0])
            except ValueError:
                lim = 50
            cat = qs.get('category', [''])[0].strip() or None
            return self._reply(200, {
                'success': True,
                'items': TELEMETRY_HUB.get_recent_activity(limit=lim, category=cat),
                'telemetry_history': TELEMETRY_HUB.get_telemetry_history(40),
                'sse_clients': TELEMETRY_HUB.active_client_count(),
            })

        # 1a1b2. API Quản lý Hẹn giờ & Nhắc nhở Thông minh: GET /api/reminders
        if path == '/api/reminders':
            st = qs.get('status', ['ACTIVE'])[0].strip().upper()
            lim = _safe_int(qs.get('limit', ['50'])[0], 50, lo=1, hi=200)
            sid = qs.get('session_id', [''])[0].strip() or None
            due_now = REMINDER_MANAGER.check_due_now()
            items = REMINDER_MANAGER.list_reminders(status=st, session_id=sid, limit=lim)
            return self._reply(200, {
                'success': True,
                'status_filter': st,
                'items': items,
                'total': len(items),
                'newly_triggered': due_now,
            })

        # 1a1b3. API Bộ nhớ Cá nhân Bền vững & Dòng thời gian (Temporal Memory): GET /api/memory
        if path == '/api/memory':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            profile_id = qs.get('profile_id', ['default'])[0].strip() or 'default'
            mem_key = qs.get('key', [''])[0].strip() or None
            include_current = qs.get('include_current', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            items = USER_MEMORY.list_memories(profile_id=profile_id)
            history = USER_MEMORY.list_memory_history(
                mem_key=mem_key,
                include_current=include_current,
                profile_id=profile_id,
            )
            return self._reply(200, {
                'success': True,
                'profile_id': profile_id,
                'items': items,
                'total': len(items),
                'history': history,
                'history_total': len(history),
            })

        # 1a1b4. API Tự kiểm thử Backend Không cần Trình duyệt (Headless Auto-QA): GET /api/diagnostics/self_test
        if path == '/api/diagnostics/self_test':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            fast = qs.get('fast', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            report = run_auto_backend_qa(include_dataset_100=not fast)
            TELEMETRY_HUB.record_activity(
                category="diagnostics",
                message=f"Tự kiểm thử Auto-QA: {report['checks_passed']}/{report['checks_total']} tiêu chí ({report['duration_ms']:.0f} ms)",
                status="success" if report.get("all_ok") else "warn",
                meta={"suites_passed": report["suites_passed"], "suites_total": report["suites_total"]},
            )
            return self._reply(200, report)

        # 1a1b5. API Đố vui & Từ vựng 5 Ngôn ngữ + Bản tin Hôm nay: /api/quiz/* & /api/briefing
        if path == '/api/quiz/topics':
            return self._reply(200, {'success': True, 'topics': QuizFlashcardEngine.list_topics()})

        if path == '/api/quiz/stats':
            sid = qs.get('session_id', ['default_session'])[0].strip() or 'default_session'
            return self._reply(200, {'success': True, 'stats': QuizFlashcardEngine.get_session_stats(sid)})

        if path == '/api/diagnostics/bundle':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            return self._reply(200, _build_diagnostics_bundle())

        if path == '/api/tasks':
            st = qs.get('status', ['OPEN'])[0].strip().upper()
            lim = _safe_int(qs.get('limit', ['50'])[0], 50, lo=1, hi=200)
            items = TASK_MANAGER.list_tasks(status=st, limit=lim)
            counts = TASK_MANAGER.get_summary_counts()
            return self._reply(200, {'success': True, 'status_filter': st, 'items': items, 'total': len(items), 'counts': counts})

        if path == '/api/study/stats':
            stats = STUDY_TRACKER.get_stats()
            counts = TASK_MANAGER.get_summary_counts()
            return self._reply(200, {'success': True, 'stats': stats, 'tasks': counts, 'flashcards': FLASHCARD_STORE.get_summary()})

        if path == '/api/flashcards':
            deck = qs.get('deck', [''])[0].strip() or None
            due_only = qs.get('due', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            lim = _safe_int(qs.get('limit', ['50'])[0], 50, lo=1, hi=200)
            cards = FLASHCARD_STORE.list_cards(deck=deck, due_only=due_only, limit=lim)
            return self._reply(200, {'success': True, 'items': cards, 'total': len(cards), 'summary': FLASHCARD_STORE.get_summary()})

        if path == '/api/briefing':
            lang = (qs.get('lang', ['vi'])[0] or 'vi').strip().lower()[:2]
            brief = DailyBriefingBuilder.build(
                reminder_manager=REMINDER_MANAGER,
                memory_store=USER_MEMORY,
                target_lang=lang,
                task_manager=TASK_MANAGER,
                study_tracker=STUDY_TRACKER,
            )
            return self._reply(200, {'success': True, **brief})

        # 1a1b6. API LUMI HYPER-CORE v11.0 SIGNATURE ENGINES (GET)
        if path == '/api/signature/state':
            sid = qs.get('session_id', [''])[0].strip() or None
            return self._reply(200, {
                'success': True,
                'synesthesia': CONVERSATION_ENGINE.synesthesia_engine.get_latest(),
                'active_mission': CONVERSATION_ENGINE.mission_orchestrator.get_active_mission(session_id=sid) or CONVERSATION_ENGINE.mission_orchestrator.get_active_mission(),
                'missions': CONVERSATION_ENGINE.mission_orchestrator.list_missions(limit=10),
                'routines': CONVERSATION_ENGINE.routine_engine.list_routines(),
                'active_bridge': CONVERSATION_ENGINE.interpreter_bridge.get_active_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_active_bridge(),
                'latest_bridge': CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge(),
                'learned_facts': CONVERSATION_ENGINE.voice_learner.list_facts(limit=25),
                'neural_trace': CONVERSATION_ENGINE.neural_trace.recent(limit=15),
                'estop_triggered': bool(GLOBAL_ROBOT_ARBITER.estop_triggered),
            })

        if path == '/api/routines':
            items = CONVERSATION_ENGINE.routine_engine.list_routines()
            return self._reply(200, {'success': True, 'items': items, 'total': len(items)})

        if path == '/api/missions':
            sid = qs.get('session_id', [''])[0].strip() or None
            items = CONVERSATION_ENGINE.mission_orchestrator.list_missions(limit=15)
            active = CONVERSATION_ENGINE.mission_orchestrator.get_active_mission(session_id=sid) or CONVERSATION_ENGINE.mission_orchestrator.get_active_mission()
            return self._reply(200, {
                'success': True,
                'active_mission': active,
                'items': items,
                'total': len(items),
                'estop_triggered': bool(GLOBAL_ROBOT_ARBITER.estop_triggered),
            })

        if path == '/api/bridge':
            sid = qs.get('session_id', [''])[0].strip() or None
            active = CONVERSATION_ENGINE.interpreter_bridge.get_active_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_active_bridge()
            latest = CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge()
            return self._reply(200, {'success': True, 'active_bridge': active, 'latest_bridge': latest})

        if path == '/api/bridge/export':
            sid = qs.get('session_id', [''])[0].strip() or None
            fmt = qs.get('format', ['md'])[0].strip().lower()
            br = CONVERSATION_ENGINE.interpreter_bridge.get_active_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge(session_id=sid) or CONVERSATION_ENGINE.interpreter_bridge.get_latest_bridge()
            if not br:
                return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Chưa có phiên cầu nối phiên dịch nào để xuất biên bản'}})
            md = LiveInterpreterBridge.build_minutes_markdown(br)
            if fmt == 'json':
                return self._reply(200, {'success': True, 'bridge': br, 'minutes_markdown': md})
            return self._reply(
                200,
                md.encode('utf-8'),
                'text/markdown; charset=utf-8',
                extra_headers={'Content-Disposition': f'attachment; filename="lumi_bridge_{br["id"]}.md"'},
            )

        if path == '/api/learned_facts':
            items = CONVERSATION_ENGINE.voice_learner.list_facts(limit=50)
            return self._reply(200, {'success': True, 'items': items, 'total': len(items)})

        # 1a1b7. API LUMI THESIS CORE v12.0 (A* Path Planner, Hybrid RAG, Pronunciation Analytics, Scientific Eval)
        if path == '/api/planner/map':
            wid = qs.get('world', ['hpc'])[0].strip().lower()
            return self._reply(200, {'success': True, 'map': AStarPathPlanner.get_map_info(wid)})

        if path == '/api/rag/stats':
            return self._reply(200, {
                'success': True,
                'stats': CONVERSATION_ENGINE.rag_engine.get_corpus_stats(),
                'documents': CONVERSATION_ENGINE.rag_engine.list_custom_documents(),
            })

        if path == '/api/rag/graph':
            lim = _safe_int(qs.get('limit', ['50'])[0], 50, lo=1, hi=200)
            snap = CONVERSATION_ENGINE.rag_engine.get_knowledge_graph_snapshot(limit=lim)
            return self._reply(200, {'success': True, **snap})

        if path == '/api/pronunciation/analytics':
            lim = _safe_int(qs.get('limit', ['20'])[0], 20, lo=1, hi=100)
            return self._reply(200, {
                'success': True,
                'analytics': CONVERSATION_ENGINE.pronunciation_lab.get_analytics(limit=lim),
            })

        if path == '/api/evaluation/run':
            fmt = qs.get('format', ['json'])[0].strip().lower()
            rep = run_scientific_evaluation()
            if fmt == 'md':
                md = format_evaluation_markdown(rep)
                return self._reply(
                    200,
                    md.encode('utf-8'),
                    'text/markdown; charset=utf-8',
                    extra_headers={'Content-Disposition': 'attachment; filename="lumi_thesis_evaluation_report.md"'},
                )
            if fmt == 'csv':
                csv_txt = format_evaluation_csv(rep)
                return self._reply(
                    200,
                    csv_txt.encode('utf-8'),
                    'text/csv; charset=utf-8',
                    extra_headers={'Content-Disposition': 'attachment; filename="lumi_thesis_evaluation_metrics.csv"'},
                )
            return self._reply(200, rep)

        # 1a1b8. API LUMI THESIS CORE v13.0 (SHA-256 Flight Recorder / Black-Box Audit)
        if path == '/api/flight_recorder':
            lim = _safe_int(qs.get('limit', ['30'])[0], 30, lo=1, hi=200)
            cat = qs.get('category', [''])[0].strip() or None
            ver = CONVERSATION_ENGINE.flight_recorder.verify_chain()
            items = CONVERSATION_ENGINE.flight_recorder.list_recent(limit=lim, category=cat)
            return self._reply(200, {'success': True, 'verification': ver, 'items': items, 'total': len(items)})

        if path == '/api/flight_recorder/verify':
            ver = CONVERSATION_ENGINE.flight_recorder.verify_chain()
            return self._reply(200, {'success': True, 'verification': ver})

        if path == '/api/flight_recorder/export':
            fmt = qs.get('format', ['csv'])[0].strip().lower()
            if fmt == 'json':
                ver = CONVERSATION_ENGINE.flight_recorder.verify_chain()
                items = CONVERSATION_ENGINE.flight_recorder.list_recent(limit=200)
                return self._reply(200, {'success': True, 'verification': ver, 'items': items})
            csv_data = CONVERSATION_ENGINE.flight_recorder.export_csv(limit=500)
            return self._reply(
                200,
                csv_data.encode('utf-8'),
                'text/csv; charset=utf-8',
                extra_headers={'Content-Disposition': 'attachment; filename="lumi_flight_recorder_audit.csv"'},
            )

        # 1a1b. Lightweight health probe for Docker/K8s/Watchdog: /api/health
        if path == '/api/health':
            return self._reply(200, {
                'success': True,
                'status': 'OK',
                'service': 'robot-lumi-os',
                'version': LUMI_OS_VERSION,
                'uptime_s': RUNTIME_SUPERVISOR.get_uptime_seconds(),
            })

        # 1a1c. API Kiến trúc & Sức khỏe mô-đun LUMI OS v10.0: /api/system/architecture
        if path == '/api/system/architecture':
            masked = PROVIDER_VAULT.get_masked_status()
            sim_snap = read_sim3d_telemetry()
            metrics = get_metrics_summary()
            return self._reply(200, {
                'success': True,
                'version': LUMI_OS_VERSION,
                'codename': 'LUMI-MASTER-SPEC-2026-V10.0',
                'modules': {
                    'runtime': ['security', 'provider_vault', 'training', 'supervisor', 'outbox', 'tts_normalizer', 'media', 'flight_recorder', 'auto_qa'],
                    'ai': ['campus_kb', 'language', 'pedagogy', 'tools', 'intent', 'temporal', 'productivity', 'utilities', 'quiz', 'polyglot', 'cognitive_skills', 'dev_and_life_skills', 'study_notes', 'workspace_tasks', 'translator_and_coach', 'reasoning_and_stem', 'signature_engines', 'path_planner', 'kinematics_twin', 'hybrid_rag', 'pronunciation_lab', 'scientific_eval', 'engine'],
                    'server': ['app', 'speech', 'sim3d_bridge', 'ros2_hw_client', 'camera', 'telemetry_sse'],
                    'frontend': ['lumi-icons', 'lumi-ui-store', 'lumi-charts', 'lumi-sse', 'lumi-autonomous', 'lumi-robotics-studio', 'lumi-scenes', 'lumi-galaxy-webgl', 'lumi-sensors-hub', 'lumi-admin', 'lumi-app'],
                },
                'active_ai': masked.get('active_status', {}),
                'sim3d_running': sim_snap.get('running', False),
                'ros2_hardware_connected': ROS2_HW_CLIENT.connected,
                'sim3d_world': ((sim_snap.get('telemetry') or {}).get('world')) or os.environ.get('LUMI_GAZEBO_WORLD', 'vietnam'),
                'sse_clients': TELEMETRY_HUB.active_client_count(),
                'metrics': {
                    'total_turns': metrics.get('total_turns', 0),
                    'latency_p50_ms': metrics.get('latency_p50_ms', 0),
                    'latency_p95_ms': metrics.get('latency_p95_ms', 0),
                },
                'uptime_s': RUNTIME_SUPERVISOR.get_uptime_seconds(),
            })

        # 1a2. API Phục vụ âm thanh cố định dự phòng & Earcons: /api/audio_fixed/<filename>
        if path.startswith('/api/audio_fixed/'):
            fname = path[len('/api/audio_fixed/'):]
            if not re.match(r'^[a-z0-9_]+\.wav$', fname):
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_FILENAME', 'message': 'Tên tệp âm thanh không hợp lệ'}})
            audio_root = os.path.realpath(os.path.join(ROOT, 'robot', 'audio_fixed'))
            target = os.path.realpath(os.path.join(audio_root, fname))
            if not target.startswith(audio_root + os.sep) or not os.path.isfile(target):
                # Safe fallback to neutral/English if a language WAV is missing
                base_prefix = fname.rsplit('_', 1)[0]
                fallback_path = os.path.realpath(os.path.join(audio_root, f'{base_prefix}_en.wav'))
                if fallback_path.startswith(audio_root + os.sep) and os.path.isfile(fallback_path):
                    target = fallback_path
                else:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy tệp âm thanh dự phòng'}})
            with open(target, 'rb') as wf:
                return self._reply(200, wf.read(), 'audio/wav')

        # 1a2b. API Phân giải & Phát trực tiếp luồng nhạc MP3 động (Zero preset): /api/media/resolve & /api/media/stream
        if path == '/api/media/resolve':
            q = (qs.get('q', [''])[0] or '').strip()
            artist = (qs.get('artist', [''])[0] or '').strip()
            is_next = qs.get('next', ['0'])[0] in ('1', 'true', 'yes')
            raw_excl = (qs.get('exclude', [''])[0] or '').strip()
            excl_ids = [x.strip() for x in raw_excl.split(',') if x.strip()] if raw_excl else []
            raw_excl_titles = (qs.get('exclude_titles', [''])[0] or '').strip()
            excl_titles = [x.strip() for x in raw_excl_titles.split('||') if x.strip()] if raw_excl_titles else []
            try:
                pick_idx = max(0, int(qs.get('pick', ['0'])[0]))
            except (ValueError, TypeError):
                pick_idx = 0
            if not q and not is_next:
                return self._reply(400, {'success': False, 'error': 'Thiếu tham số từ khóa bài hát (q)'})
            if is_next:
                track = UNIVERSAL_AUDIO_RESOLVER.resolve_next_track(
                    current_query=q, current_artist=artist, exclude_ids=excl_ids, exclude_titles=excl_titles, pick_index=pick_idx
                )
            else:
                track = UNIVERSAL_AUDIO_RESOLVER.resolve_track(
                    query=q, exclude_ids=excl_ids, exclude_titles=excl_titles, pick_index=pick_idx
                )
            if not track:
                return self._reply(404, {
                    'success': False,
                    'error': 'Không tìm thấy luồng âm thanh phù hợp cho yêu cầu này.'
                })
            return self._reply(200, {'success': True, **track})

        if path == '/api/media/lyrics':
            tid = (qs.get('tid', [''])[0] or '').strip()
            title = (qs.get('title', [''])[0] or '').strip()
            artist = (qs.get('artist', [''])[0] or '').strip()
            q = (qs.get('q', [''])[0] or '').strip()
            try:
                dur = max(0, int(float(qs.get('duration', ['0'])[0] or 0)))
            except (ValueError, TypeError):
                dur = 0
            lyrics_res = UNIVERSAL_AUDIO_RESOLVER.resolve_lyrics(
                title=title, artist=artist, query=q, duration_sec=dur, track_id=tid
            )
            return self._reply(200, lyrics_res)

        if path == '/api/media/stream':
            tid = (qs.get('tid', [''])[0] or '').strip()
            q = (qs.get('q', [''])[0] or '').strip()
            if not tid and not q:
                return self._reply(400, {'success': False, 'error': 'Thiếu tid hoặc q'})
            range_hdr = self.headers.get('Range')
            status_code, out_hdrs, upstream = UNIVERSAL_AUDIO_RESOLVER.open_upstream_stream(
                track_id=tid or None, query=q or None, range_header=range_hdr
            )
            if upstream is None:
                return self._reply(status_code or 404, {
                    'success': False,
                    'error': 'Luồng âm thanh hiện không khả dụng.'
                })
            try:
                self.send_response(status_code or 200)
                for hk, hv in (out_hdrs or {}).items():
                    self.send_header(hk, hv)
                self.end_headers()
                while True:
                    chunk = upstream.read(32768)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                try:
                    upstream.close()
                except Exception:
                    pass
            return

        # 1a3. API Tự dò 9 năng lực phần cứng & dịch vụ (30s cache): /api/system/capabilities
        if path == '/api/system/capabilities':
            force = qs.get('refresh', ['0'])[0] in ('1', 'true', 'yes')
            caps = RUNTIME_SUPERVISOR.discover_capabilities(force_refresh=force)
            return self._reply(200, {'success': True, **caps})

        if path == '/api/system/offline_status':
            kb_total = len(CAMPUS_LOCATIONS) if isinstance(CAMPUS_LOCATIONS, (list, tuple, dict)) else 0
            snap = build_offline_status_snapshot(RUNTIME_SUPERVISOR, kb_entries_count=kb_total)
            return self._reply(200, snap)

        if path == '/api/feedback':
            if not self._require_admin_token():
                return
            lim = _safe_int(qs.get('limit', ['20'])[0], 20, lo=1, hi=100)
            return self._reply(200, SESSION_FEEDBACK_STORE.get_summary(limit=lim))

        if path == '/api/handoff':
            if not self._require_admin_token():
                return
            st_f = qs.get('status', [''])[0]
            lim = _safe_int(qs.get('limit', ['30'])[0], 30, lo=1, hi=100)
            return self._reply(200, HANDOFF_TICKET_STORE.list_tickets(status=st_f, limit=lim))

        # 1a4. API Đọc 16 thông số tinh chỉnh nóng: /api/config/tuning
        if path == '/api/config/tuning':
            return self._reply(200, {'success': True, 'tuning': RUNTIME_SUPERVISOR.get_tuning()})

        # 1a4b. API Đọc cấu hình 10 phong cảnh Sáng/Tối & thiết lập giao diện (khớp 1-1 cảnh 3D): /api/config/scene
        if path == '/api/config/scene':
            sc_cfg = load_scene_config()
            eff_sid = _resolve_effective_scene_id(sc_cfg)
            w_meta = get_world_meta(eff_sid)
            return self._reply(200, {
                'success': True,
                'scene': sc_cfg,
                'light_scenes': list(VALID_LIGHT_SCENES),
                'dark_scenes': list(VALID_DARK_SCENES),
                'total_scenes': len(VALID_SCENES),
                'sim3d_world': {
                    'world': w_meta['id'],
                    'world_name': w_meta['name_vi'],
                    'sdf_file': w_meta['sdf_file'],
                    'stations_count': len(w_meta['stations']),
                },
            })

        # 1a5. API Đọc cấu hình âm thanh & giọng đọc 5 ngôn ngữ: /api/audio/profile
        if path == '/api/audio/profile':
            return self._reply(200, {'success': True, 'audio_profile': RUNTIME_SUPERVISOR.get_audio_profile()})

        # 1a6. API Trạng thái tự vận hành chuyên sâu (Token required): /api/autonomous/status
        if path == '/api/autonomous/status':
            if not self._require_admin_token():
                return
            counts = TRAINING_ENGINE.get_counts()
            budget = SECURITY_GUARD.get_daily_usage()
            caps = RUNTIME_SUPERVISOR.discover_capabilities()
            post_rep = RUNTIME_SUPERVISOR._post_report or RUNTIME_SUPERVISOR.run_post_diagnostics(
                estop_locked=GLOBAL_ROBOT_ARBITER.estop_triggered
            )
            return self._reply(200, {
                'success': True,
                'uptime_s': RUNTIME_SUPERVISOR.get_uptime_seconds(),
                'started_at': RUNTIME_SUPERVISOR.started_at_iso,
                'cloud_budget_used': budget['cloud_llm_calls'],
                'cloud_budget_limit': budget['daily_limit'],
                'cloud_budget': budget,
                'failover_order': PROVIDER_VAULT.get_failover_order(),
                'log_rotations': RUNTIME_SUPERVISOR.log_rotations,
                'client_recovery_count': RUNTIME_SUPERVISOR.client_recovery_count,
                'client_fsm_state': RUNTIME_SUPERVISOR.client_fsm_state,
                'last_client_heartbeat': RUNTIME_SUPERVISOR.last_client_heartbeat,
                'ros2_bridge': caps['capabilities']['ros2_bridge'],
                'battery': RUNTIME_SUPERVISOR.get_battery_policy(),
                'post': post_rep,
                **counts,
            })

        # 1a7. API Quản trị Provider Vault (localhost trực tiếp hoặc Token từ xa, 0 rò rỉ khóa gốc): /api/admin/providers
        if path == '/api/admin/providers':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            budget = SECURITY_GUARD.get_daily_usage()
            return self._reply(200, {'success': True, **PROVIDER_VAULT.get_masked_status(budget_info=budget, last_llm_error=EmbodiedReasoningAgent.LAST_LLM_ERROR)})

        if path == '/api/mcp/servers':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            return self._reply(200, {'success': True, **MCP_REGISTRY.list_servers()})

        if path == '/api/mcp/export':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            return self._reply(200, {'success': True, **MCP_REGISTRY.export_standard_mcp_json()})

        # 1a8. API Huấn luyện & Hàng đợi lỗi (Tất cả bắt buộc Token theo AUD-04 / BE-06)
        if path == '/api/training/knowledge':
            if not self._require_admin_token():
                return
            q = qs.get('q', [''])[0]
            lang = qs.get('lang', [''])[0]
            category = qs.get('category', [''])[0]
            items = TRAINING_ENGINE.list_knowledge(query=q, lang=lang, category=category)
            return self._reply(200, {'success': True, 'items': items, 'total': len(items)})

        if path == '/api/training/review_queue':
            if not self._require_admin_token():
                return
            status_f = qs.get('status', ['PENDING'])[0]
            items = TRAINING_ENGINE.list_review_queue(status=status_f)
            return self._reply(200, {'success': True, 'items': items, 'total': len(items)})

        if path == '/api/training/export.jsonl':
            if not self._require_admin_token():
                return
            jsonl_bytes = TRAINING_ENGINE.export_jsonl().encode('utf-8')
            return self._reply(
                200,
                jsonl_bytes,
                'application/x-ndjson; charset=utf-8',
                extra_headers={'Content-Disposition': 'attachment; filename="lumi_training_dataset.jsonl"'},
            )

        # 1b. API Danh sách hồ sơ giọng đọc 5 ngôn ngữ: /api/voices
        if path == '/api/voices':
            lang = qs.get('lang', [''])[0].strip().lower()
            grouped = list_voice_profiles_by_lang()
            audio_prof = RUNTIME_SUPERVISOR.get_audio_profile()
            if lang:
                return self._reply(200, {'success': True, 'lang': lang, 'voices': grouped.get(lang, []), 'language_voices': audio_prof.get('language_voices', {}).get(lang, {})})
            return self._reply(200, {'success': True, 'voices': grouped, 'voices_by_lang': grouped, 'language_voices': audio_prof.get('language_voices', {})})

        # 1c. API Thời tiết trực tuyến (có cache 10 phút, hỗ trợ ?fast=1 không chặn boot): /api/weather?city=...
        if path == '/api/weather':
            city = qs.get('city', ['hà nội'])[0].strip() or 'hà nội'
            fast_mode = qs.get('fast', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            return self._reply(200, get_cached_weather(city, non_blocking=fast_mode))

        # 2. API Cấu hình (bắt buộc X-Robot-Token theo BE-05/25): /api/config?file=...
        if path == '/api/config':
            if not self._require_admin_token():
                return
            name = qs.get('file', [''])[0]
            if name not in ALLOWED_CONFIGS:
                return self._reply(403, {'success': False, 'error': {'code': 'E_FORBIDDEN_CONFIG', 'message': 'Tệp cấu hình nằm ngoài danh sách cho phép'}})
            p = self._cfg_path()
            if not p or not os.path.isfile(p):
                return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy tệp cấu hình'}})
            with open(p, 'rb') as f:
                return self._reply(200, f.read(), 'text/plain; charset=utf-8')

        # 3. API Sức khỏe hệ thống: /api/system_stats
        if path == '/api/system_stats':
            stats = collect_system_stats(record_sample=True)
            return self._reply(200, stats)

        # 3.1. API Đo lường & Nhật ký chỉ số (Token required): /api/metrics
        if path == '/api/metrics':
            if not self._require_admin_token():
                return
            report = get_metrics_summary()
            return self._reply(200, report)

        # 3.3. API Ngân hàng bài tập luyện âm: /api/pedagogy/drills?lang=...
        if path == '/api/pedagogy/drills':
            lang = qs.get('lang', ['all'])[0].strip().lower()
            drills = PhoneticAssessmentEngine.get_drills(lang)
            return self._reply(200, {
                "success": True,
                "language": lang,
                "drills": drills,
                "total": len(drills)
            })

        # 3.4. API Hồ sơ năng lực người học: /api/pedagogy/profile
        if path == '/api/pedagogy/profile':
            profile = LearnerProfileManager.get_profile()
            return self._reply(200, {
                "success": True,
                "profile": profile
            })

        # 3.5. API Danh sách cử chỉ thân hình học robot: /api/robot/gestures
        if path == '/api/robot/gestures':
            gestures = RobotChoreographyEngine.get_available_gestures()
            return self._reply(200, {
                "success": True,
                "gestures": gestures,
                "total": len(gestures)
            })

        # 3.6. API Trạng thái Điều phối Vận hành & Tránh vật cản Arbiter: /api/robot/arbiter
        if path == '/api/robot/arbiter':
            return self._reply(200, {
                "success": True,
                "status": GLOBAL_ROBOT_ARBITER.get_status()
            })

        # 3.6b. API Tổng hợp Cảm biến & Kho Dữ liệu Thời gian thực: /api/sensors/snapshot
        if path == '/api/sensors/snapshot':
            return self._reply(200, collect_sensors_snapshot())

        # 3.6c. API Xuất Kho tri thức CSV trực tiếp: /api/data/export_kb
        if path == '/api/data/export_kb':
            kb_csv_path = os.path.join(ROOT, "data", "kb_seed.csv")
            if not os.path.isfile(kb_csv_path):
                return self._reply(404, {"success": False, "error": "Không tìm thấy data/kb_seed.csv"})
            with open(kb_csv_path, "rb") as f:
                return self._reply(
                    200,
                    f.read(),
                    "text/csv; charset=utf-8",
                    extra_headers={"Content-Disposition": 'attachment; filename="lumi_campus_kb.csv"'},
                )

        # 3.7. API Danh sách điểm đến Dẫn đường Khuôn viên (hỗ trợ lọc ?q=&lang=): /api/robot/nav_destinations
        if path == '/api/robot/nav_destinations':
            q = qs.get('q', [''])[0].strip().lower()
            lang = qs.get('lang', ['vi'])[0].strip().lower()[:2]
            filtered = []
            for d in NAV_DESTINATIONS:
                desc_localized = (d.get('translations') or {}).get(lang) or d.get('desc', '')
                item = dict(d)
                item['localized_desc'] = desc_localized
                if q:
                    blob = f"{item['id']} {item['name']} {item.get('building', '')} {desc_localized} {' '.join(item.get('aliases', []))}".lower()
                    if q not in blob:
                        continue
                filtered.append(item)
            return self._reply(200, {
                "success": True,
                "lang": lang,
                "destinations": filtered,
                "total": len(filtered),
                "active_tour": get_nav_tour_snapshot()
            })

        # 3.8. API Trạng thái Điều hướng Dẫn đường: /api/robot/nav_status
        if path == '/api/robot/nav_status':
            return self._reply(200, {
                "success": True,
                "active_tour": get_nav_tour_snapshot(),
                "estop_triggered": GLOBAL_ROBOT_ARBITER.estop_triggered
            })

        # 3.8b. API Trạng thái Mô phỏng 3D thời gian thực: /api/robot/sim3d/status
        if path == '/api/robot/sim3d/status':
            return self._reply(200, {
                "success": True,
                **_build_sim3d_payload(),
            })

        # 3.8b2. API Trạng thái Cầu nối Phần cứng Robot ROS 2 thật (RFC-6455 Hai chiều): /api/ros2/hardware/status
        if path == '/api/ros2/hardware/status':
            if qs.get('refresh_topics', ['0'])[0] in ('1', 'true', 'yes') and ROS2_HW_CLIENT.connected:
                ROS2_HW_CLIENT.request_topics()
                time.sleep(0.08)
            return self._reply(200, {
                "success": True,
                "estop_triggered": GLOBAL_ROBOT_ARBITER.estop_triggered,
                **ROS2_HW_CLIENT.get_status(),
            })

        # 3.8c. API Luồng ảnh JPEG Camera Mắt Robot 3D (có lớp HUD nhận diện vật cản & đồ vật): /api/robot/sim3d/camera.jpg
        if path in ('/api/robot/sim3d/camera.jpg', '/api/robot/sim3d/camera'):
            if os.path.isfile(SIM3D_CAM_FILE):
                try:
                    with open(SIM3D_CAM_FILE, 'rb') as cf:
                        return self._reply(200, cf.read(), 'image/jpeg')
                except Exception:
                    pass
            return self._reply(404, {'success': False, 'error': 'Camera 3D chưa có khung hình (hãy mở Gazebo 3D trước)'})

        # 3.8d. API Danh mục 1,200+ Chức năng, 18 Biểu cảm & 8 Chế độ Thông minh: /api/robot/capabilities/catalog
        if path == '/api/robot/capabilities/catalog':
            q = qs.get('q', [''])[0]
            dom = qs.get('domain', [''])[0]
            try:
                lim = int(qs.get('limit', ['36'])[0])
                off = int(qs.get('offset', ['0'])[0])
            except ValueError:
                lim, off = 36, 0
            data_cat = search_capabilities(query=q, domain=dom, limit=lim, offset=off)
            return self._reply(200, {
                "success": True,
                **data_cat,
                "expressions": EXPRESSION_CATALOG,
                "smart_modes": SMART_MODE_CATALOG,
            })

        # 3.9. API Thị giác máy tính Bám khuôn mặt: /api/robot/face_tracker
        if path == '/api/robot/face_tracker':
            with STATE_LOCK:
                tracker_snap = dict(FACE_TRACKER_STATE)
            return self._reply(200, {
                "success": True,
                "tracker": tracker_snap
            })

        # 3.10. API 6 Trạng thái Biểu cảm chuẩn mực Đồ án: /api/robot/expression_profiles
        if path == '/api/robot/expression_profiles':
            return self._reply(200, {
                "success": True,
                "profiles": EXPRESSION_PROFILES
            })

        # 3.11. API Ảnh tĩnh Camera Phần cứng Robot: /api/camera/snapshot
        if path == '/api/camera/snapshot':
            if not self._is_localhost_or_admin():
                return self._reply(403, {'success': False, 'error': 'Từ chối truy cập camera trái phép'})
            frame = HardwareCameraManager.get_frame()
            if frame:
                return self._reply(200, frame, 'image/jpeg')
            return self._reply(503, {'error': 'Camera phần cứng chưa sẵn sàng'})

        # 3.12. API Luồng Camera MJPEG Phần cứng: /api/camera/stream
        if path == '/api/camera/stream':
            if not self._is_localhost_or_admin():
                return self._reply(403, {'success': False, 'error': 'Từ chối truy cập luồng camera trái phép'})
            return self._stream_mjpeg_camera()

        # 3.13. API Lịch sử sửa code (chỉ đọc từ localhost/admin)
        if path.startswith('/api/code/'):
            if not self._is_localhost_or_admin():
                return self._reply(403, {'ok': False, 'success': False, 'error': 'Từ chối truy cập API mã nguồn trái phép'})
            if path == '/api/code/history':
                try:
                    from lumi_os.ai.code_editor import list_edit_history
                    return self._reply(200, {'ok': True, 'history': list_edit_history(20)})
                except Exception as exc:
                    return self._reply(500, {'ok': False, 'error': str(exc)})
            return self._reply(405, {'ok': False, 'error': 'Phương thức GET không được hỗ trợ cho endpoint này'})

        # 4. SEO Tệp robots.txt, sitemap.xml, site.webmanifest
        if path == '/robots.txt':
            r_path = os.path.join(ROOT, 'web', 'robots.txt')
            if os.path.isfile(r_path):
                with open(r_path, 'rb') as f:
                    return self._reply(200, f.read(), 'text/plain; charset=utf-8')
        if path == '/sitemap.xml':
            s_path = os.path.join(ROOT, 'web', 'sitemap.xml')
            if os.path.isfile(s_path):
                with open(s_path, 'rb') as f:
                    return self._reply(200, f.read(), 'application/xml; charset=utf-8')
        if path == '/site.webmanifest':
            m_path = os.path.join(ROOT, 'web', 'site.webmanifest')
            if os.path.isfile(m_path):
                with open(m_path, 'rb') as f:
                    return self._reply(200, f.read(), 'application/manifest+json; charset=utf-8')

        super().do_GET()

    def do_POST(self):
        global _LAST_BROWSER_CLIENT_SEEN_TS
        if 'Mozilla/' in (self.headers.get('User-Agent') or ''):
            _LAST_BROWSER_CLIENT_SEEN_TS = time.monotonic()
        try:
            return self._handle_post()
        except Exception as exc:
            return self._reply_internal_error('POST', exc)

    def _handle_post(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            content_length = int(self.headers.get('Content-Length', 0))
        except (ValueError, TypeError):
            return self._reply(400, {
                'success': False,
                'error': 'Header Content-Length không hợp lệ',
                'error_code': StandardErrorCodes.E_PARAM_MISSING
            })
        if content_length < 0:
            return self._reply(400, {
                'success': False,
                'error': 'Content-Length không được âm',
                'error_code': StandardErrorCodes.E_PARAM_MISSING
            })

        # LUMI-LOGIC-018: Giới hạn kích thước payload (tối đa 64KB cho JSON/cấu hình,
        # 5MB cho tệp âm thanh STT và 5MB cho lượt hỏi/telemetry kèm ảnh camera /api/vision/*)
        max_size = 5 * 1024 * 1024 if path in ('/api/stt', '/api/vision/chat', '/api/vision/telemetry') else 65536
        if content_length > max_size:
            # Drain bounded client payload on Windows loopback so closing does not emit TCP RST before 413 is read
            try:
                drain_left = min(content_length, 262144)
                while drain_left > 0:
                    chunk = self.rfile.read(min(drain_left, 16384))
                    if not chunk:
                        break
                    drain_left -= len(chunk)
            except Exception:
                pass
            self.close_connection = True
            return self._reply(413, {
                'success': False,
                'error': f'Kích thước dữ liệu quá lớn (vượt giới hạn {max_size} bytes)',
                'error_code': StandardErrorCodes.E_PAYLOAD_TOO_LARGE
            }, extra_headers={'Connection': 'close'})

        if path.startswith('/api/code/'):
            if not self._is_localhost_or_admin():
                try:
                    if 0 < content_length <= 65536:
                        self.rfile.read(content_length)
                except Exception:
                    pass
                self.close_connection = True
                return self._reply(403, {
                    'ok': False,
                    'success': False,
                    'error': 'Từ chối truy cập API mã nguồn: chỉ cho phép từ localhost hoặc quản trị viên hợp lệ.',
                    'error_code': StandardErrorCodes.E_UNAUTHORIZED,
                }, extra_headers={'Connection': 'close'})

        if path == '/api/code/edit':
            try:
                from lumi_os.ai.code_editor import StagingPatchTransaction
                from lumi_os.ai.agent_tools import run_code_agent_workflow
                body = self._read_body_json(content_length)
                before_snap = _snapshot_code_history_head()
                ops = body.get('operations')
                if isinstance(ops, list) and ops:
                    with StagingPatchTransaction(
                        summary=str(body.get('summary') or 'API code edit'),
                        confirmed=bool(body.get('confirmed')),
                    ) as tx:
                        st_res = tx.stage_batch(ops)
                        diff_prev = tx.get_diff_preview()
                        if not st_res.get('ok'):
                            st_res['diff_preview'] = diff_prev
                            return self._reply(400, st_res)
                        res = tx.commit()
                        res['diff_preview'] = diff_prev
                else:
                    file_hint = str(body.get('file') or '').strip()
                    instruction = str(body.get('instruction') or '').strip()
                    if not instruction:
                        return self._reply(400, {'ok': False, 'error': 'Thiếu trường instruction hoặc operations.'})
                    prompt = f"Trong file {file_hint}: {instruction}" if file_hint else instruction
                    sess_k = str(body.get('session_id') or 'code_api').strip()
                    res = run_code_agent_workflow(user_text=prompt, session_key=sess_k)
                _after_len, _after_head = _snapshot_code_history_head()
                if res.get('ok') and (
                    _has_py_extension(res.get('files'))
                    or (_after_head and _after_head != before_snap[1] and _has_py_extension(_after_head.get('files')))
                ):
                    res['requires_restart'] = True
                return self._reply(200 if res.get('ok') else 400, res)
            except Exception as exc:
                return self._reply(500, {'ok': False, 'error': str(exc)})

        if path == '/api/code/search':
            try:
                from lumi_os.ai.code_editor import search_codebase
                body = self._read_body_json(content_length)
                try:
                    max_res = max(1, min(50, int(body.get('limit') or 10)))
                except (ValueError, TypeError):
                    max_res = 10
                hits = search_codebase(str(body.get('query') or ''), max_results=max_res)
                return self._reply(200, {'ok': True, 'hits': hits})
            except Exception as exc:
                return self._reply(500, {'ok': False, 'error': str(exc)})

        if path == '/api/code/history':
            try:
                from lumi_os.ai.code_editor import list_edit_history
                self._read_body_json(content_length)
                return self._reply(200, {'ok': True, 'history': list_edit_history(20)})
            except Exception as exc:
                return self._reply(500, {'ok': False, 'error': str(exc)})

        if path == '/api/code/rollback':
            try:
                from lumi_os.ai.code_editor import rollback_last_edit
                self._read_body_json(content_length)
                res = rollback_last_edit()
                if res.get('ok') and _has_py_extension(res.get('files')):
                    res['requires_restart'] = True
                return self._reply(200 if res.get('ok') else 400, res)
            except Exception as exc:
                return self._reply(500, {'ok': False, 'error': str(exc)})

        if path == '/api/rag/sync':
            try:
                from lumi_os.ai.offline_rag import sync_knowledge_docs as _sync_rag
                stats = _sync_rag()
                return self._reply(200, {'ok': True, 'success': True, **stats})
            except Exception as _re:
                return self._reply(500, {'ok': False, 'success': False, 'error': str(_re)})

        # 0. API Quản lý Vòng đời Phiên (Idempotent): /api/session/start & /api/session/reset
        if path == '/api/session/start':
            data = self._read_body_json(content_length)
            req_id = str(data.get('request_id') or '').strip()
            with STATE_LOCK:
                if req_id and req_id in SESSION_REQUEST_IDS:
                    sid = SESSION_REQUEST_IDS[req_id]
                else:
                    sid = f"sess_{int(time.time()*1000)}_{os.urandom(3).hex()}"
                    if req_id:
                        SESSION_REQUEST_IDS[req_id] = sid
                        if len(SESSION_REQUEST_IDS) > 500:
                            SESSION_REQUEST_IDS.pop(next(iter(SESSION_REQUEST_IDS)), None)
            CONVERSATION_ENGINE.get_or_create_session(sid)
            SECURITY_GUARD.increment_usage("total_sessions", 1)
            tuning = RUNTIME_SUPERVISOR.get_tuning()
            return self._reply(200, {
                'success': True,
                'session_id': sid,
                'lang': (_safe_str(data.get('lang'), 'vi') or 'vi')[:2].lower(),
                'mode': _safe_str(data.get('mode'), 'qa') or 'qa',
                'profile': _safe_str(data.get('profile')) or tuning.get('startup_listen_mode', 'AUTO_FREE'),
                'ttl_seconds': tuning.get('privacy_reset_sec', 180),
                'status': 'READY',
            })

        if path == '/api/session/reset':
            data = self._read_body_json(content_length)
            old_sid = str(data.get('session_id') or '').strip()
            reason_str = str(data.get('reason') or 'manual_reset')
            if old_sid:
                CONVERSATION_ENGINE.reset_session(old_sid)
            if bool(data.get('kiosk_privacy_wipe')) or reason_str == 'kiosk_privacy_timeout':
                try:
                    USER_MEMORY.delete_memory(clear_all=True, profile_id='kiosk')
                    if old_sid:
                        USER_MEMORY.delete_memory(clear_all=True, profile_id=old_sid)
                except Exception:
                    pass
            new_sid = f"sess_{int(time.time()*1000)}_{os.urandom(3).hex()}"
            CONVERSATION_ENGINE.get_or_create_session(new_sid)
            return self._reply(200, {
                'success': True,
                'cleared_session_id': old_sid,
                'new_session_id': new_sid,
                'session_id': new_sid,
                'reason': reason_str,
            })

        if path == '/api/feedback':
            data = self._read_body_json(content_length)
            try:
                fb_res = SESSION_FEEDBACK_STORE.record_feedback(
                    session_id=str(data.get('session_id') or ''),
                    rating=data.get('rating'),
                    lang=str(data.get('lang') or 'vi'),
                    mode=str(data.get('mode') or 'qa'),
                    source=str(data.get('source') or 'web'),
                    idempotency_key=str(data.get('idempotency_key') or ''),
                )
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_RATING', 'message': str(exc)}})
            return self._reply(200, fb_res)

        if path == '/api/handoff':
            data = self._read_body_json(content_length)
            ho_res = HANDOFF_TICKET_STORE.create_ticket(
                reason=str(data.get('reason') or ''),
                lang=str(data.get('lang') or 'vi'),
                location=str(data.get('location') or 'Sảnh HPC'),
                idempotency_key=str(data.get('idempotency_key') or ''),
            )
            tk = ho_res.get('ticket') or {}
            TELEMETRY_HUB.record_activity(
                category="handoff",
                message=f"Yêu cầu nhân viên hỗ trợ {tk.get('ticket_code', '')}: {tk.get('reason', '')}",
                status="warn",
                meta={"ticket_code": tk.get("ticket_code", ""), "location": tk.get("location", "")},
            )
            return self._reply(200, ho_res)

        # 0.5 API Hẹn giờ & Nhắc nhở Thông minh: POST /api/reminders
        if path == '/api/reminders':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            raw_text = _safe_str(data.get('text') or data.get('command'))
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            if raw_text:
                res_cmd = REMINDER_MANAGER.execute_voice_command(raw_text, target_lang=lang, session_id=sid)
                if not res_cmd:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_REMINDER', 'message': 'Không nhận diện được lệnh hẹn giờ/nhắc nhở hợp lệ'}})
                act = res_cmd.get('action') or {}
                ok_cmd = act.get('status') not in ('INVALID', 'MISSING_TIME')
                return self._reply(200 if ok_cmd else 400, {'success': ok_cmd, 'text': res_cmd.get('text', ''), 'intent': res_cmd.get('intent'), **act})
            dur = _safe_float(data.get('duration_sec'), -1.0)
            trig = _safe_float(data.get('trigger_at'), -1.0)
            if dur <= 0 and trig <= 0:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Cần truyền duration_sec, trigger_at hoặc text lệnh hẹn giờ'}})
            target_ts = trig if trig > 0 else (time.time() + dur)
            try:
                item = REMINDER_MANAGER.create_reminder(
                    label=_safe_str(data.get('label')),
                    trigger_at=target_ts,
                    kind=_safe_str(data.get('kind'), 'timer' if dur > 0 else 'reminder'),
                    duration_sec=dur if dur > 0 else None,
                    session_id=sid,
                    lang=lang,
                )
                return self._reply(200, {'success': True, 'reminder': item})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_REMINDER', 'message': str(exc)}})

        # 0.6 API Bộ nhớ Cá nhân Bền vững: POST /api/memory
        if path == '/api/memory':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            profile_id = _safe_str(data.get('profile_id'), 'default') or 'default'
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            act_mode = (_safe_str(data.get('action'), '') or '').strip().lower()
            raw_text = _safe_str(data.get('text') or data.get('command'))
            if act_mode == 'clear':
                deleted = USER_MEMORY.delete_memory(clear_all=True, profile_id=profile_id)
                return self._reply(200, {'success': True, 'deleted_count': deleted, 'items': []})
            if act_mode == 'observe' and raw_text:
                extracted = USER_MEMORY.auto_extract_from_utterance(raw_text, profile_id=profile_id)
                return self._reply(200, {'success': True, 'extracted': extracted, 'items': USER_MEMORY.list_memories(profile_id=profile_id)})
            if raw_text:
                res_cmd = USER_MEMORY.execute_voice_command(raw_text, target_lang=lang, profile_id=profile_id)
                if not res_cmd:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_MEMORY', 'message': 'Không nhận diện được lệnh ghi nhớ cá nhân hợp lệ'}})
                act = res_cmd.get('action') or {}
                blocked = act.get('status') == 'BLOCKED_SECRET'
                return self._reply(400 if blocked else 200, {'success': not blocked, 'text': res_cmd.get('text', ''), 'intent': res_cmd.get('intent'), **act})
            mem_key = _safe_str(data.get('key') or data.get('mem_key'))
            mem_val = _safe_str(data.get('value') or data.get('mem_value'))
            category = _safe_str(data.get('category'), 'fact') or 'fact'
            try:
                saved = USER_MEMORY.save_memory(mem_key=mem_key, mem_value=mem_val, category=category, profile_id=profile_id)
                return self._reply(200, {'success': True, 'item': saved})
            except PermissionError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_SECRET_BLOCKED', 'message': str(exc)}})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_MEMORY', 'message': str(exc)}})

        # 0.65 API Danh sách Việc cần làm Thông minh: POST /api/tasks & /api/tasks/complete
        if path == '/api/tasks':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            raw_text = _safe_str(data.get('text') or data.get('command'))
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            if raw_text:
                res_t = TASK_MANAGER.execute_voice_command(raw_text, target_lang=lang, session_id=sid, study_tracker=STUDY_TRACKER)
                if not res_t:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_TASK', 'message': 'Không nhận diện được lệnh việc cần làm hợp lệ'}})
                return self._reply(200, {'success': True, 'text': res_t.get('text', ''), 'intent': res_t.get('intent'), **(res_t.get('action') or {})})
            title = _safe_str(data.get('title'))
            category = _safe_str(data.get('category')) or None
            priority = _safe_str(data.get('priority')) or None
            try:
                task = TASK_MANAGER.add_task(title=title, category=category, priority=priority, session_id=sid)
                return self._reply(200, {'success': True, 'task': task})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_TASK', 'message': str(exc)}})

        if path == '/api/tasks/complete':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            raw_id = data.get('id')
            tid = int(raw_id) if (isinstance(raw_id, int) or (isinstance(raw_id, str) and raw_id.isdigit())) else None
            kw = _safe_str(data.get('keyword')) or None
            res = TASK_MANAGER.complete_task(task_id=tid, keyword=kw)
            if res.get('completed_count') and res.get('task'):
                try:
                    t = res['task']
                    STUDY_TRACKER.log_activity('task_done', topic=t['title'][:80], minutes=10.0 if t['category'] == 'study' else 0.0)
                except Exception:
                    pass
            return self._reply(200, {'success': bool(res.get('completed_count')), **res})

        # 0.67 API Thẻ học Cá nhân Spaced-Repetition (Leitner): POST /api/flashcards & /api/flashcards/review
        if path == '/api/flashcards':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            raw_text = _safe_str(data.get('text') or data.get('command'))
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            if raw_text:
                res_fc = FLASHCARD_STORE.execute_voice_command(raw_text, target_lang=lang, session_id=sid, study_tracker=STUDY_TRACKER)
                if not res_fc:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_FLASHCARD', 'message': 'Không nhận diện được lệnh thẻ học hợp lệ'}})
                return self._reply(200, {'success': True, 'text': res_fc.get('text', ''), 'intent': res_fc.get('intent'), **(res_fc.get('action') or {})})
            try:
                card = FLASHCARD_STORE.create_card(
                    front=_safe_str(data.get('front')),
                    back=_safe_str(data.get('back')),
                    deck=_safe_str(data.get('deck'), 'general') or 'general',
                )
                return self._reply(200, {'success': True, 'card': card})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_FLASHCARD', 'message': str(exc)}})

        if path == '/api/flashcards/review':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            raw_id = data.get('id')
            cid = int(raw_id) if (isinstance(raw_id, int) or (isinstance(raw_id, str) and raw_id.isdigit())) else None
            if cid is None:
                return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_ID', 'message': 'Thiếu id thẻ học hợp lệ'}})
            remembered = bool(data.get('remembered', True))
            updated = FLASHCARD_STORE.record_review(cid, remembered=remembered)
            if not updated:
                return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy thẻ học'}})
            try:
                STUDY_TRACKER.log_activity('flashcard', topic=updated['front'][:60], minutes=2.0, score=1 if remembered else 0)
            except Exception:
                pass
            return self._reply(200, {'success': True, 'card': updated})

        # 0.7 API Chạy Tự kiểm thử Headless Auto-QA (POST /api/diagnostics/self_test)
        if path == '/api/diagnostics/self_test':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            fast = bool(data.get('fast', False))
            report = run_auto_backend_qa(include_dataset_100=not fast)
            TELEMETRY_HUB.record_activity(
                category="diagnostics",
                message=f"Tự kiểm thử Auto-QA: {report['checks_passed']}/{report['checks_total']} tiêu chí ({report['duration_ms']:.0f} ms)",
                status="success" if report.get("all_ok") else "warn",
                meta={"suites_passed": report["suites_passed"], "suites_total": report["suites_total"]},
            )
            return self._reply(200, report)

        # 0.8 API Đố vui Kiến thức & Từ vựng 5 Ngôn ngữ: POST /api/quiz/start & /api/quiz/answer
        if path == '/api/quiz/start':
            data = self._read_body_json(content_length)
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            topic = _safe_str(data.get('topic'), 'cntt').lower() or 'cntt'
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            res_q = QuizFlashcardEngine.start_quiz(session_id=sid, topic=topic, target_lang=lang)
            return self._reply(200, {'success': True, **res_q})

        if path == '/api/quiz/answer':
            data = self._read_body_json(content_length)
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            ans = _safe_str(data.get('answer') or data.get('text'))
            if not ans:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu đáp án answer'}})
            res_a = QuizFlashcardEngine.submit_answer(session_id=sid, answer_text=ans)
            return self._reply(200, {'success': True, **res_a})

        # 0.9 API LUMI HYPER-CORE v11.0 SIGNATURE ENGINES (POST: Routines, Missions, Bridge, Learned Facts)
        if path == '/api/routines':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            act = _safe_str(data.get('action')).lower()
            if act == 'run':
                ref = data.get('id') if data.get('id') is not None else _safe_str(data.get('trigger'))
                found = None
                for it in CONVERSATION_ENGINE.routine_engine.list_routines():
                    if (isinstance(ref, int) or (isinstance(ref, str) and ref.isdigit())) and it['id'] == int(ref):
                        found = it
                        break
                    if str(ref) and (it['trigger_display'].lower() == str(ref).lower() or it['trigger_key'] == str(ref).lower()):
                        found = it
                        break
                if not found:
                    found = CONVERSATION_ENGINE.routine_engine.find_matching_routine(str(ref or ''))
                if not found:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy kịch bản tự động'}})
                updated = CONVERSATION_ENGINE.routine_engine.mark_executed(found['id']) or found
                return self._reply(200, {'success': True, 'routine': updated, 'routine_actions': updated['actions']})

            raw_cmd = _safe_str(data.get('command') or data.get('text'))
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            if raw_cmd and not data.get('trigger'):
                v_res = CONVERSATION_ENGINE.routine_engine.try_handle_voice(raw_cmd, target_lang=lang)
                if not v_res:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_ROUTINE', 'message': 'Không nhận diện được cú pháp tạo kịch bản hợp lệ'}})
                blocked = v_res.get('intent') == 'routine_blocked_security'
                return self._reply(400 if blocked else 200, {'success': not blocked, 'text': v_res.get('text', ''), **(v_res.get('action') or {})})

            trig = _safe_str(data.get('trigger'))
            spec = _safe_str(data.get('spec') or data.get('command'))
            unsafe, reason = _is_sig_unsafe_or_secret(f"{trig} {spec}")
            if unsafe:
                return self._reply(400, {'success': False, 'error': {'code': 'E_SECURITY_BLOCKED', 'message': f'Nội dung kịch bản bị chặn bảo mật ({reason})'}})
            actions = data.get('actions') if isinstance(data.get('actions'), list) and data.get('actions') else EmbodiedRoutineEngine.compile_actions(spec)
            try:
                saved = CONVERSATION_ENGINE.routine_engine.save_routine(trig, spec or trig, actions, lang=lang)
                return self._reply(200, {'success': True, 'routine': saved})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_ROUTINE', 'message': str(exc)}})

        if path == '/api/missions':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            act = (_safe_str(data.get('action'), 'create') or 'create').lower()
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            mid = _safe_str(data.get('id') or data.get('mission_id')) or None
            estop_locked = bool(GLOBAL_ROBOT_ARBITER.estop_triggered)

            if act == 'create':
                goal = _safe_str(data.get('goal') or data.get('goal_text') or data.get('text'))
                lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
                if len(goal) < 3:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu mục tiêu nhiệm vụ (goal)'}})
                unsafe, reason = _is_sig_unsafe_or_secret(goal)
                if unsafe:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_SECURITY_BLOCKED', 'message': f'Mục tiêu nhiệm vụ bị chặn bảo mật ({reason})'}})
                mission = CONVERSATION_ENGINE.mission_orchestrator.create_mission(sid, goal, lang=lang)
                first_step = mission['steps'][0] if mission['steps'] else None
                sim_act = (first_step or {}).get('sim3d_action')
                if sim_act and not estop_locked:
                    try:
                        if sim_act.get('type') == 'expression':
                            publish_rosbridge_async('/lumi/cmd/expression', 'std_msgs/msg/String', {'data': json.dumps({'expression': sim_act.get('expression', 'FOCUSED'), 'duration_s': 7.0})})
                        elif sim_act.get('type') == 'smart_mode':
                            publish_rosbridge_async('/lumi/cmd/mode', 'std_msgs/msg/String', {'data': json.dumps({'mode': sim_act.get('mode', 'WELCOME_GREETER')})})
                        elif sim_act.get('type') == 'nav_goal':
                            publish_rosbridge_async('/lumi/cmd/nav_goal', 'std_msgs/msg/String', {'data': json.dumps(sim_act)})
                    except Exception:
                        pass
                return self._reply(200, {
                    'success': True,
                    'mission': mission,
                    'step': first_step,
                    'routine_actions': (first_step or {}).get('routine_actions') or [],
                    'sim3d_action': sim_act,
                    'estop_triggered': estop_locked,
                })

            if act == 'step':
                if estop_locked:
                    return self._reply(409, {'success': False, 'estop_triggered': True, 'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Khóa dừng khẩn cấp đang bật — không thể chuyển bước nhiệm vụ.'}})
                mission, step_obj, msg = CONVERSATION_ENGINE.mission_orchestrator.advance_step(mission_id=mid, session_id=sid, estop_locked=False)
                if not mission:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': msg}})
                sim_act = (step_obj or {}).get('sim3d_action')
                if sim_act:
                    try:
                        if sim_act.get('type') == 'expression':
                            publish_rosbridge_async('/lumi/cmd/expression', 'std_msgs/msg/String', {'data': json.dumps({'expression': sim_act.get('expression', 'FOCUSED'), 'duration_s': 7.0})})
                        elif sim_act.get('type') == 'smart_mode':
                            publish_rosbridge_async('/lumi/cmd/mode', 'std_msgs/msg/String', {'data': json.dumps({'mode': sim_act.get('mode', 'WELCOME_GREETER')})})
                        elif sim_act.get('type') == 'nav_goal':
                            publish_rosbridge_async('/lumi/cmd/nav_goal', 'std_msgs/msg/String', {'data': json.dumps(sim_act)})
                        elif sim_act.get('type') == 'move':
                            publish_rosbridge_async('/lumi/cmd/motion', 'std_msgs/msg/String', {'data': json.dumps({'action': sim_act.get('action', 'stop')})})
                    except Exception:
                        pass
                return self._reply(200, {
                    'success': True,
                    'mission': mission,
                    'step': step_obj,
                    'message': msg,
                    'routine_actions': (step_obj or {}).get('routine_actions') or [],
                    'sim3d_action': sim_act,
                })

            if act in ('pause', 'resume', 'abort'):
                st_map = {'pause': 'PAUSED', 'resume': 'RUNNING', 'abort': 'ABORTED'}
                mission = CONVERSATION_ENGINE.mission_orchestrator.set_status(st_map[act], mission_id=mid, session_id=sid)
                if not mission:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không tìm thấy nhiệm vụ đang hoạt động'}})
                return self._reply(200, {'success': True, 'mission': mission})

            return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_ACTION', 'message': f'Hành động nhiệm vụ không hợp lệ: {act}'}})

        if path == '/api/bridge':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            act = _safe_str(data.get('action')).lower()
            if not act:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu tham số action (start|close|translate)'}})
            sid = (_safe_str(data.get('session_id'), 'default_session') or 'default_session')[:64]
            if act == 'start':
                la = (_safe_str(data.get('lang_a'), 'vi') or 'vi').lower()[:2]
                lb = (_safe_str(data.get('lang_b'), 'ko') or 'ko').lower()[:2]
                br = CONVERSATION_ENGINE.interpreter_bridge.start_bridge(sid, la, lb)
                return self._reply(200, {'success': True, 'bridge': br})
            if act == 'close':
                bid = _safe_str(data.get('id') or data.get('bridge_id')) or None
                br = CONVERSATION_ENGINE.interpreter_bridge.close_bridge(session_id=sid, bridge_id=bid)
                if not br:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Không có phiên cầu nối nào đang mở'}})
                return self._reply(200, {'success': True, 'bridge': br, 'minutes_markdown': LiveInterpreterBridge.build_minutes_markdown(br)})
            if act == 'translate':
                utt = _safe_str(data.get('text'))
                if not utt:
                    return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu văn bản cần dịch'}})
                out = CONVERSATION_ENGINE.interpreter_bridge.translate_turn(sid, utt)
                if not out:
                    return self._reply(404, {'success': False, 'error': {'code': 'E_NOT_FOUND', 'message': 'Hãy bật cầu nối phiên dịch trước khi dịch lượt nói'}})
                return self._reply(200, {'success': True, **out})
            return self._reply(400, {'success': False, 'error': {'code': 'E_BAD_ACTION', 'message': f'Hành động cầu nối không hợp lệ: {act}'}})

        if path == '/api/learned_facts':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            fact_txt = _safe_str(data.get('text') or data.get('fact'))
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            unsafe, reason = _is_sig_unsafe_or_secret(fact_txt)
            if unsafe:
                return self._reply(400, {'success': False, 'error': {'code': 'E_SECURITY_BLOCKED', 'message': f'Không thể lưu thông tin mật hoặc không an toàn ({reason})'}})
            try:
                saved = CONVERSATION_ENGINE.voice_learner.teach_fact(fact_txt, lang=lang)
                return self._reply(200, {'success': True, 'fact': saved})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_FACT', 'message': str(exc)}})

        # 0.95 API LUMI THESIS CORE v12.0 (POST: A* Path Planner, Hybrid RAG Query & Document Ingestion)
        if path == '/api/planner/astar':
            data = self._read_body_json(content_length)
            world = _safe_str(data.get('world'), 'hpc') or 'hpc'
            start = data.get('start') if data.get('start') is not None else 'origin'
            goal = data.get('goal') if data.get('goal') is not None else 'library'
            dyn_obs = data.get('dynamic_obstacles') if isinstance(data.get('dynamic_obstacles'), list) else []
            v_max = _safe_float(data.get('v_max'), 0.22, lo=0.08, hi=1.0)
            dispatch_3d = bool(data.get('dispatch_3d', False))
            if dispatch_3d and GLOBAL_ROBOT_ARBITER.estop_triggered:
                return self._reply(409, {
                    'success': False,
                    'estop_triggered': True,
                    'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Khóa dừng khẩn cấp đang bật — không thể gửi quỹ đạo tới Robot 3D.'},
                })
            plan = AStarPathPlanner.plan(
                world_id=world, start=start, goal=goal, dynamic_obstacles=dyn_obs, v_max=v_max
            )
            if dispatch_3d and plan.get('reachable') and plan.get('goal'):
                gl = plan['goal']
                try:
                    publish_rosbridge_async('/lumi/cmd/nav_goal', 'std_msgs/msg/String', {
                        'data': json.dumps({'id': gl['id'], 'name': gl['name'], 'x': gl['x'], 'y': gl['y'], 'waypoints': plan.get('waypoints', [])})
                    })
                    plan['dispatched_3d'] = True
                    if ROS2_HW_CLIENT.connected:
                        plan['dispatched_real_ros2'] = ROS2_HW_CLIENT.publish_nav2_goal(gl['x'], gl['y'], 0.0)
                    else:
                        plan['dispatched_real_ros2'] = False
                    if bool(getattr(CONVERSATION_ENGINE, '_isolated_signature_db', False)) or (not bool(os.environ.get('PYTEST_CURRENT_TEST'))):
                        CONVERSATION_ENGINE.flight_recorder.record('navigation', 'ASTAR_DISPATCH_3D', {'world': plan['world'], 'goal': gl['id'], 'waypoints': len(plan.get('waypoints', []))}, severity='INFO')
                except Exception:
                    plan['dispatched_3d'] = False
            return self._reply(200, plan)

        # 0.96 API Mô phỏng Digital Twin Động học & PID Vòng kín (20Hz): POST /api/kinematics/simulate
        if path == '/api/kinematics/simulate':
            data = self._read_body_json(content_length)
            pid_params = {
                'v_max': _safe_float(data.get('v_max'), 0.26, lo=0.08, hi=1.0),
                'w_max': _safe_float(data.get('w_max'), 1.4, lo=0.4, hi=3.2),
                'kp_v': _safe_float(data.get('kp_v'), 1.10, lo=0.1, hi=8.0),
                'ki_v': _safe_float(data.get('ki_v'), 0.04, lo=0.0, hi=2.0),
                'kd_v': _safe_float(data.get('kd_v'), 0.12, lo=0.0, hi=3.0),
                'kp_w': _safe_float(data.get('kp_w'), 2.60, lo=0.2, hi=10.0),
                'ki_w': _safe_float(data.get('ki_w'), 0.05, lo=0.0, hi=2.0),
                'kd_w': _safe_float(data.get('kd_w'), 0.24, lo=0.0, hi=3.0),
            }
            wps = data.get('waypoints')
            if isinstance(wps, list) and len(wps) >= 2:
                sim_res = KinematicsDigitalTwin.simulate_waypoints(wps, **pid_params)
            else:
                world = _safe_str(data.get('world'), 'hpc') or 'hpc'
                start = data.get('start') if data.get('start') is not None else 'origin'
                goal = data.get('goal') if data.get('goal') is not None else 'library'
                dyn_obs = data.get('dynamic_obstacles') if isinstance(data.get('dynamic_obstacles'), list) else []
                sim_res = KinematicsDigitalTwin.plan_and_simulate(
                    world_id=world, start=start, goal=goal, dynamic_obstacles=dyn_obs, **pid_params
                )
            return self._reply(200 if sim_res.get('success') else 400, sim_res)

        if path == '/api/rag/query':
            data = self._read_body_json(content_length)
            q = _safe_str(data.get('query') or data.get('q'))
            if not q:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu câu truy vấn query'}})
            top_k = _safe_int(data.get('top_k'), 4, lo=1, hi=10)
            alpha = _safe_float(data.get('alpha'), 0.60, lo=0.0, hi=1.0)
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            res_rag = CONVERSATION_ENGINE.rag_engine.search(q, top_k=top_k, alpha=alpha, lang_hint=lang)
            return self._reply(200, {'success': True, **res_rag})

        if path == '/api/rag/agentic_search':
            data = self._read_body_json(content_length)
            q = _safe_str(data.get('query') or data.get('q'))
            if not q:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu câu truy vấn query'}})
            top_k = _safe_int(data.get('top_k'), 5, lo=1, hi=12)
            max_rounds = _safe_int(data.get('max_rounds'), 3, lo=1, hi=3)
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            use_web = bool(data.get('allow_web', True))
            from lumi_os.ai.tools import LiveWebSearchTool
            web_fn = (lambda q_str: LiveWebSearchTool.search(q_str, target_lang=lang)) if use_web else None
            ag_res = CONVERSATION_ENGINE.rag_engine.agentic_search(
                q,
                top_k=top_k,
                lang_hint=lang,
                mcp_registry=MCP_REGISTRY,
                web_search_fn=web_fn,
                max_rounds=max_rounds,
            )
            return self._reply(200, {'success': True, **ag_res})

        if path == '/api/rag/ingest':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            title = _safe_str(data.get('title'))
            content = _safe_str(data.get('content'))
            category = _safe_str(data.get('category'), 'thesis_doc') or 'thesis_doc'
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            try:
                ing = CONVERSATION_ENGINE.rag_engine.ingest_document(title=title, content=content, category=category, lang=lang)
                if bool(getattr(CONVERSATION_ENGINE, '_isolated_signature_db', False)) or (not bool(os.environ.get('PYTEST_CURRENT_TEST'))):
                    try:
                        CONVERSATION_ENGINE.flight_recorder.record('knowledge', 'RAG_DOC_INGEST', {'title': title[:80], 'chunks': ing.get('chunks_created', 0)}, severity='INFO')
                    except Exception:
                        pass
                return self._reply(200, {'success': True, 'document': ing, 'stats': CONVERSATION_ENGINE.rag_engine.get_corpus_stats()})
            except PermissionError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_SECURITY_BLOCKED', 'message': str(exc)}})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_DOC', 'message': str(exc)}})

        if path == '/api/rag/reindex':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            force_reindex = bool(data.get('force', False))
            sync_res = CONVERSATION_ENGINE.rag_engine.sync_vector_index(force=force_reindex)
            return self._reply(200, {
                'success': True,
                'sync': sync_res,
                'stats': CONVERSATION_ENGINE.rag_engine.get_corpus_stats(),
            })

        # 0b. API Tinh chỉnh nóng thông số vận hành & phong cách AI: /api/config/tuning
        if path == '/api/config/tuning':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Cần X-Robot-Token hợp lệ khi truy cập từ xa.'}})
            data = self._read_body_json(content_length)
            reset_defaults = bool(data.get('reset_defaults', False))
            updates = data.get('tuning') if isinstance(data.get('tuning'), dict) else data
            try:
                saved = RUNTIME_SUPERVISOR.update_tuning(updates, reset_defaults=reset_defaults)
                CONVERSATION_ENGINE.kb_match_threshold = float(saved.get('kb_match_threshold', 0.85))
                CONVERSATION_ENGINE.default_persona_style = str(saved.get('ai_persona_style', 'adaptive'))
                EmbodiedReasoningAgent.set_custom_persona(
                    name=saved.get('ai_persona_name', 'Lumi'),
                    role=saved.get('ai_persona_role', ''),
                    traits=saved.get('ai_persona_traits', ''),
                    pronouns=saved.get('ai_persona_pronouns', ''),
                )
                return self._reply(200, {'success': True, 'tuning': saved})
            except (ValueError, TypeError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_TUNING', 'message': str(exc)}})

        # 0b2. API Lưu cấu hình 10 phong cảnh Sáng/Tối & lịch chuyển đổi: /api/config/scene
        if path == '/api/config/scene':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ.'}})
            data = self._read_body_json(content_length)
            reset_defaults = bool(data.get('reset_defaults', False))
            updates = data.get('scene') if isinstance(data.get('scene'), dict) else data
            saved = save_scene_config(updates, reset_defaults=reset_defaults)
            eff_sid = _resolve_effective_scene_id(saved)
            sim3d_sync = sync_sim3d_with_scene(eff_sid, allow_relaunch=bool(data.get('sync_3d', True)))
            TELEMETRY_HUB.publish("sim3d", _build_sim3d_payload(override_world=sim3d_sync.get("world")))
            TELEMETRY_HUB.record_activity(
                category="system",
                message=f"Cập nhật phong cảnh 2D & 3D Gazebo: {sim3d_sync.get('world_name', eff_sid)} ({eff_sid})",
                status="success",
                meta={"scene_id": eff_sid, "auto_schedule": saved.get("auto_schedule"), "sim3d_world": sim3d_sync.get("world")},
            )
            return self._reply(200, {'success': True, 'scene': saved, 'sim3d_sync': sim3d_sync})

        # 0c. API Cấu hình giọng đọc & âm thanh 5 ngôn ngữ: /api/audio/profile
        if path == '/api/audio/profile':
            if not self._require_admin_token():
                return
            data = self._read_body_json(content_length)
            updates = data.get('audio_profile') if isinstance(data.get('audio_profile'), dict) else data
            try:
                saved = RUNTIME_SUPERVISOR.update_audio_profile(updates)
                return self._reply(200, {'success': True, 'audio_profile': saved})
            except (ValueError, TypeError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_AUDIO_PROFILE', 'message': str(exc)}})

        # 0d. API Nghe thử mẫu giọng đọc 5 ngôn ngữ: /api/voices/preview
        if path == '/api/voices/preview':
            data = self._read_body_json(content_length)
            allowed, retry_s, _ = SECURITY_GUARD.check_rate_limit(self._client_ip(), data.get('session_id', 'preview'))
            if not allowed:
                return self._reply(429, {'success': False, 'error': {'code': 'E_RATE_LIMIT', 'message': 'Quá nhiều yêu cầu nghe thử'}}, extra_headers={'Retry-After': retry_s})
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            gender = (_safe_str(data.get('gender'), 'nu') or 'nu').lower()
            style = _safe_str(data.get('style')).lower()
            default_samples = {
                'vi': 'Xin chào, tôi là Robot Lumi của Trường Cao đẳng Công nghệ Bách khoa Hà Nội.',
                'en': 'Hello, I am Robot Lumi from Hanoi Polytechnic College of Technology.',
                'zh': '您好，我是河内百科技术大专学院的机器人Lumi。',
                'ko': '안녕하세요, 하노이 백과기술전문대학의 로봇 루미입니다.',
                'ja': 'こんにちは、ハノイ百科技術短期大学のロボットルミです。',
            }
            engine = _safe_str(data.get('engine'), 'auto').lower()
            instructions = _safe_str(data.get('instructions'))
            sample_text = normalize_for_speech(_safe_str(data.get('sample_text')) or default_samples.get(lang, default_samples['vi']), lang=lang)
            audio_bytes = get_audio_bytes(sample_text, lang=lang, gender=gender, style=style, engine=engine, voice_instructions=instructions)
            if audio_bytes:
                return self._reply(200, audio_bytes, detect_audio_mime(audio_bytes))
            # Clean fallback to fixed welcome WAV
            fallback_wav = os.path.join(ROOT, 'robot', 'audio_fixed', f'welcome_{lang}.wav')
            if os.path.isfile(fallback_wav):
                with open(fallback_wav, 'rb') as wf:
                    return self._reply(200, wf.read(), 'audio/wav')
            return self._reply(503, {'success': False, 'error': {'code': 'E_TTS_UNAVAILABLE', 'message': 'Không thể tổng hợp âm thanh mẫu'}})

        # 0e. API Nhịp tim trình duyệt tự vận hành (POST-10): /api/autonomous/heartbeat
        if path == '/api/autonomous/heartbeat':
            data = self._read_body_json(content_length)
            fsm_st = str(data.get('fsm_state', '')).strip()
            RUNTIME_SUPERVISOR.record_client_heartbeat(
                fsm_state=fsm_st,
                recovery_count=data.get('recovery_count', 0),
                hardware_mute=data.get('hardware_mute', False),
            )
            if fsm_st and is_rosbridge_online(timeout=0.10):
                publish_rosbridge_async(
                    "/lumi/hud_text",
                    "std_msgs/msg/String",
                    {"data": json.dumps({"fsm_state": fsm_st})},
                )
            return self._reply(200, {'success': True, 'uptime_s': RUNTIME_SUPERVISOR.get_uptime_seconds(), 'ui_build': UI_BUILD_VERSION})

        # 0f. API Quản trị Nhà cung cấp AI (.env): /api/admin/providers* & /api/admin/backup
        if path == '/api/admin/providers':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            updates = dict(data.get('updates') or {})
            replace_provider = str(data.get('replace_provider') or '').strip().lower()
            if 'failover_order' in data:
                fo = data['failover_order']
                updates['LLM_FAILOVER_ORDER'] = ','.join(fo) if isinstance(fo, list) else str(fo)
            if 'daily_limit' in data:
                updates['DAILY_CLOUD_LLM_LIMIT'] = str(data['daily_limit'])
            # Allow flat key submissions as well
            for k, v in data.items():
                if k not in ('updates', 'failover_order', 'daily_limit', 'replace_provider') and k.isupper():
                    updates[k] = v
            try:
                res = PROVIDER_VAULT.save_updates(updates, replace_provider=replace_provider)
                EmbodiedReasoningAgent._ENDPOINT_CACHE.clear()
                EmbodiedReasoningAgent.LAST_LLM_ERROR = ""
                RUNTIME_SUPERVISOR.discover_capabilities(force_refresh=True)
                budget = SECURITY_GUARD.get_daily_usage()
                return self._reply(200, {'success': True, **res, **PROVIDER_VAULT.get_masked_status(budget_info=budget, last_llm_error="")})
            except (ValueError, TypeError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_PROVIDER_CFG', 'message': str(exc)}})

        if path == '/api/admin/providers/test':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            provider = str(data.get('provider') or 'gemini').strip().lower()
            probe = PROVIDER_VAULT.probe_provider(
                provider,
                api_key=str(data.get('api_key') or ''),
                model=str(data.get('model') or ''),
                base_url=str(data.get('base_url') or ''),
            )
            return self._reply(200, {'success': True, **probe})

        if path == '/api/mcp/servers':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            try:
                res = MCP_REGISTRY.upsert_server(data)
                return self._reply(200, {'success': True, **res})
            except (ValueError, TypeError, PermissionError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_MCP_CFG', 'message': str(exc)}})

        if path == '/api/mcp/servers/test':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            sid = str(data.get('id') or '').strip()
            try:
                res = MCP_REGISTRY.test_connection(server_id=sid, inline_payload=data)
                return self._reply(200, {'success': True, **res})
            except (ValueError, PermissionError, FileNotFoundError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_MCP_TEST_FAIL', 'message': str(exc)}})

        if path == '/api/mcp/servers/sync':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            sid = str(data.get('id') or '').strip()
            lang = (_safe_str(data.get('lang'), 'vi') or 'vi').lower()[:2]
            try:
                res = MCP_REGISTRY.sync_to_rag(server_id=sid, rag_engine=CONVERSATION_ENGINE.rag_engine, lang=lang)
                return self._reply(200, {'success': True, **res})
            except (ValueError, PermissionError, FileNotFoundError, RuntimeError) as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_MCP_SYNC_FAIL', 'message': str(exc)}})

        if path == '/api/admin/backup':
            if not self._require_admin_token():
                return
            try:
                res = RUNTIME_SUPERVISOR.create_hot_backup()
                if isinstance(res, dict):
                    payload = {'success': True, **res}
                else:
                    arch = str(res)
                    payload = {
                        'success': True,
                        'archive_path': arch,
                        'filename': os.path.basename(arch),
                        'size_bytes': os.path.getsize(arch) if os.path.isfile(arch) else 0,
                    }
                return self._reply(200, payload)
            except Exception as exc:
                return self._reply(500, {'success': False, 'error': {'code': 'E_BACKUP_FAIL', 'message': str(exc)}})

        # 0g. API Huấn luyện Nhiều Đợt & Duyệt lỗi (Token required): /api/training/*
        if path == '/api/training/knowledge':
            if not self._require_admin_token():
                return
            data = self._read_body_json(content_length)
            try:
                saved = TRAINING_ENGINE.upsert_knowledge(data, verified_by=str(data.get('verified_by') or 'admin'))
                return self._reply(200, {'success': True, 'item': saved})
            except ValueError as exc:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_KB', 'message': str(exc)}})

        if path == '/api/training/review_queue':
            data = self._read_body_json(content_length)
            allowed, retry_s, _ = SECURITY_GUARD.check_rate_limit(self._client_ip(), str(data.get('session_id') or 'report'))
            if not allowed:
                return self._reply(429, {'success': False, 'error': {'code': 'E_RATE_LIMIT', 'message': 'Quá nhiều báo cáo trong thời gian ngắn'}}, extra_headers={'Retry-After': retry_s})
            rid = TRAINING_ENGINE.enqueue_review(
                session_id=str(data.get('session_id') or 'web_ui'),
                turn_id=str(data.get('turn_id') or f"rep_{int(time.time()*1000)}"),
                trace_id=f"rep_{int(time.time()*1000)}",
                lang=str(data.get('lang') or 'vi')[:2],
                user_text=str(data.get('user_text') or ''),
                bot_reply=str(data.get('bot_reply') or ''),
                reply_source='user_report',
                latency_ms=0.0,
                reason_code=str(data.get('reason') or 'USER_REPORTED'),
            )
            return self._reply(200, {'success': True, 'review_id': rid})

        if path == '/api/training/review_queue/dismiss':
            if not self._require_admin_token():
                return
            data = self._read_body_json(content_length)
            rid = _safe_int(data.get('id') if data.get('id') is not None else data.get('review_id'), -1)
            if rid <= 0:
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Thiếu id bản ghi hợp lệ cần bỏ qua'}})
            ok = TRAINING_ENGINE.dismiss_review(rid)
            return self._reply(200 if ok else 404, {'success': ok, 'dismissed_id': rid})

        # 1. API Cấu hình lưu tệp (Token required, 6 tệp thật gồm lumi.yaml): /api/config?file=...
        if path == '/api/config':
            if not self._require_admin_token():
                return
            name = parse_qs(urlparse(self.path).query).get('file', [''])[0]
            if name not in ALLOWED_CONFIGS:
                return self._reply(403, {'success': False, 'error': {'code': 'E_FORBIDDEN_CONFIG', 'message': 'Tệp không nằm trong danh sách cho phép'}})
            p = self._cfg_path()
            if not p:
                return self._reply(403, {'success': False, 'error': {'code': 'E_FORBIDDEN_CONFIG', 'message': 'Tệp không được phép sửa'}})

            data = self.rfile.read(content_length)

            # LUMI-LOGIC-019: Xác thực cú pháp và lược đồ cấu hình (Config Schema Validation)
            basename = os.path.basename(p)
            if p.endswith('.json'):
                try:
                    loaded_json = json.loads(data)
                    if not isinstance(loaded_json, dict):
                        return self._reply(400, {
                            'success': False,
                            'error': 'Nội dung JSON phải là một Object/Dictionary ở cấp gốc',
                            'error_code': StandardErrorCodes.E_CONFIG_INVALID
                        })
                    if basename == 'audio_params.json':
                        required_keys = {'audio_io', 'tts_engine'}
                        missing = required_keys - set(loaded_json.keys())
                        if missing:
                            return self._reply(400, {
                                'success': False,
                                'error': f'Thiếu các trường bắt buộc trong audio_params.json: {list(missing)}',
                                'error_code': StandardErrorCodes.E_CONFIG_INVALID
                            })
                except ValueError as e:
                    return self._reply(400, {
                        'success': False,
                        'error': f'JSON sai cú pháp: {e}',
                        'error_code': StandardErrorCodes.E_CONFIG_INVALID
                    })
            elif p.endswith('.yaml') or p.endswith('.yml'):
                if HAS_YAML:
                    try:
                        loaded_yaml = yaml.safe_load(data)
                        if not isinstance(loaded_yaml, dict):
                            return self._reply(400, {
                                'success': False,
                                'error': 'Nội dung YAML phải là một Mapping/Dictionary ở cấp gốc',
                                'error_code': StandardErrorCodes.E_CONFIG_INVALID
                            })
                        if basename == 'dialogue_rules.yaml':
                            required_keys = {'pedagogical_modes', 'language_rules'}
                            missing = required_keys - set(loaded_yaml.keys())
                            if missing:
                                return self._reply(400, {
                                    'success': False,
                                    'error': f'Thiếu các trường bắt buộc trong dialogue_rules.yaml: {list(missing)}',
                                    'error_code': StandardErrorCodes.E_CONFIG_INVALID
                                })
                        elif basename == 'hardware_pins.yaml':
                            required_keys = {'actuators', 'audio_interfaces'}
                            missing = required_keys - set(loaded_yaml.keys())
                            if missing:
                                return self._reply(400, {
                                    'success': False,
                                    'error': f'Thiếu các trường bắt buộc trong hardware_pins.yaml: {list(missing)}',
                                    'error_code': StandardErrorCodes.E_CONFIG_INVALID
                                })
                    except Exception as e:
                        return self._reply(400, {
                            'success': False,
                            'error': f'YAML sai cú pháp: {e}',
                            'error_code': StandardErrorCodes.E_CONFIG_INVALID
                        })

            if os.path.isfile(p):
                shutil.copy2(p, p + '.bak')
            tmp = p + '.tmp'
            with open(tmp, 'wb') as f:
                f.write(data)
            os.replace(tmp, p)
            return self._reply(200, {'success': True, 'file': basename, 'message': 'Đã lưu nguyên tử và sao lưu .bak'})

        # 2. API Đối thoại thông minh (JSON /api/chat & Real-Time SSE Streaming /api/chat/stream)
        if path in ('/api/chat', '/api/chat/stream'):
            is_sse_stream = (path == '/api/chat/stream')
            data = self._read_body_json(content_length)
            turn_id = _safe_str(data.get('turn_id')) or f"turn_{int(time.time()*1000)}"
            session_id = (_safe_str(data.get('session_id')) or "default_session")[:64]
            raw_text = data.get('text')
            if raw_text is None:
                raw_text = data.get('input_text')
            if raw_text is None:
                raw_text = data.get('message')
            user_text = _safe_str(raw_text)[:4000]
            req_lang = (_safe_str(data.get('language') or data.get('lang') or data.get('language_target'))).lower()[:2]
            mode = (_safe_str(data.get('mode'), 'qa') or 'qa').lower()
            _sess_for_lang = CONVERSATION_ENGINE.sessions.get(session_id) if hasattr(CONVERSATION_ENGINE, 'sessions') else None
            _prev_sess_lang = getattr(_sess_for_lang, 'target_lang', '') if _sess_for_lang is not None else ''
            if user_text and is_language_neutral_short(user_text):
                auto_detected = req_lang or _prev_sess_lang or 'vi'
            else:
                auto_detected = detect_language(user_text) if user_text else (req_lang or _prev_sess_lang or 'vi')
            user_low_no = strip_accents(user_text.lower()) if user_text else ''
            # Phát hiện lệnh rõ ràng yêu cầu đổi hẳn ngôn ngữ trò chuyện (5 ngôn ngữ VI/EN/KO/JA/ZH - #07)
            explicit_switch_lang = ''
            _is_creating_routine_or_mission = any(
                user_low_no.startswith(p)
                for p in (
                    'tao lenh', 'day lenh', 'lap lenh', 'luu lenh', 'tao quy trinh', 'tao kich ban',
                    'moi khi toi noi', 'moi khi minh noi', 'len ke hoach', 'lap nhiem vu',
                    'bat cau noi', 'bat phien dich', 'create routine', 'start bridge',
                )
            )
            if not _is_creating_routine_or_mission and any(k in user_low_no or k in user_text.lower() for k in (
                'noi chuyen bang tieng', 'tra loi bang tieng', 'noi bang tieng', 'chuyen sang tieng',
                'speak in ', 'reply in ', 'talk to me in ', 'switch to ',
                '한국어로 말해', '한국어로 대답', '한국어로 대화',
                '日本語で話', '日本語で答', '日本語で会話',
                '请用中文', '用中文回答', '用中文聊', '说中文',
            )):
                for l_code, cues in (
                    ('ko', ('tieng han', 'korean', '한국어')),
                    ('ja', ('tieng nhat', 'japanese', '日本語')),
                    ('zh', ('tieng trung', 'chinese', '中文')),
                    ('en', ('tieng anh', 'english')),
                    ('vi', ('tieng viet', 'vietnamese')),
                ):
                    if any(c in user_text.lower() or c in user_low_no for c in cues):
                        explicit_switch_lang = l_code
                        break

            # Kiểm tra câu hỏi giải thích / phản hồi ngữ cảnh (luôn trả lời đúng ngôn ngữ người hỏi!)
            is_explain_or_followup = any(k in user_low_no or k in user_text.lower() for k in (
                'la gi', 'nghia la', 'giai thich', 'vua roi', 'doc sao', 'doc the nao', 'day toi', 'day minh',
                'what does', 'what did you', 'explain', 'teach me', 'how do you say',
                '무슨 뜻', '알려줘', '가르쳐', 'どういう意味', '教えて', '什么意思', '教我',
            ))

            if explicit_switch_lang and mode != 'translate':
                target_lang = explicit_switch_lang
            elif not req_lang:
                target_lang = auto_detected
            elif mode in ('translate', 'roleplay'):
                target_lang = req_lang
            elif mode in ('practice', 'tutor') and not is_explain_or_followup:
                target_lang = req_lang if auto_detected == req_lang else auto_detected
            elif req_lang == 'vi':
                # Khi giao diện đang chọn Tiếng Việt (VI), tuyệt đối giữ Tiếng Việt trừ khi người dùng nói nguyên câu ngoại ngữ dài rõ ràng (>= 4 từ tiếng Anh hoặc >= 3 ký tự Hàn/Nhật/Trung)
                _cjk_cnt = len(re.findall(r'[\uac00-\ud7a3\u3040-\u30ff\u4e00-\u9fff]', user_text or ''))
                _word_cnt = len(re.findall(r'\b[a-zA-Z]{2,}\b', user_text or ''))
                _has_vi_mark = bool(re.search(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]', (user_text or '').lower()))
                if not _has_vi_mark and auto_detected in ('ko', 'ja', 'zh') and _cjk_cnt >= 3:
                    target_lang = auto_detected
                elif not _has_vi_mark and auto_detected == 'en' and _word_cnt >= 4 and not bool(data.get('voice_mode')):
                    target_lang = 'en'
                else:
                    target_lang = 'vi'
            else:
                target_lang = auto_detected if user_text else req_lang
            if target_lang not in ('vi', 'en', 'zh', 'ko', 'ja'):
                target_lang = 'vi'
            support_lang = (_safe_str(data.get('support_lang') or data.get('language_support')) or auto_detected or target_lang).lower()[:2]
            scenario = _safe_str(data.get('scenario')).lower() or None
            translate_to = (_safe_str(data.get('translate_to') or data.get('dst_lang'))).lower()[:2] or None
            if mode == 'translate' and not translate_to:
                translate_to = support_lang if support_lang != target_lang else ('en' if target_lang == 'vi' else 'vi')
            style_preset = get_voice_style_preset(mode)
            tuning = RUNTIME_SUPERVISOR.get_tuning()
            default_speed = _safe_float(tuning.get('tts_speaking_rate', style_preset['rate']), 1.0, lo=0.5, hi=2.0)
            speed = _safe_float(data.get('speed'), default_speed, lo=0.5, hi=2.0)
            pitch = _safe_int(data.get('pitch'), _safe_int(style_preset.get('pitch_hz', 0), 0), lo=-30, hi=30)
            trace_id = f"trace_{int(time.time()*1000)}_{turn_id[-6:]}"

            # 2a. Dual-Key Rate Limit (IP, session_id)
            allowed, retry_s, rl_reason = SECURITY_GUARD.check_rate_limit(self._client_ip(), session_id)
            if not allowed:
                return self._reply(
                    429,
                    {
                        'success': False,
                        'trace_id': trace_id,
                        'session_id': session_id,
                        'error': {'code': rl_reason, 'message': f'Vượt giới hạn tốc độ hỏi đáp. Vui lòng chờ {retry_s} giây.'},
                    },
                    extra_headers={'Retry-After': retry_s},
                )

            # 2b. Chặn Prompt Injection & Trích xuất bí mật 5 ngôn ngữ
            blocked, inj_rule = detect_prompt_injection(user_text)
            if blocked:
                block_msg = get_injection_block_reply(target_lang)
                return self._reply(200, {
                    'success': True,
                    'protocol_version': '1.0',
                    'trace_id': trace_id,
                    'turn_id': turn_id,
                    'session_id': session_id,
                    'status': 'BLOCKED_SAFETY',
                    'text': block_msg,
                    'reply': block_msg,
                    'display_text': block_msg,
                    'spoken_text': normalize_for_speech(block_msg, lang=target_lang),
                    'speech_segments': [{'text': normalize_for_speech(block_msg, lang=target_lang), 'lang': target_lang, 'pause_after_ms': 0}],
                    'detected_lang': target_lang,
                    'language': target_lang,
                    'source': 'security_guard',
                    'security_rule': inj_rule,
                    'confidence': 1.0,
                    'latency_ms': 0.5,
                    'timings_ms': {'nlu_ms': 0.5, 'total_ms': 0.5},
                })

            playback_pos_raw = data.get('playback_position_sec') if data.get('playback_position_sec') is not None else data.get('currentTime')
            playback_pos = _safe_float(playback_pos_raw, -1.0, lo=0.0, hi=86400.0) if playback_pos_raw is not None else None
            if playback_pos is not None and playback_pos < 0:
                playback_pos = None

            req_gender = _safe_str(data.get('gender')).lower()
            req_style = _safe_str(data.get('style')).lower()
            req_engine = _safe_str(data.get('engine') or data.get('tts_engine'), 'auto').lower()
            req_voice_mode = bool(data.get('voice_mode') or data.get('live_voice'))
            req_tts_fast = bool(data.get('tts_fast')) or req_engine in ('fast', 'turbo') or (
                req_voice_mode and req_engine in ('', 'auto')
            )
            req_persona_style = (
                _safe_str(data.get('persona_style')).lower()
                or str(RUNTIME_SUPERVISOR.get_tuning().get('ai_persona_style', 'adaptive'))
            )
            (_, resolved_gender, resolved_style), _ = resolve_voice_profile(
                lang=target_lang, gender=req_gender, style=req_style
            )
            req_gender = resolved_gender
            req_style = resolved_style

            # Đồng bộ trạng thái thanh nhạc MP3 thật từ trình duyệt vào phiên backend (track_id, title, artist, played_ids)
            mp3_ctx = data.get('mp3_context')
            if isinstance(mp3_ctx, dict) and (mp3_ctx.get('active') or mp3_ctx.get('track_id') or mp3_ctx.get('title')):
                try:
                    _sess_mp3 = CONVERSATION_ENGINE.get_or_create_session(session_id)
                    _c_title = str(mp3_ctx.get('title') or '').strip()
                    _c_artist = str(mp3_ctx.get('artist') or '').strip()
                    _c_tid = str(mp3_ctx.get('track_id') or '').strip()
                    _c_state = 'playing' if mp3_ctx.get('playing') else 'paused'
                    if _c_title or _c_tid:
                        _sess_mp3.active_media = {
                            'title': _c_title or (_sess_mp3.active_media or {}).get('title', ''),
                            'artist': _c_artist or (_sess_mp3.active_media or {}).get('artist', ''),
                            'media_id': _c_tid,
                            'provider': 'mp3_bar',
                            'playback_state': _c_state,
                        }
                    _p_ids = [str(x).strip() for x in (mp3_ctx.get('played_ids') or []) if str(x).strip()]
                    if _p_ids:
                        existing_ids = {str(m.get('media_id') or '') for m in (_sess_mp3.media_history or []) if isinstance(m, dict)}
                        for pid in _p_ids:
                            if pid not in existing_ids:
                                _sess_mp3.media_history.append({'media_id': pid, 'title': '', 'artist': ''})
                    _p_titles = [str(x).strip() for x in (mp3_ctx.get('played_titles') or []) if str(x).strip()]
                    if _p_titles:
                        _sess_mp3.played_titles = _p_titles[-12:]
                except Exception:
                    pass

            t_start = time.time()
            _low_norm = f" {_norm_vn_ascii(user_text)} "
            _is_media_voice = (
                any(m in _low_norm for m in (
                    " nhac ", " bai hat ", " bai ca ", " ca khuc ", " mp3 ",
                    " music ", " song ", " audio ", " playlist ", " youtube ",
                    " mo bai ", " bat bai ", " phat bai ", " nghe bai ",
                    " doi bai ", " chuyen bai ", " qua bai ", " sang bai ",
                    " bai khac ", " bai tiep ", " bai ke ", " bai sau ",
                    " nhac khac ", " doi nhac ", " chuyen nhac ", " bo qua bai ",
                    " nho nhac ", " to nhac ", " giam am luong ", " tang am luong ",
                    " bai nay ten gi ", " dang phat bai gi ", " ten bai hat ",
                    " tam dung nhac ", " dung nhac ", " tat nhac ", " tiep tuc nhac ",
                    " play ", " next ", " skip ",
                ))
                and not any(r in _low_norm for r in (
                    " robot ", " xe ", " di chuyen ", " mo phong ", " gazebo ", " bieu cam ", " che do ",
                ))
            )
            _sess_cur = CONVERSATION_ENGINE.sessions.get(session_id) if hasattr(CONVERSATION_ENGINE, 'sessions') else None
            _is_signature_voice = CONVERSATION_ENGINE.is_signature_voice_command(user_text, session_id=session_id)
            _is_utility_voice = (
                _is_signature_voice
                or ReminderTimerManager.is_reminder_command(user_text)
                or UserMemoryStore.is_memory_command(user_text)
                or SmartConverterEngine.is_conversion_query(user_text)
                or SmartTaskListManager.is_task_command(user_text)
                or StudyStreakTracker.is_study_stats_query(user_text)
                or FLASHCARD_STORE.is_flashcard_command(user_text, session_id=session_id)
                or QuizFlashcardEngine.is_quiz_command(user_text, session_id=session_id)
                or DailyBriefingBuilder.is_briefing_query(user_text)
                or CognitiveSkillsEngine.can_handle(user_text, session=_sess_cur)
                or DevAndLifeSkillsEngine.can_handle(user_text)
                or len(CognitiveSkillsEngine.split_compound_intents(user_text)) == 2
            )
            _is_code_voice = bool(EmbodiedReasoningAgent._classify_code_task(user_text, session=_sess_cur).get('is_code_task'))
            _allow_tier0 = (mode != 'translate' and not _is_media_voice and not _is_utility_voice and not _is_code_voice)
            vision_cmd = parse_vision_voice_command(user_text) if _allow_tier0 else None
            mode_cmd = parse_smart_mode_voice_command(user_text) if (_allow_tier0 and not vision_cmd) else None
            expr_cmd = parse_expression_voice_command(user_text) if (_allow_tier0 and not vision_cmd and not mode_cmd) else None
            adv_motion = parse_advanced_motion_command(user_text) if (_allow_tier0 and not vision_cmd and not mode_cmd and not expr_cmd) else None
            direct_motion = adv_motion or (parse_sim3d_voice_motion(user_text) if (_allow_tier0 and not vision_cmd and not mode_cmd and not expr_cmd) else {})
            cap_inquiry = parse_capability_inquiry(user_text) if (_allow_tier0 and not vision_cmd and not mode_cmd and not expr_cmd and not direct_motion) else False

            sse_headers_sent = False
            live_stream_chunks = 0
            live_ttft_ms = None
            sse_broken = False
            emitted_sent_offset = 0
            emitted_sent_count = 0
            emitted_raw_prefix = ""
            is_kiosk_turn = bool(data.get('kiosk')) or str(session_id or '').startswith('kiosk_')
            early_prewarmed_sentences = set()
            _is_synth_chat_sess = any(
                m in str(session_id or "").lower() for m in ("stress", "bench", "qa_", "test_", "fuzz_")
            )
            _allow_tts_prewarm = (
                not os.environ.get('LUMI_DISABLE_PREWARM')
                and not os.environ.get('PYTEST_CURRENT_TEST')
                and not _is_synth_chat_sess
            )
            _prewarm_rate_arg = f"{speed}x" if abs(speed - 1.0) > 0.01 else None
            _prewarm_pitch_arg = f"{'+' if pitch >= 0 else ''}{pitch}Hz" if pitch != 0 else None

            def _kickoff_sentence_tts_prewarm(sent_text: str, sent_lang: str, g_gender: str, g_style: str):
                if not _allow_tts_prewarm or not sent_text:
                    return
                clean_s = sent_text.strip()[:320]
                if not clean_s or clean_s in early_prewarmed_sentences:
                    return
                early_prewarmed_sentences.add(clean_s)

                def _run_prewarm(txt=clean_s, lg=sent_lang[:2], gd=g_gender, st=g_style):
                    try:
                        get_audio_bytes(
                            txt, lg, gd, st,
                            custom_rate=_prewarm_rate_arg,
                            custom_pitch=_prewarm_pitch_arg,
                            prefer_fast=req_tts_fast,
                            engine=req_engine,
                        )
                    except Exception:
                        pass

                threading.Thread(target=_run_prewarm, daemon=True, name="lumi-tts-sent-warm").start()

            def _emit_live_sse_chunk(delta_txt: str, full_txt: str):
                nonlocal sse_headers_sent, live_stream_chunks, live_ttft_ms, sse_broken, emitted_sent_offset, emitted_sent_count, emitted_raw_prefix
                if not is_sse_stream or sse_broken:
                    return
                safe_full = scrub_secrets(full_txt or "")
                safe_delta = scrub_secrets(delta_txt or "")
                if not safe_full:
                    return
                try:
                    if not sse_headers_sent:
                        self.send_response(200)
                        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
                        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                        self.send_header('X-Accel-Buffering', 'no')
                        self._apply_cors_headers()
                        self.end_headers()
                        sse_headers_sent = True
                        live_ttft_ms = round((time.time() - t_start) * 1000, 1)
                        self.wfile.write(TELEMETRY_HUB.format_sse("meta", {
                            "trace_id": trace_id,
                            "turn_id": turn_id,
                            "session_id": session_id,
                            "detected_lang": target_lang,
                            "source": "live_llm",
                            "ttft_ms": live_ttft_ms,
                        }))
                    try:
                        from lumi_os.ai.agent_tools import get_live_agent_status as _get_live_st
                        _live_st = _enrich_agent_status_5phases(_get_live_st())
                        if _live_st.get("active"):
                            self.wfile.write(TELEMETRY_HUB.format_sse("status", _live_st))
                    except Exception:
                        pass
                    self.wfile.write(TELEMETRY_HUB.format_sse("chunk", {
                        "index": live_stream_chunks,
                        "delta": safe_delta,
                        "text": safe_full,
                    }))
                    # Chỉ tách câu theo dấu ngắt câu thật (.!?。！？\n hoặc dấu phẩy/chấm phẩy sau >= 34 ký tự), tuyệt đối không cắt ngang cụm danh từ/từ nối
                    _first_clause_min = 34 if req_voice_mode else 58
                    _first_clause_scan = 16 if req_voice_mode else 28
                    while emitted_sent_offset < len(safe_full):
                        tail = safe_full[emitted_sent_offset:]
                        m_end = re.search(r'[.!?。！？\n]+(?:\s+|$)', tail)
                        if m_end is None and emitted_sent_count == 0 and len(tail) >= _first_clause_min:
                            m_end = re.search(r'[,;:，；：—]\s+', tail[_first_clause_scan:])
                            if m_end is not None:
                                end_pos = _first_clause_scan + m_end.end()
                            else:
                                break
                        elif m_end is not None:
                            end_pos = m_end.end()
                        else:
                            break
                        raw_sent = tail[:end_pos].strip()
                        if len(raw_sent) < (8 if req_voice_mode else 10):
                            break
                        emitted_sent_offset += end_pos
                        emitted_raw_prefix = safe_full[:emitted_sent_offset]
                        sent_spoken = normalize_for_speech(raw_sent, lang=target_lang).strip()[:320]
                        if sent_spoken:
                            self.wfile.write(TELEMETRY_HUB.format_sse("sentence", {
                                "index": emitted_sent_count,
                                "text": sent_spoken,
                                "lang": target_lang,
                            }))
                            if emitted_sent_count < 3:
                                _kickoff_sentence_tts_prewarm(sent_spoken, target_lang, req_gender, req_style)
                            emitted_sent_count += 1
                    self.wfile.flush()
                    live_stream_chunks += 1
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    sse_broken = True

            _before_code_snap = _snapshot_code_history_head()
            if vision_cmd:
                publish_rosbridge_async("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": "CURIOUS", "duration_s": 5.0})})
                sim_snap = read_sim3d_telemetry()
                vis_reply = build_vision_report_reply(sim_snap, lang=target_lang)
                publish_rosbridge_async("/lumi/hud_text", "std_msgs/msg/String", {"data": json.dumps({"fsm_state": "SPEAKING", "user_text": user_text[:80], "bot_reply": vis_reply[:90], "lang": target_lang})})
                res = {
                    "text": vis_reply,
                    "source": "robot_vision_perception",
                    "intent": "sim3d_vision_scan",
                    "intent_tier": "TIER_0_ROBOT_CONTROL",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                    "_sim3d_pre_action": {
                        "type": "vision_scan",
                        "dispatched": bool(sim_snap.get("running")),
                        "detected_objects": (sim_snap.get("telemetry") or {}).get("detected_objects", []),
                    },
                }
            elif mode_cmd:
                ok_mode = publish_rosbridge("/lumi/cmd/mode", "std_msgs/msg/String", {"data": json.dumps({"mode": mode_cmd["mode"]})})
                is_en_m = target_lang.startswith("en")
                m_reply = (
                    f"Smart mode switched to {mode_cmd['name_en']}." if is_en_m else
                    f"Dạ vâng! Robot Lumi đã kích hoạt chế độ thông minh: {mode_cmd['name_vi']}. {mode_cmd['desc_vi']}"
                )
                if not ok_mode:
                    m_reply += " (Chưa kết nối Gazebo 3D :9090 — hãy mở Mô phỏng 3D để quan sát trực tiếp.)"
                publish_rosbridge_async("/lumi/hud_text", "std_msgs/msg/String", {"data": json.dumps({"fsm_state": "SPEAKING", "user_text": user_text[:80], "bot_reply": m_reply[:90], "lang": target_lang})})
                res = {
                    "text": m_reply,
                    "source": "robot_smart_mode",
                    "intent": f"sim3d_mode_{mode_cmd['mode'].lower()}",
                    "intent_tier": "TIER_0_ROBOT_CONTROL",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                    "_sim3d_pre_action": {"type": "smart_mode", "mode": mode_cmd["mode"], "dispatched": ok_mode},
                }
            elif expr_cmd:
                ok_expr = publish_rosbridge("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": expr_cmd["expression"], "duration_s": 7.5})})
                is_en_e = target_lang.startswith("en")
                e_reply = (
                    f"Expression updated to {expr_cmd['name_en']} on my 3D face!" if is_en_e else
                    f"Dạ vâng! Robot Lumi đang thể hiện biểu cảm {expr_cmd['name_vi']} trên khuôn mặt 3D ({expr_cmd['desc_vi']})"
                )
                publish_rosbridge_async("/lumi/hud_text", "std_msgs/msg/String", {"data": json.dumps({"fsm_state": "SPEAKING", "user_text": user_text[:80], "bot_reply": e_reply[:90], "lang": target_lang})})
                res = {
                    "text": e_reply,
                    "source": "robot_face_expression",
                    "intent": f"sim3d_expr_{expr_cmd['expression'].lower()}",
                    "intent_tier": "TIER_0_ROBOT_CONTROL",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                    "_sim3d_pre_action": {"type": "expression", "expression": expr_cmd["expression"], "dispatched": ok_expr},
                }
            elif direct_motion:
                estop_locked = bool(GLOBAL_ROBOT_ARBITER.estop_triggered)
                dispatched_ok = False
                sim3d_pre = {}
                if not estop_locked:
                    sim3d_pre = dispatch_voice_to_sim3d(
                        user_text,
                        build_sim3d_motion_reply(direct_motion["action"], True, direct_motion.get("distance_m"), lang=target_lang),
                        lang=target_lang,
                        pre_motion=direct_motion,
                    )
                    dispatched_ok = bool(sim3d_pre.get("dispatched"))
                else:
                    sim3d_pre = {"type": "move", "action": direct_motion["action"], "blocked_estop": True, "dispatched": False}
                reply_motion = build_sim3d_motion_reply(
                    direct_motion["action"],
                    dispatched=dispatched_ok,
                    distance_m=direct_motion.get("distance_m"),
                    lang=target_lang,
                    estop_locked=estop_locked,
                )
                res = {
                    "text": reply_motion,
                    "source": "robot_motion_control",
                    "intent": f"sim3d_move_{direct_motion['action']}",
                    "intent_tier": "TIER_0_ROBOT_CONTROL",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                    "_sim3d_pre_action": sim3d_pre,
                }
            elif cap_inquiry:
                summ = get_capability_summary()
                dom_names = ", ".join(d["name_vi"] for d in summ["domains"][:6])
                cap_reply = (
                    f"Robot Lumi hiện được trang bị {summ['total_capabilities']} chức năng thực thi trên {summ['total_domains']} lĩnh vực "
                    f"({dom_names}...), gồm {summ['total_expressions']} biểu cảm khuôn mặt 3D động, {summ['total_smart_modes']} chế độ tự chủ thông minh, "
                    "nhận diện vật cản và đồ vật phía trước bằng LiDAR + Camera, điều khiển tiến/lùi/xoay/dẫn đường 5 khu vực HPC và hỏi đáp đa ngôn ngữ 5 thứ tiếng. "
                    "Bạn có thể mở ngăn kéo Mô phỏng 3D để tìm và bấm chạy trực tiếp từng chức năng!"
                )
                publish_rosbridge_async("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": "PROUD", "duration_s": 5.0})})
                res = {
                    "text": cap_reply,
                    "source": "robot_capability_registry",
                    "intent": "capability_catalog_overview",
                    "intent_tier": "TIER_0_ROBOT_CONTROL",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                    "_sim3d_pre_action": {"type": "capability_overview", "total_capabilities": summ["total_capabilities"]},
                }
            elif (
                mode == "qa"
                and target_lang in ("vi", "en", "zh", "ko", "ja")
                and strip_accents(user_text.lower()).strip(" .,!?:;") in {
                    "xin chao", "chao", "chao ban", "hello", "hi", "hey",
                    "ni hao", "你好", "您好", "annyeong", "안녕하세요",
                    "konnichiwa", "こんにちは", "ohayou", "おはよう",
                }
            ):
                p_name = str(tuning.get("ai_persona_name") or "Lumi").strip() or "Lumi"
                p_pronouns = str(tuning.get("ai_persona_pronouns") or "Mình – Bạn").strip()
                p_role = str(tuning.get("ai_persona_role") or "").strip()
                p_parts = [p.strip() for p in re.split(r"\s*[–—\-]\s*", p_pronouns, maxsplit=1) if p.strip()]
                self_p = p_parts[0] if len(p_parts) >= 1 else "Mình"
                user_p = p_parts[1] if len(p_parts) >= 2 else "bạn"
                user_p_low = user_p.lower()
                is_default_vi_persona = (
                    p_name == "Lumi"
                    and strip_accents(self_p.lower()) == "minh"
                    and strip_accents(user_p_low) == "ban"
                    and req_persona_style in ("", "adaptive")
                )
                is_ngoc_huyen_turn = (
                    req_persona_style == "ngoc_huyen"
                    or str(req_style or "").strip().lower().startswith("ngoc_huyen")
                )
                if target_lang == "vi" and is_ngoc_huyen_turn:
                    vi_greet = (
                        f"Chào {user_p_low} nha! Hổng biết ngày hôm nay của {user_p_low} như thế nào rồi ta? "
                        f"{self_p} là {p_name} đây — đang hào hứng lắm luôn nè, tụi mình bắt đầu trò chuyện hay khám phá điều gì thú vị luôn nghen!"
                    )
                elif target_lang == "vi" and not is_default_vi_persona:
                    role_clause = f" ({p_role})" if p_role and len(p_role) <= 85 else ""
                    if req_persona_style == "witty_friend" or strip_accents(self_p.lower()) in ("tui", "to"):
                        vi_greet = f"Chào {user_p_low} nha! {self_p} là {p_name}{role_clause} đây — hôm nay {user_p_low} muốn tụi mình trò chuyện hay khám phá chủ đề gì nào?"
                    elif strip_accents(self_p.lower()) == "em":
                        vi_greet = f"Dạ xin chào {user_p_low}! {self_p} là {p_name}{role_clause}, {self_p.lower()} có thể hỗ trợ thông tin hay dẫn đường gì cho {user_p_low} ạ?"
                    else:
                        vi_greet = f"Xin chào {user_p_low}! {self_p} là {p_name}{role_clause}, rất vui được trò chuyện cùng {user_p_low}. Hôm nay {self_p.lower()} có thể giúp gì cho {user_p_low}?"
                else:
                    vi_greet = "Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành cùng bạn. Bạn muốn hỏi đáp, luyện giao tiếp hay điều khiển robot?"
                greeting_reply = {
                    "vi": vi_greet,
                    "en": f"Hello! I'm {p_name}, ready to help you chat, practice, or control the robot.",
                    "zh": f"你好！我是 {p_name}，很高兴和你交流。你想问答、练习语言还是控制机器人？",
                    "ko": f"안녕하세요! 저는 {p_name}입니다. 대화, 언어 연습 또는 로봇 제어를 도와드릴까요?",
                    "ja": f"こんにちは！私は {p_name} です。会話練習、質問、ロボット操作のどれをお手伝いしましょうか？",
                }[target_lang]
                res = {
                    "text": greeting_reply,
                    "source": "local_greeting",
                    "intent": "greeting",
                    "intent_tier": "TASK_CONTENT",
                    "language_response": target_lang,
                    "confidence": 1.0,
                    "status": "SUCCESS",
                }
            else:
                res = CONVERSATION_ENGINE.process_turn(
                    session_id=session_id,
                    turn_id=turn_id,
                    user_text=user_text,
                    target_lang=target_lang,
                    support_lang=support_lang,
                    mode=mode,
                    speed=speed,
                    pitch=pitch,
                    playback_position_sec=playback_pos,
                    gender=req_gender,
                    style=req_style,
                    scenario=scenario,
                    translate_to=translate_to,
                    persona_style=req_persona_style,
                    on_stream_chunk=_emit_live_sse_chunk if is_sse_stream else None,
                    voice_mode=req_voice_mode,
                )
            elapsed_ms = round((time.time() - t_start) * 1000, 2)
            if live_ttft_ms is not None:
                res["ttft_ms"] = live_ttft_ms

            # 2c. Secret Scrubber trên mọi văn bản đầu ra
            clean_reply = scrub_secrets(res.get("text") or "")
            resp_lang = (res.get("language_response") or res.get("language") or target_lang).lower()[:2]
            if resp_lang not in ('vi', 'en', 'zh', 'ko', 'ja'):
                resp_lang = target_lang
            _carrier_reply = re.sub(r"[\"'“”‘’«»`][^\"'“”‘’«»`]*[\"'“”‘’«»`]", " ", clean_reply)
            if resp_lang != 'vi' and re.search(
                r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]',
                _carrier_reply.lower(),
            ) and detect_language(_carrier_reply) == 'vi':
                resp_lang = 'vi'
            audio_prof = RUNTIME_SUPERVISOR.get_audio_profile()
            dual_enabled = bool((audio_prof.get("dual_voice_code_switching") or {}).get("enabled", True))
            spoken = normalize_for_speech(clean_reply, lang=resp_lang)
            segments = segment_multilingual_speech(clean_reply, primary_lang=resp_lang, dual_voice_enabled=dual_enabled)
            sentences = split_sentences_for_streaming(spoken)

            # 2c2. Gợi ý tiếp nối ĐÚNG NGỮ CẢNH (không chèn gợi ý trường/phòng vào tin nhắn nhạc hoặc trò chuyện thường)
            act_obj = res.get("action") if isinstance(res.get("action"), dict) else {}
            intent_str = str(res.get("intent") or "").lower()
            is_media_turn = (
                act_obj.get("type") in ("OPEN_MEDIA", "QUEUE_MEDIA", "STOP_MEDIA", "RESUME_MEDIA", "SET_MEDIA_VOLUME", "SEEK_MEDIA")
                or intent_str.startswith("media_")
                or act_obj.get("player_mode") == "mp3_bar"
            )
            low_ctx = (user_text + " " + clean_reply).lower()
            low_user = user_text.lower()
            is_campus_ctx = any(k in low_ctx for k in (
                'đào tạo', 'a2-102', 'a2-208', 'academic', 'thư viện', 'library',
                'canteen', 'nhà ăn', 'học phí', 'tuyển sinh', 'wi-fi', 'wifi',
                'phòng lab', 'khuôn viên', 'hpc', 'tín chỉ', 'công tác sinh viên',
                'campus', 'student affairs',
            )) or any(k in low_user for k in ('ở đâu', 'tầng mấy', 'chỉ đường', 'đường đến', 'where is'))

            if is_media_turn:
                followups = []
            elif mode == 'translate':
                followups = [
                    "Xin chào, thư viện ở tầng mấy?",
                    "Cho tôi hỏi đường đến Phòng Đào tạo A2-102.",
                    "Mật khẩu Wi-Fi khách của trường là gì?",
                ]
            elif mode == 'roleplay':
                rp_followups = {
                    "vi": [
                        "Vâng, mã số sinh viên của tôi là 2624CNT01.",
                        "Bước tiếp theo tôi cần làm gì?",
                    ],
                    "en": [
                        "Yes, here is my student ID card.",
                        "What are the next steps?",
                    ],
                    "zh": [
                        "好的，这是我的学生证号 2624CNT01。",
                        "接下来还需要办理什么步骤？",
                    ],
                    "ko": [
                        "네, 제 학번은 2624CNT01입니다.",
                        "다음 단계는 어떻게 진행되나요?",
                    ],
                    "ja": [
                        "はい、学籍番号は 2624CNT01 です。",
                        "次の手続きは何をすればいいですか？",
                    ],
                }
                followups = rp_followups.get(resp_lang, rp_followups["en"])
            elif any(k in low_ctx for k in ('đào tạo', 'a2-102', 'academic')):
                followups = ["Phòng Công tác Sinh viên A2-208 ở đâu?", "Giờ mở cửa Thư viện trung tâm?", "Học phí và lịch đăng ký tín chỉ?"]
            elif any(k in low_ctx for k in ('thư viện', 'library')):
                followups = ["Phòng Đào tạo A2-102 ở đâu?", "Nhà ăn Canteen nằm ở tòa nào?", "Mật khẩu Wi-Fi khách của trường?"]
            elif is_campus_ctx and resp_lang == 'en':
                followups = ["Where is Academic Affairs room A2-102?", "What is the campus guest Wi-Fi?", "Where is the AI & Robotics Lab?"]
            elif is_campus_ctx:
                followups = ["Phòng Đào tạo A2-102 ở đâu?", "Giờ mở cửa Thư viện trung tâm?", "Phòng Lab AI & Robotics ở đâu?"]
            else:
                followups = []

            act_source = act_obj.get("source")
            act_model = act_obj.get("model")
            reply_source = res.get("source") or act_source or res.get("intent") or "offline_rules"
            if reply_source in ("cognitive_persona_engine", "fallback"):
                reply_source = "offline_persona"
            is_generic = reply_source in ("fallback", "offline_persona", "empty_input_prompt") or ("chưa có thông tin" in clean_reply.lower())

            res["success"] = True
            res["trace_id"] = trace_id
            res["text"] = clean_reply
            res["reply"] = clean_reply
            res["display_text"] = clean_reply
            res["spoken_text"] = spoken
            if not res.get("speech_segments"):
                res["speech_segments"] = segments
            res["sentences"] = sentences
            res["suggestions"] = followups
            res["detected_lang"] = resp_lang
            res["language"] = resp_lang
            res["source"] = reply_source
            if act_model:
                res["model"] = act_model
            res["latency_ms"] = elapsed_ms
            res["style_preset"] = style_preset["preset"]
            res["persona_style"] = res.get("persona_style") or req_persona_style
            res["offline_mode"] = reply_source in ("learned_knowledge", "offline_rules", "offline_persona", "campus_kb")
            res["gender"] = res.get("gender") or req_gender
            res["style"] = res.get("style") or req_style
            if "timings_ms" in res:
                res["timings_ms"]["total_ms"] = elapsed_ms

            _attach_code_turn_metadata(res, _before_code_snap, session_id)

            try:
                SECURITY_GUARD.increment_usage("total_turns", 1)
            except Exception:
                pass

            # 2d. Tự phát hiện 4 tín hiệu lỗi vào AutoReviewQueue (đã ẩn danh PII) — chạy tuần tự trong luồng nền sau khi trả kết quả
            _in_pytest = bool(os.environ.get("PYTEST_CURRENT_TEST"))
            if _in_pytest:
                flagged_reasons = TRAINING_ENGINE.evaluate_turn_for_review(
                    session_id=session_id,
                    turn_id=turn_id,
                    trace_id=trace_id,
                    lang=target_lang,
                    user_text=user_text,
                    bot_reply=clean_reply,
                    reply_source=reply_source,
                    latency_ms=elapsed_ms,
                    is_generic_fallback=is_generic,
                )
                res["review_flagged"] = flagged_reasons
            else:
                res["review_flagged"] = []

            # 2e. Chỉ liên thông 3D khi thực sự có lệnh điều khiển/dẫn đường 3D (không gắn thẻ 3D vào tin nhắn nhạc/chat/tiện ích thường)
            pre_sim3d = res.pop("_sim3d_pre_action", None)
            _raw_sig_sim3d = res.pop("sim3d_action", None)
            sig_sim3d = _raw_sig_sim3d if isinstance(_raw_sig_sim3d, dict) else None
            is_utility_turn = (
                reply_source in (
                    "reminder_timer_engine", "user_memory_store", "smart_converter_engine",
                    "quiz_flashcard_engine", "daily_briefing_engine", "polyglot_tutor_engine",
                    "cognitive_skills_engine", "dev_and_life_skills_engine",
                    "smart_task_manager", "study_streak_tracker",
                    "personal_flashcard_store", "translator_coach_engine",
                    "stem_robotics_engine",
                    "embodied_routine_engine", "autonomous_mission_orchestrator",
                    "live_interpreter_bridge", "instant_voice_learner",
                    "astar_path_planner", "hybrid_rag_engine",
                    "kinematics_digital_twin", "robot_flight_recorder",
                )
                or intent_str.startswith((
                    "reminder_", "memory_", "unit_convert_", "gpa_", "quiz_",
                    "daily_briefing", "polyglot_", "cognitive_", "multi_intent_",
                    "math_", "persona_", "meta_self_", "dev_", "health_",
                    "finance_", "geometry_", "task_", "study_", "flashcard_",
                    "english_grammar_", "offline_translate_", "roleplay_", "stem_",
                    "routine_", "mission_", "bridge_", "voice_fact_", "voice_teach_", "instant_voice_",
                    "astar_", "hybrid_rag_", "kinematics_", "flight_recorder_",
                ))
            )
            if sig_sim3d:
                if GLOBAL_ROBOT_ARBITER.estop_triggered:
                    sim3d_action = {**sig_sim3d, "blocked_estop": True, "dispatched": False}
                else:
                    try:
                        if sig_sim3d.get("type") == "expression":
                            publish_rosbridge_async("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": sig_sim3d.get("expression", "FOCUSED"), "duration_s": 7.0})})
                        elif sig_sim3d.get("type") == "smart_mode":
                            publish_rosbridge_async("/lumi/cmd/mode", "std_msgs/msg/String", {"data": json.dumps({"mode": sig_sim3d.get("mode", "WELCOME_GREETER")})})
                        elif sig_sim3d.get("type") == "nav_goal":
                            publish_rosbridge_async("/lumi/cmd/nav_goal", "std_msgs/msg/String", {"data": json.dumps(sig_sim3d)})
                        elif sig_sim3d.get("type") == "move":
                            publish_rosbridge_async("/lumi/cmd/motion", "std_msgs/msg/String", {"data": json.dumps({"action": sig_sim3d.get("action", "stop")})})
                    except Exception:
                        pass
                    sim3d_action = sig_sim3d
            elif is_media_turn or is_utility_turn:
                sim3d_action = None
            else:
                sim3d_action = pre_sim3d if pre_sim3d is not None else dispatch_voice_to_sim3d(user_text, clean_reply, lang=resp_lang)
            if sim3d_action and sim3d_action.get("type") not in (None, "", "hud_sync"):
                res["sim3d_action"] = sim3d_action

            if spoken and _allow_tts_prewarm:
                try:
                    g_gender = res["gender"]
                    g_style = res["style"]
                    prewarm_items = []
                    for sent_txt in (sentences or [])[:3]:
                        s_clean = (sent_txt or "").strip()[:320]
                        if s_clean and s_clean not in early_prewarmed_sentences:
                            prewarm_items.append({"text": s_clean, "lang": resp_lang})
                    for seg in (segments or [])[:2]:
                        seg_txt = (seg.get("text") or "").strip()[:320]
                        seg_lang = (seg.get("lang") or resp_lang)[:2]
                        if seg_txt and seg_txt not in early_prewarmed_sentences and all(x["text"] != seg_txt for x in prewarm_items):
                            prewarm_items.append({"text": seg_txt, "lang": seg_lang})

                    if prewarm_items:
                        def _prewarm_dual_segments(segs_to_warm, p_gender, p_style, p_rate, p_pitch, p_fast, p_engine):
                            for seg in segs_to_warm:
                                seg_txt = (seg.get("text") or "").strip()[:320]
                                seg_lang = (seg.get("lang") or resp_lang)[:2]
                                if not seg_txt:
                                    continue
                                try:
                                    get_audio_bytes(
                                        seg_txt, seg_lang, p_gender, p_style,
                                        custom_rate=p_rate,
                                        custom_pitch=p_pitch,
                                        prefer_fast=p_fast,
                                        engine=p_engine,
                                    )
                                except Exception:
                                    pass

                        threading.Thread(
                            target=_prewarm_dual_segments,
                            args=(prewarm_items[:3], g_gender, g_style, _prewarm_rate_arg, _prewarm_pitch_arg, req_tts_fast, req_engine),
                            daemon=True,
                        ).start()
                except Exception:
                    pass

            metric_record = {
                "trace_id": trace_id,
                "turn_id": turn_id,
                "session_id": session_id,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "language": target_lang,
                "input_text": scrub_secrets(user_text[:200]),
                "source": reply_source,
                "intent_tier": res.get("intent_tier"),
                "intent": res.get("intent"),
                "meta_action": res.get("meta_action"),
                "latency_ms": elapsed_ms,
                "status": res.get("status", "SUCCESS")
            }
            if _in_pytest:
                record_turn_metric(metric_record)
            else:
                def _bg_post_turn(rec, s_id, t_id, tr_id, lg, u_txt, b_rep, r_src, l_ms, is_gen):
                    with _BG_SQLITE_LOCK:
                        try:
                            record_turn_metric(rec)
                        except Exception:
                            pass
                        if not is_kiosk_turn:
                            try:
                                USER_MEMORY.auto_extract_from_utterance(u_txt)
                            except Exception:
                                pass
                        try:
                            TRAINING_ENGINE.submit_turn_for_background_training(
                                session_id=s_id,
                                turn_id=t_id,
                                trace_id=tr_id,
                                lang=lg,
                                user_text=u_txt,
                                bot_reply=b_rep,
                                reply_source=r_src,
                                latency_ms=l_ms,
                                is_generic_fallback=is_gen,
                            )
                        except Exception:
                            pass

                threading.Thread(
                    target=_bg_post_turn,
                    args=(metric_record, session_id, turn_id, trace_id, target_lang, user_text, clean_reply, reply_source, elapsed_ms, is_generic),
                    daemon=True,
                ).start()
            TELEMETRY_HUB.record_telemetry_sample(latency_ms=elapsed_ms)
            TELEMETRY_HUB.record_activity(
                category="dialogue",
                message=f"[{resp_lang.upper()}] {user_text[:72]} -> {reply_source} ({elapsed_ms:.0f} ms)",
                status="success" if res.get("status", "SUCCESS") == "SUCCESS" else "warn",
                meta={"trace_id": trace_id, "source": reply_source, "latency_ms": elapsed_ms, "lang": resp_lang},
            )

            if is_sse_stream:
                if sse_broken:
                    return
                try:
                    if not sse_headers_sent:
                        self.send_response(200)
                        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
                        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                        self.send_header('X-Accel-Buffering', 'no')
                        self._apply_cors_headers()
                        self.end_headers()
                        self.wfile.write(TELEMETRY_HUB.format_sse("meta", {
                            "trace_id": trace_id,
                            "turn_id": turn_id,
                            "session_id": session_id,
                            "detected_lang": resp_lang,
                            "source": reply_source,
                            "model": res.get("model", ""),
                            "intent": res.get("intent", ""),
                        }))
                        self.wfile.flush()
                        # Stream sentence/clause chunks cleanly for instant local replies
                        stream_parts = [p for p in re.split(r'(?<=[.!?。\n])\s+', clean_reply) if p] or [clean_reply]
                        accumulated = ""
                        for idx, part in enumerate(stream_parts):
                            sep = (" " if (accumulated and not accumulated.endswith("\n")) else "")
                            delta = sep + part
                            accumulated += delta
                            self.wfile.write(TELEMETRY_HUB.format_sse("chunk", {
                                "index": idx,
                                "delta": delta,
                                "text": accumulated,
                            }))
                            part_spoken = normalize_for_speech(part, lang=resp_lang).strip()[:320]
                            if part_spoken:
                                self.wfile.write(TELEMETRY_HUB.format_sse("sentence", {
                                    "index": idx,
                                    "text": part_spoken,
                                    "lang": resp_lang,
                                }))
                            self.wfile.flush()
                    else:
                        rem_raw = ""
                        if not emitted_raw_prefix:
                            rem_raw = clean_reply
                        elif clean_reply.startswith(emitted_raw_prefix):
                            rem_raw = clean_reply[len(emitted_raw_prefix):]
                        else:
                            anchor = emitted_raw_prefix.strip()[-28:].strip()
                            anchor_pos = clean_reply.find(anchor) if len(anchor) >= 6 else -1
                            if anchor_pos != -1:
                                rem_raw = clean_reply[anchor_pos + len(anchor):]
                            elif emitted_sent_offset < len(clean_reply):
                                rem_raw = clean_reply[emitted_sent_offset:]
                        rem_spoken_full = normalize_for_speech(rem_raw, lang=resp_lang).strip()
                        if rem_spoken_full:
                            rem_parts = split_sentences_for_streaming(rem_spoken_full) or [rem_spoken_full]
                            for r_part in rem_parts:
                                r_clean = r_part.strip()
                                while len(r_clean) > 280:
                                    cut_at = r_clean.rfind(" ", 120, 280)
                                    if cut_at <= 0:
                                        cut_at = 280
                                    piece = r_clean[:cut_at].strip()
                                    r_clean = r_clean[cut_at:].strip()
                                    if piece:
                                        self.wfile.write(TELEMETRY_HUB.format_sse("sentence", {
                                            "index": emitted_sent_count,
                                            "text": piece,
                                            "lang": resp_lang,
                                        }))
                                        emitted_sent_count += 1
                                if r_clean:
                                    self.wfile.write(TELEMETRY_HUB.format_sse("sentence", {
                                        "index": emitted_sent_count,
                                        "text": r_clean,
                                        "lang": resp_lang,
                                    }))
                                    emitted_sent_count += 1
                            self.wfile.flush()
                    if res.get("action") or res.get("actions") or res.get("sim3d_action"):
                        self.wfile.write(TELEMETRY_HUB.format_sse("action", {
                            "action": res.get("action"),
                            "actions": res.get("actions"),
                            "sim3d_action": res.get("sim3d_action"),
                            "suggestions": res.get("suggestions", []),
                        }))
                        self.wfile.flush()
                    self.wfile.write(TELEMETRY_HUB.format_sse("done", res))
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
                return

            return self._reply(200, res)

        # 2b. API Hỏi đáp kèm ẢNH CAMERA (Vision VQA): /api/vision/chat
        # Tách riêng khỏi /api/chat để giữ nguyên giới hạn 64KB của hợp đồng văn bản,
        # đồng thời KHÔNG bịa nội dung ảnh khi chưa có mô hình thị giác.
        if path == '/api/vision/chat':
            data = self._read_body_json(content_length)
            turn_id = _safe_str(data.get('turn_id')) or f"vision_{int(time.time()*1000)}"
            session_id = (_safe_str(data.get('session_id')) or "default_session")[:64]
            image_sess = _safe_str(data.get('image_session_id') or data.get('frame_session_id'))
            if bool(data.get('camera_revoked')) or (data.get('camera_active') is False) or (image_sess and image_sess != session_id):
                return self._reply(409, {
                    'success': False,
                    'status': 'CAMERA_FRAME_INVALID',
                    'error': 'Khung hình camera đã bị thu hồi hoặc không thuộc phiên hội thoại hiện tại.',
                    'error_code': StandardErrorCodes.E_VISION_UNAVAILABLE,
                })
            image = _safe_str(data.get('image') or data.get('image_data_url'))
            if not image.startswith('data:image/'):
                return self._reply(400, {
                    'success': False,
                    'status': 'ERROR',
                    'error': 'Thiếu ảnh camera hợp lệ (data URL base64) trong trường "image"',
                    'error_code': StandardErrorCodes.E_INPUT_EMPTY
                })
            user_text = _safe_str(data.get('text') or data.get('input_text') or data.get('message'))
            target_lang = (_safe_str(data.get('language') or data.get('lang'), 'vi') or 'vi').lower()[:2]
            support_lang = (_safe_str(data.get('support_lang'), 'vi') or 'vi').lower()[:2]
            req_gender = _safe_str(data.get('gender')).lower()
            req_style = _safe_str(data.get('style')).lower()
            req_engine = _safe_str(data.get('engine') or data.get('tts_engine'), 'auto').lower()
            req_voice_mode = bool(data.get('voice_mode') or data.get('live_voice'))
            req_tts_fast = bool(data.get('tts_fast')) or req_engine in ('fast', 'turbo') or (
                req_voice_mode and req_engine in ('', 'auto')
            )
            req_persona_style = (
                _safe_str(data.get('persona_style')).lower()
                or str(RUNTIME_SUPERVISOR.get_tuning().get('ai_persona_style', 'adaptive'))
            )
            (_, resolved_gender, resolved_style), _ = resolve_voice_profile(
                lang=target_lang, gender=req_gender, style=req_style
            )
            req_gender = resolved_gender
            req_style = resolved_style

            t_start = time.time()
            res = CONVERSATION_ENGINE.process_turn(
                session_id=session_id,
                turn_id=turn_id,
                user_text=user_text,
                target_lang=target_lang,
                support_lang=support_lang,
                mode=_safe_str(data.get('mode'), 'free_talk') or 'free_talk',
                speed=_safe_float(data.get('speed'), 1.05, lo=0.5, hi=2.0),
                pitch=_safe_int(data.get('pitch'), 0, lo=-30, hi=30),
                gender=req_gender,
                style=req_style,
                image_data_url=image,
                persona_style=req_persona_style,
                voice_mode=req_voice_mode,
            )
            elapsed_ms = round((time.time() - t_start) * 1000, 2)
            trace_id = f"trace_{int(time.time()*1000)}_{turn_id[-6:]}"
            res['trace_id'] = trace_id
            res['gender'] = res.get('gender') or req_gender
            res['style'] = res.get('style') or req_style
            if 'timings_ms' in res:
                res['timings_ms']['total_ms'] = elapsed_ms

            try:
                record_turn_metric({
                    'trace_id': trace_id,
                    'turn_id': turn_id,
                    'session_id': session_id,
                    'timestamp': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    'language': target_lang,
                    'input_text': user_text or '[ảnh camera]',
                    'intent_tier': res.get('intent_tier'),
                    'intent': res.get('intent'),
                    'meta_action': res.get('meta_action'),
                    'latency_ms': elapsed_ms,
                    'status': res.get('status', 'SUCCESS'),
                    'modality': 'vision'
                })
            except Exception:
                pass

            if (
                res.get('text')
                and not os.environ.get('LUMI_DISABLE_PREWARM')
                and not os.environ.get('PYTEST_CURRENT_TEST')
            ):
                try:
                    v_sents = split_sentences_for_streaming(normalize_for_speech(res['text'], lang=target_lang))
                    v_first = (v_sents[0] if v_sents else res['text'])[:320]
                    threading.Thread(
                        target=get_audio_bytes,
                        args=(v_first, target_lang, res['gender'], res['style']),
                        kwargs={'prefer_fast': req_tts_fast, 'engine': req_engine},
                        daemon=True
                    ).start()
                except Exception:
                    pass

            return self._reply(200, res)

        # 2b. API Trắc lượng Thị giác Máy tính Chuyên sâu: /api/vision/telemetry
        if path == '/api/vision/telemetry':
            data = self._read_body_json(content_length)
            image = _safe_str(data.get('image') or data.get('image_data_url'))
            if not image.startswith('data:image/'):
                return self._reply(400, {
                    'success': False,
                    'error': 'Thiếu ảnh camera hợp lệ (data URL base64) trong trường "image"',
                    'error_code': StandardErrorCodes.E_INPUT_EMPTY
                })
            telemetry = EmbodiedReasoningAgent.get_deep_vision_telemetry(image)
            return self._reply(200, telemetry)

        # 3. API Nhận dạng giọng nói dự phòng (Audio Speech-to-Text Fallback): /api/stt
        if path == '/api/stt':
            raw_data = self.rfile.read(content_length) if content_length > 0 else b""
            if not raw_data:
                return self._reply(400, {
                    'success': False,
                    'error': 'Dữ liệu âm thanh trống',
                    'error_code': StandardErrorCodes.E_PARAM_MISSING
                })
            recognized_text = ""
            lang = 'vi'
            parsed_qs = parse_qs(parsed.query)
            if 'lang' in parsed_qs:
                lang = parsed_qs['lang'][0]
            is_live_stt = parsed_qs.get('live', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            is_music_playing = parsed_qs.get('music', ['0'])[0].strip().lower() in ('1', 'true', 'yes')
            stt_t0 = time.perf_counter()

            content_type_header = self.headers.get('Content-Type', '')
            if not content_type_header.startswith('application/json') and len(raw_data) < 400:
                return self._reply(400, {
                    'success': False,
                    'error': 'Dữ liệu âm thanh quá ngắn hoặc không hợp lệ (< 400 bytes)',
                    'error_code': StandardErrorCodes.E_PARAM_MISSING
                })
            if content_type_header.startswith('application/json'):
                try:
                    raw_str = raw_data.decode('utf-8', errors='replace')
                    payload = json.loads(raw_str)
                except Exception:
                    return self._reply(400, {
                        'success': False,
                        'error': 'JSON đầu vào không hợp lệ cho /api/stt',
                        'error_code': StandardErrorCodes.E_PARAM_MISSING
                    })
                if not isinstance(payload, dict):
                    return self._reply(400, {
                        'success': False,
                        'error': 'Payload JSON của /api/stt phải là Object',
                        'error_code': StandardErrorCodes.E_PARAM_MISSING
                    })
                recognized_text = _safe_str(payload.get('text'))
                lang = (_safe_str(payload.get('lang'), lang) or lang).lower()[:2]
                audio_b64 = payload.get('audio') or payload.get('audio_b64')
                if audio_b64 and not recognized_text:
                    if not isinstance(audio_b64, str):
                        return self._reply(400, {
                            'success': False,
                            'error': 'Trường audio base64 không hợp lệ',
                            'error_code': StandardErrorCodes.E_PARAM_MISSING
                        })
                    try:
                        audio_raw = base64.b64decode(audio_b64, validate=True)
                    except Exception:
                        return self._reply(400, {
                            'success': False,
                            'error': 'Chuỗi base64 âm thanh không hợp lệ',
                            'error_code': StandardErrorCodes.E_PARAM_MISSING
                        })
                    try:
                        recognized_text = recognize_speech_audio(audio_raw, lang=lang, check_music=is_music_playing)
                    except Exception as e:
                        print(f"[API STT Error] {e}")
            else:
                try:
                    # Dữ liệu âm thanh nhị phân trực tiếp (audio/wav, audio/webm, multipart)
                    recognized_text = recognize_speech_audio(raw_data, lang=lang, check_music=is_music_playing)
                except Exception as e:
                    print(f"[API STT Error] {e}")

            if is_live_stt:
                stt_ms = round((time.perf_counter() - stt_t0) * 1000, 1)
                print(f"[STT Live] bytes={len(raw_data)} lang={lang} music={int(is_music_playing)} ms={stt_ms} -> {recognized_text!r}", flush=True)

            if not recognized_text:
                if is_live_stt:
                    return self._reply(200, {
                        'success': True,
                        'status': 'NO_SPEECH',
                        'no_speech': True,
                        'recognized_text': '',
                        'text': '',
                        'message': 'Chưa phát hiện lời nói rõ ràng trong đoạn thu.'
                    })
                return self._reply(503, {
                    'success': False,
                    'status': 'UNAVAILABLE',
                    'recognized_text': '',
                    'text': '',
                    'error_code': StandardErrorCodes.E_STT_UNAVAILABLE,
                    'error': 'Backend STT chưa khả dụng hoặc không nhận diện được giọng nói (hãy cấu hình GOOGLE_SPEECH_API_KEY hoặc dùng Web Speech API trên trình duyệt).'
                })

            return self._reply(200, {
                'success': True,
                'status': 'SUCCESS',
                'recognized_text': recognized_text,
                'text': recognized_text,
                'duration_ms': round(content_length / 32, 2),
                'engine': 'lumi_neural_stt_backend',
                'message': 'Đã tiếp nhận và nhận dạng giọng nói thành công.'
            })

        # 5. API Chấm điểm và Phân tích Âm vị học Chuyên sâu: /api/pedagogy/assessment & /api/pronunciation/evaluate
        if path in ('/api/pedagogy/assessment', '/api/pronunciation/evaluate'):
            data = self._read_body_json(content_length)
            target_text = _safe_str(data.get('target_text') or data.get('reference_text'))
            spoken_text = _safe_str(data.get('spoken_text') or data.get('spoken_text_or_audio') or data.get('text'))
            lang = (_safe_str(data.get('lang') or data.get('language'), 'vi') or 'vi').lower()[:2]
            duration_ms = _safe_float(data.get('audio_duration_ms'), -1.0, lo=0.0, hi=600000.0) if data.get('audio_duration_ms') is not None else None
            if duration_ms is not None and duration_ms < 0:
                duration_ms = None

            if not target_text and not spoken_text:
                return self._reply(400, {
                    'success': False,
                    'error': 'Thiếu câu thoại mục tiêu hoặc câu phát âm của người học',
                    'error_code': StandardErrorCodes.E_PARAM_MISSING
                })

            res = PhoneticAssessmentEngine.assess(target_text or spoken_text, spoken_text, lang=lang, audio_duration_ms=duration_ms)
            LearnerProfileManager.record_assessment(res)
            try:
                # Enrich with academic WER/CER/Alignment metrics (never pollute prod DB during unrelated pytest runs)
                lab_res = CONVERSATION_ENGINE.pronunciation_lab.evaluate(
                    target_text or spoken_text,
                    spoken_text,
                    lang=lang,
                    duration_ms=duration_ms,
                    record=bool(getattr(CONVERSATION_ENGINE, "_isolated_signature_db", False)) or (not bool(os.environ.get("PYTEST_CURRENT_TEST"))),
                )
                if lab_res.get("success"):
                    res["wer"] = lab_res["wer"]
                    res["wer_pct"] = lab_res["wer_pct"]
                    res["cer"] = lab_res["cer"]
                    res["cer_pct"] = lab_res["cer_pct"]
                    res["grade"] = lab_res["grade"]
                    res["alignment"] = lab_res["alignment"]
                    res["phonetic_tips"] = lab_res["phonetic_tips"]
                    res["fluency_wpm"] = lab_res["fluency_wpm"]
            except Exception:
                pass
            res['accuracy_score'] = res.get('score', res.get('overall_score', 0))
            return self._reply(200, res)

        # 5.1. API Đặt lại Hồ sơ năng lực: /api/pedagogy/profile/reset
        if path == '/api/pedagogy/profile/reset':
            LearnerProfileManager.reset_profile()
            return self._reply(200, {
                'success': True,
                'message': 'Đã đặt lại dữ liệu hồ sơ năng lực thành công.'
            })

        # 5.2. API Dừng khẩn cấp (Công khai ưu tiên khẩn cấp) & Mở khóa an toàn (Bắt buộc Token):
        if path == '/api/robot/estop':
            data = self._read_body_json(content_length)
            reason = str(data.get('reason') or 'Kích hoạt dừng khẩn cấp từ giao diện').strip()
            GLOBAL_ROBOT_ARBITER.trigger_emergency_stop()
            SECURITY_GUARD.increment_usage("estop_events", 1)
            estop_evt_id = f"estop_{int(time.time()*1000)}"
            OUTBOX_SYNC.enqueue_event(
                estop_evt_id,
                "ESTOP_EVENT",
                {"action": "TRIGGER", "source": str(data.get('source') or 'web_ui'), "reason": reason},
            )
            with STATE_LOCK:
                if ACTIVE_NAV_TOUR['status'] in ('NAVIGATING', 'DISPATCHED_ROS2', 'QUEUED_NO_ROS2_BRIDGE'):
                    ACTIVE_NAV_TOUR['status'] = 'E_STOPPED'
                    ACTIVE_NAV_TOUR['message'] = 'Đã dừng khẩn cấp hành trình do E-Stop'
            publish_rosbridge_async("/lumi/cmd/estop", "std_msgs/msg/Bool", {"data": True})
            if ROS2_HW_CLIENT.connected:
                ROS2_HW_CLIENT.publish_estop(True)
            TELEMETRY_HUB.record_activity(
                category="safety",
                message=f"KÍCH HOẠT E-STOP KHẨN CẤP: {reason}",
                status="danger",
                meta={"estop_locked": True},
            )
            try:
                TELEMETRY_HUB.publish("system", collect_system_stats())
            except Exception:
                pass
            if bool(getattr(CONVERSATION_ENGINE, '_isolated_signature_db', False)) or (not bool(os.environ.get('PYTEST_CURRENT_TEST'))):
                try:
                    CONVERSATION_ENGINE.flight_recorder.record(
                        'safety', 'ESTOP_TRIGGER',
                        {'source': str(data.get('source') or 'web_ui'), 'reason': reason[:160]},
                        severity='CRITICAL',
                    )
                except Exception:
                    pass
            return self._reply(200, {
                'success': True,
                'estop_locked': True,
                'status': GLOBAL_ROBOT_ARBITER.get_status(),
                'message': 'KHÓA DỪNG KHẨN CẤP E-STOP ĐÃ KÍCH HOẠT',
                'escalation': build_estop_escalation_notice(data.get('lang', 'vi'), estop_evt_id),
            })

        if path == '/api/robot/estop/unlock':
            if not self._require_admin_token():
                return
            data = self._read_body_json(content_length)
            if data.get('confirm_hardware_clear') is False:
                return self._reply(409, {
                    'success': False,
                    'error': {'code': 'E_HW_ESTOP_ACTIVE', 'message': 'Cần xoay nhả nút nấm E-Stop vật lý trước khi mở khóa.'},
                })
            GLOBAL_ROBOT_ARBITER.release_emergency_stop()
            publish_rosbridge_async("/lumi/cmd/estop", "std_msgs/msg/Bool", {"data": False})
            if ROS2_HW_CLIENT.connected:
                ROS2_HW_CLIENT.publish_estop(False)
            TELEMETRY_HUB.record_activity(
                category="safety",
                message="Đã mở khóa an toàn E-Stop thành công",
                status="success",
                meta={"estop_locked": False},
            )
            try:
                TELEMETRY_HUB.publish("system", collect_system_stats())
            except Exception:
                pass
            OUTBOX_SYNC.enqueue_event(
                f"estop_unlock_{int(time.time()*1000)}",
                "ESTOP_EVENT",
                {"action": "UNLOCK", "confirm_hardware_clear": True},
            )
            return self._reply(200, {
                'success': True,
                'estop_locked': False,
                'status': GLOBAL_ROBOT_ARBITER.get_status(),
                'message': 'Đã mở khóa an toàn E-Stop thành công.',
            })

        # 6. API Kịch bản Cử chỉ & Vũ đạo Thân hình học: /api/robot/choreography
        if path == '/api/robot/choreography':
            if not self._is_authorized():
                return self._reply(401, {'success': False, 'error': 'Yêu cầu quyền xác thực X-Robot-Token'})
            data = self._read_body_json(content_length)
            action = data.get('action', 'BOW_GREETING')
            seq = RobotChoreographyEngine.generate_sequence(action)
            return self._reply(200, seq)

        # 7. API Cấu hình Bộ điều phối Vận hành Arbiter: /api/robot/arbiter
        if path == '/api/robot/arbiter':
            data = self._read_body_json(content_length)
            # Khóa E-Stop khẩn cấp luôn cho phép thực thi ngay lập tức vì an toàn phần cứng
            if data.get('estop'):
                GLOBAL_ROBOT_ARBITER.trigger_emergency_stop()
                return self._reply(200, {
                    'success': True,
                    'status': GLOBAL_ROBOT_ARBITER.get_status(),
                    'message': 'Đã kích hoạt phanh dừng khẩn cấp E-Stop tức thì'
                })
            # Các lệnh đổi chế độ hoặc thay đổi tham số điều khiển đòi hỏi xác thực
            if not self._is_authorized():
                return self._reply(401, {'success': False, 'error': 'Yêu cầu quyền xác thực X-Robot-Token'})
            if 'autonomous_enabled' in data:
                GLOBAL_ROBOT_ARBITER.set_mode(bool(data['autonomous_enabled']))
            if 'estop' in data and not data['estop']:
                GLOBAL_ROBOT_ARBITER.release_emergency_stop()
            GLOBAL_ROBOT_ARBITER.update_params(data)
            return self._reply(200, {
                'success': True,
                'status': GLOBAL_ROBOT_ARBITER.get_status(),
                'message': 'Đã cập nhật thông số điều phối thành công'
            })

        # 8. API Kích hoạt Dẫn đường Khuôn viên (Trung thực 100%, không bịa tiến độ theo đồng hồ): /api/robot/nav_goal
        if path == '/api/robot/nav_goal':
            if not self._require_admin_token():
                return
            if GLOBAL_ROBOT_ARBITER.estop_triggered:
                return self._reply(409, {'success': False, 'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Không thể dẫn đường khi E-Stop đang khóa'}})
            bat = RUNTIME_SUPERVISOR.get_battery_policy()
            if not bat.get('nav_allowed', True):
                return self._reply(409, {'success': False, 'error': {'code': 'E_LOW_BATTERY', 'message': f"Pin yếu ({bat.get('pct')}%) — tạm ngắt dẫn đường xa"}})

            data = self._read_body_json(content_length)
            dest_id = data.get('destination_id') or data.get('id') or 'library'
            dest = None
            for d in NAV_DESTINATIONS:
                if d['id'] == dest_id or dest_id in d.get('aliases', []) or d.get('kb_key') == dest_id:
                    dest = d
                    break
            if not dest:
                dest = NAV_DESTINATIONS[0]

            try:
                tx = float(data.get('x', dest['x']))
                ty = float(data.get('y', dest['y']))
                yaw = float(data.get('yaw', 0.0))
                if not (math.isfinite(tx) and math.isfinite(ty) and math.isfinite(yaw)):
                    raise ValueError("Non-finite coordinate")
            except (ValueError, TypeError):
                return self._reply(400, {'success': False, 'error': 'Tọa độ x/y không hợp lệ', 'error_code': StandardErrorCodes.E_PARAM_MISSING})
            dest_name = str(data.get('name', dest['name']))
            goal_id = _safe_str(data.get('goal_id')) or f"goal_{int(time.time()*1000)}_{os.urandom(2).hex()}"
            dest_payload = {"id": dest['id'], "goal_id": goal_id, "name": dest_name, "x": tx, "y": ty, "yaw": yaw}

            # Thử gửi trực tiếp sang ROS 2 rosbridge (:9090) với advertise + publish chuẩn RFC 6455
            ros_host = os.environ.get('ROS2_BRIDGE_HOST', '127.0.0.1')
            ros_port = int(os.environ.get('ROS2_BRIDGE_PORT', '9090'))
            ros_dispatched = publish_rosbridge(
                "/robot/nav_goal",
                "std_msgs/msg/String",
                {"data": json.dumps(dest_payload)},
            )
            if ROS2_HW_CLIENT.connected:
                hw_nav_ok = ROS2_HW_CLIENT.publish_nav2_goal(tx, ty, yaw, goal_id=goal_id)
                ros_dispatched = ros_dispatched or hw_nav_ok

            with STATE_LOCK:
                ACTIVE_NAV_TOUR['destination_id'] = dest['id']
                ACTIVE_NAV_TOUR['goal_id'] = goal_id
                ACTIVE_NAV_TOUR['destination_name'] = dest_name
                ACTIVE_NAV_TOUR['ros2_connected'] = ros_dispatched
                ACTIVE_NAV_TOUR['status'] = 'DISPATCHED_ROS2' if ros_dispatched else 'QUEUED_NO_ROS2_BRIDGE'
                ACTIVE_NAV_TOUR['target_x'] = tx
                ACTIVE_NAV_TOUR['target_y'] = ty
                ACTIVE_NAV_TOUR['progress'] = 0
                ACTIVE_NAV_TOUR['started_at'] = time.time()
                ACTIVE_NAV_TOUR['message'] = (
                    f"Đã gửi tọa độ dẫn đường tới ROS 2: {dest_name}"
                    if ros_dispatched
                    else f"Đã ghi nhận mục tiêu {dest_name} (chưa kết nối ROS 2 Bridge {ros_host}:{ros_port})"
                )
                tour_snapshot = dict(ACTIVE_NAV_TOUR)

            return self._reply(200, {
                'success': True,
                'ros2_connected': ros_dispatched,
                'dispatch_status': tour_snapshot['status'],
                'goal_id': goal_id,
                'destination': dest_payload,
                'active_tour': tour_snapshot
            })

        # 8b. API Hủy hành trình dẫn đường: /api/robot/nav_cancel
        if path == '/api/robot/nav_cancel':
            if not self._require_admin_token():
                return
            data = self._read_body_json(content_length) if content_length > 0 else {}
            req_gid = _safe_str(data.get('goal_id'))
            with STATE_LOCK:
                cur_gid = str(ACTIVE_NAV_TOUR.get('goal_id') or '')
                if req_gid and cur_gid and req_gid != cur_gid:
                    return self._reply(409, {'success': False, 'error': {'code': 'E_GOAL_MISMATCH', 'message': 'goal_id không khớp với hành trình đang hoạt động'}})
            publish_rosbridge_async("/robot/nav_goal", "std_msgs/msg/String", {"data": json.dumps({"cancel": True, "goal_id": req_gid or cur_gid})})
            with STATE_LOCK:
                ACTIVE_NAV_TOUR['destination_id'] = None
                ACTIVE_NAV_TOUR['goal_id'] = None
                ACTIVE_NAV_TOUR['destination_name'] = None
                ACTIVE_NAV_TOUR['status'] = 'IDLE'
                ACTIVE_NAV_TOUR['progress'] = 0
                ACTIVE_NAV_TOUR['started_at'] = None
                ACTIVE_NAV_TOUR['message'] = 'Đã hủy hành trình dẫn đường'
                tour_snapshot = dict(ACTIVE_NAV_TOUR)
            return self._reply(200, {'success': True, 'active_tour': tour_snapshot})

        # 8c. API Khởi chạy cửa sổ 3D thuần Gazebo Fortress + Foxglove: /api/robot/sim3d/launch
        if path == '/api/robot/sim3d/launch':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length) if content_length > 0 else {}
            engine = 'gazebo'
            req_world = str(data.get('world') or '').strip().lower()
            world = normalize_world_id(req_world or read_configured_scene_world())
            res_launch = launch_sim3d_window(engine=engine, world=world)
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Khởi chạy Gazebo Fortress 3D ({res_launch.get('world_name', world)})",
                status="success" if res_launch.get("started") or res_launch.get("already_running") else "warn",
                meta={"engine": engine, "world": world},
            )
            return self._reply(200, {'success': True, **res_launch})

        # 8c2. API Chuyển đổi thế giới 3D (10 phong cảnh Sáng/Tối + Di sản VN + HPC): /api/robot/sim3d/world
        if path == '/api/robot/sim3d/world':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length) if content_length > 0 else {}
            req_world = str(data.get('world') or '').strip().lower()
            world = normalize_world_id(req_world or read_configured_scene_world())
            relaunch = bool(data.get('relaunch', False))
            res_world = switch_sim3d_world(world=world, relaunch=relaunch)
            TELEMETRY_HUB.publish("sim3d", _build_sim3d_payload(override_world=res_world.get("world", world)))
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=res_world.get("message", f"Chuyển bản đồ 3D sang {world}"),
                status="success" if res_world.get("dispatched") else "warn",
                meta={"world": res_world.get("world", world)},
            )
            return self._reply(200, res_world)

        # 8c3. API Khởi chạy Tour hướng dẫn viên toàn khuôn viên: /api/robot/nav_tour
        if path == '/api/robot/nav_tour':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length) if content_length > 0 else {}
            req_world = str(data.get('world') or '').strip().lower()
            world = normalize_world_id(req_world or os.environ.get('LUMI_GAZEBO_WORLD') or read_configured_scene_world())
            res_tour = start_guided_tour(world=world)
            if res_tour.get('blocked_estop'):
                return self._reply(409, {'success': False, 'error': {'code': 'E_ESTOP_LOCKED', 'message': res_tour['message']}})
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Khởi chạy Guided Tour ({world}, {len(res_tour.get('stations', []))} điểm dừng)",
                status="success" if res_tour.get("dispatched") else "warn",
                meta={"world": world},
            )
            return self._reply(200, res_tour)

        # 8d-pre. API Hiệu chuẩn ngưỡng an toàn cảm biến LiDAR (localhost/admin): /api/sensors/arbiter
        if path == '/api/sensors/arbiter':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            params = {}
            if 'safe_distance' in data:
                try:
                    params['safe_distance'] = max(0.35, min(1.50, float(data['safe_distance'])))
                except (TypeError, ValueError):
                    pass
            if 'stop_distance' in data:
                try:
                    params['stop_distance'] = max(0.20, min(0.95, float(data['stop_distance'])))
                except (TypeError, ValueError):
                    pass
            if params:
                GLOBAL_ROBOT_ARBITER.update_params(params)
            if 'autonomous_enabled' in data:
                GLOBAL_ROBOT_ARBITER.set_mode(bool(data['autonomous_enabled']))
            st = GLOBAL_ROBOT_ARBITER.get_status()
            TELEMETRY_HUB.record_activity(
                category="sensors",
                message=f"Hiệu chuẩn ngưỡng LiDAR (cảnh báo {st.get('safe_distance')}m, dừng {st.get('stop_distance')}m)",
                status="success",
                meta={"safe_distance": st.get("safe_distance"), "stop_distance": st.get("stop_distance")},
            )
            return self._reply(200, {'success': True, 'status': st})

        # 8d. API Điều khiển di chuyển / dẫn đường trực tiếp Gazebo Fortress 3D: /api/robot/move
        if path == '/api/robot/move':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            if GLOBAL_ROBOT_ARBITER.estop_triggered:
                return self._reply(409, {'success': False, 'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Không thể di chuyển khi E-Stop đang khóa'}})
            data = self._read_body_json(content_length)
            action = str(data.get('action') or '').strip().lower()
            if action == 'nav_goal':
                dest_id = str(data.get('id') or data.get('destination_id') or '').strip()
                dest_name = str(data.get('name') or dest_id or 'Mục tiêu HPC').strip()
                dest_payload = {
                    "id": dest_id or "custom",
                    "name": dest_name,
                    "x": _safe_float(data.get('x'), 2.0, lo=-500.0, hi=500.0),
                    "y": _safe_float(data.get('y'), 2.0, lo=-500.0, hi=500.0),
                    "yaw": _safe_float(data.get('yaw'), 0.0, lo=-6.2832, hi=6.2832),
                }
                ok = publish_rosbridge("/robot/nav_goal", "std_msgs/msg/String", {"data": json.dumps(dest_payload)})
                hw_ok = ROS2_HW_CLIENT.publish_nav2_goal(dest_payload["x"], dest_payload["y"], dest_payload["yaw"]) if ROS2_HW_CLIENT.connected else False
                ok = ok or hw_ok
                with STATE_LOCK:
                    ACTIVE_NAV_TOUR.update({
                        "destination_id": dest_payload["id"],
                        "destination_name": dest_name,
                        "ros2_connected": ok,
                        "status": "DISPATCHED_ROS2" if ok else "QUEUED_NO_ROS2_BRIDGE",
                        "target_x": dest_payload["x"],
                        "target_y": dest_payload["y"],
                        "progress": 0,
                        "started_at": time.time(),
                        "message": f"Đang dẫn đường ROS 2 tới: {dest_name}" if ok else "Chưa kết nối Gazebo 3D hoặc Phần cứng ROS 2 thật (:9090).",
                    })
                return self._reply(200, {'success': True, 'dispatched': ok, 'dispatched_real_ros2': hw_ok, 'destination': dest_payload, 'active_tour': get_nav_tour_snapshot()})

            if action not in ('forward', 'backward', 'left', 'right', 'turn_around', 'return_home', 'pattern_square', 'spin_360', 'stop', 'auto_patrol'):
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_ACTION', 'message': 'Hành động di chuyển không hợp lệ'}})
            dur = _safe_float(data.get('duration_s'), 2.8, lo=0.1, hi=60.0)
            cmd_payload = {"action": action, "duration_s": dur}
            if data.get('distance_m') is not None:
                cmd_payload["distance_m"] = _safe_float(data.get('distance_m'), 1.0, lo=0.05, hi=50.0)
            ok = publish_rosbridge("/lumi/cmd/move", "std_msgs/msg/String", {"data": json.dumps(cmd_payload)})
            hw_ok = False
            if ROS2_HW_CLIENT.connected:
                _vel_map = {
                    'forward': (0.18, 0.0),
                    'backward': (-0.15, 0.0),
                    'left': (0.0, 0.55),
                    'right': (0.0, -0.55),
                    'stop': (0.0, 0.0),
                }
                if action in _vel_map:
                    vx_hw, wz_hw = _vel_map[action]
                    hw_ok = ROS2_HW_CLIENT.publish_cmd_vel(vx_hw, wz_hw, duration_s=0.0 if action == 'stop' else min(dur, 4.0))
                else:
                    hw_ok = ROS2_HW_CLIENT.publish("/lumi/cmd/move", "std_msgs/msg/String", {"data": json.dumps(cmd_payload)})
            ok = ok or hw_ok
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Lệnh điều khiển Robot ROS 2: {action}",
                status="success" if ok else "warn",
                meta={"action": action, "dispatched": ok, "dispatched_real_ros2": hw_ok},
            )
            return self._reply(200, {
                'success': True,
                'dispatched': ok,
                'dispatched_real_ros2': hw_ok,
                'action': action,
                'message': f"Đã gửi lệnh '{action}' tới Robot ROS 2." if ok else "Chưa kết nối Gazebo 3D hoặc Phần cứng ROS 2 thật (:9090).",
            })

        # 8d-hw. API Kết nối & Điều khiển Trực tiếp Phần cứng Robot ROS 2 thật (v14.0): /api/ros2/hardware/*
        if path == '/api/ros2/hardware/connect':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            host = _safe_str(data.get('host'), '127.0.0.1') or '127.0.0.1'
            port = _safe_int(data.get('port'), 9090, lo=1, hi=65535)
            timeout_s = _safe_float(data.get('timeout_s'), 2.5, lo=0.3, hi=10.0)
            st = ROS2_HW_CLIENT.connect(host=host, port=port, timeout_s=timeout_s)
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Kết nối ROS 2 thật ({host}:{port}): {'THÀNH CÔNG' if st.get('connected') else 'THẤT BẠI'}",
                status="success" if st.get("connected") else "warn",
                meta={"host": host, "port": port, "connected": st.get("connected")},
            )
            if st.get("connected") and (bool(getattr(CONVERSATION_ENGINE, '_isolated_signature_db', False)) or (not bool(os.environ.get('PYTEST_CURRENT_TEST')))):
                try:
                    CONVERSATION_ENGINE.flight_recorder.record('robotics', 'ROS2_HW_CONNECT', {'host': host, 'port': port}, severity='INFO')
                except Exception:
                    pass
            return self._reply(200, {
                'success': bool(st.get('connected')),
                'estop_triggered': GLOBAL_ROBOT_ARBITER.estop_triggered,
                **st,
            })

        if path == '/api/ros2/hardware/disconnect':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            st = ROS2_HW_CLIENT.disconnect(send_stop=True)
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message="Đã ngắt kết nối Phần cứng Robot ROS 2 thật (đã gửi phanh 0 m/s)",
                status="info",
            )
            return self._reply(200, {'success': True, 'estop_triggered': GLOBAL_ROBOT_ARBITER.estop_triggered, **st})

        if path == '/api/ros2/hardware/cmd_vel':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            if GLOBAL_ROBOT_ARBITER.estop_triggered:
                return self._reply(409, {'success': False, 'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Không thể gửi /cmd_vel khi E-Stop đang khóa'}})
            data = self._read_body_json(content_length)
            try:
                vx = float(data.get('linear_x', data.get('vx', 0.0)))
                wz = float(data.get('angular_z', data.get('wz', 0.0)))
                dur = float(data.get('duration_s', 0.8))
                if not (math.isfinite(vx) and math.isfinite(wz) and math.isfinite(dur)):
                    raise ValueError("Non-finite velocity")
            except (TypeError, ValueError):
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Tham số linear_x / angular_z / duration_s không hợp lệ'}})
            ok = ROS2_HW_CLIENT.publish_cmd_vel(vx, wz, duration_s=max(0.0, min(15.0, dur)))
            return self._reply(200, {
                'success': ok,
                'dispatched': ok,
                'linear_x': round(max(-0.22, min(0.22, vx)), 3),
                'angular_z': round(max(-1.80, min(1.80, wz)), 3),
                'duration_s': round(max(0.0, min(15.0, dur)), 2),
                'connected': ROS2_HW_CLIENT.connected,
                'message': 'Đã phát /cmd_vel (geometry_msgs/msg/Twist) tới Robot ROS 2 thật.' if ok else 'Chưa kết nối Robot ROS 2 thật.',
            })

        if path == '/api/ros2/hardware/servo':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            try:
                pan = float(data.get('pan', 90.0))
                tilt = float(data.get('tilt', 90.0))
                if not (math.isfinite(pan) and math.isfinite(tilt)):
                    raise ValueError("Non-finite servo")
            except (TypeError, ValueError):
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Góc servo pan/tilt không hợp lệ'}})
            ok = ROS2_HW_CLIENT.publish_servo(pan, tilt)
            return self._reply(200, {
                'success': ok,
                'dispatched': ok,
                'pan': round(max(15.0, min(165.0, pan)), 1),
                'tilt': round(max(30.0, min(120.0, tilt)), 1),
                'connected': ROS2_HW_CLIENT.connected,
            })

        if path == '/api/ros2/hardware/nav2_goal':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            if GLOBAL_ROBOT_ARBITER.estop_triggered:
                return self._reply(409, {'success': False, 'error': {'code': 'E_ESTOP_LOCKED', 'message': 'Không thể gửi Nav2 /goal_pose khi E-Stop đang khóa'}})
            data = self._read_body_json(content_length)
            try:
                gx = float(data.get('x', 0.0))
                gy = float(data.get('y', 0.0))
                gyaw = float(data.get('yaw', 0.0))
                if not (math.isfinite(gx) and math.isfinite(gy) and math.isfinite(gyaw)):
                    raise ValueError("Non-finite pose")
            except (TypeError, ValueError):
                return self._reply(400, {'success': False, 'error': {'code': 'E_PARAM_MISSING', 'message': 'Tọa độ Nav2 x/y/yaw không hợp lệ'}})
            frame_id = _safe_str(data.get('frame_id'), 'map') or 'map'
            ok = ROS2_HW_CLIENT.publish_nav2_goal(gx, gy, gyaw, frame_id=frame_id)
            return self._reply(200, {
                'success': ok,
                'dispatched': ok,
                'goal': {'x': round(gx, 3), 'y': round(gy, 3), 'yaw': round(gyaw, 3), 'frame_id': frame_id},
                'connected': ROS2_HW_CLIENT.connected,
            })

        # 8d. API Đổi biểu cảm khuôn mặt 3D trực tiếp (18 biểu cảm): /api/robot/expression
        if path == '/api/robot/expression':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            expr = str(data.get('expression') or 'HAPPY').strip().upper()
            if expr not in EXPRESSION_BY_ID:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_EXPRESSION', 'message': f'Biểu cảm không hợp lệ: {expr}'}})
            dur = _safe_float(data.get('duration_s'), 7.5, lo=0.5, hi=120.0)
            ok = publish_rosbridge("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": expr, "duration_s": dur})})
            info = EXPRESSION_BY_ID[expr]
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Biểu cảm 3D: {info['name_vi']} ({expr})",
                status="success" if ok else "warn",
                meta={"expression": expr, "dispatched": ok},
            )
            return self._reply(200, {
                'success': True,
                'dispatched': ok,
                'expression': expr,
                'name_vi': info['name_vi'],
                'message': f"Đã kích hoạt biểu cảm 3D: {info['name_vi']}." if ok else "Chưa kết nối Gazebo 3D (:9090).",
            })

        # 8e. API Chuyển 8 Chế độ Tự chủ Thông minh: /api/robot/mode
        if path == '/api/robot/mode':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            mode_id = str(data.get('mode') or 'CONCIERGE_GREET').strip().upper()
            if mode_id not in SMART_MODE_BY_ID:
                return self._reply(400, {'success': False, 'error': {'code': 'E_INVALID_MODE', 'message': f'Chế độ không hợp lệ: {mode_id}'}})
            ok = publish_rosbridge("/lumi/cmd/mode", "std_msgs/msg/String", {"data": json.dumps({"mode": mode_id})})
            info = SMART_MODE_BY_ID[mode_id]
            TELEMETRY_HUB.record_activity(
                category="robotics",
                message=f"Chế độ tự chủ: {info['name_vi']} ({mode_id})",
                status="success" if ok else "warn",
                meta={"mode": mode_id, "dispatched": ok},
            )
            return self._reply(200, {
                'success': True,
                'dispatched': ok,
                'mode': mode_id,
                'name_vi': info['name_vi'],
                'message': f"Đã kích hoạt chế độ thông minh: {info['name_vi']}." if ok else "Chưa kết nối Gazebo 3D (:9090).",
            })

        # 8f. API Thực thi chức năng bất kỳ trong kho 1,204 năng lực: /api/robot/capabilities/execute
        if path == '/api/robot/capabilities/execute':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ cho phép từ localhost hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            cap_id = str(data.get('cap_id') or '').strip().upper()
            result = execute_robot_capability(cap_id, extra_params=data.get('params'), lang=str(data.get('lang') or 'vi'))
            return self._reply(200 if result.get('success') else 400, result)

        # 9. API Thị giác Bám khuôn mặt (Trung thực 100%, nội bộ/Token, KHÔNG sinh tọa độ sin/cos giả): /api/robot/face_tracker
        if path == '/api/robot/face_tracker':
            if not self._is_localhost_or_admin():
                return self._reply(401, {'success': False, 'error': {'code': 'E_UNAUTHORIZED', 'message': 'Chỉ chấp nhận từ 127.0.0.1 hoặc X-Robot-Token hợp lệ'}})
            data = self._read_body_json(content_length)
            with STATE_LOCK:
                if 'enabled' in data:
                    FACE_TRACKER_STATE['enabled'] = bool(data['enabled'])

                faces = data.get('faces')
                has_real_coords = isinstance(faces, list) and len(faces) > 0
                has_xy = ('face_x' in data and 'face_y' in data) or ('x' in data and 'y' in data)

                if has_real_coords:
                    primary = faces[0] if isinstance(faces[0], dict) else {}
                    rx = _safe_float(primary.get('x'), 320.0, lo=0.0, hi=4096.0)
                    ry = _safe_float(primary.get('y'), 240.0, lo=0.0, hi=4096.0)
                    err_x = max(-1.0, min(1.0, (rx - 320.0) / 320.0))
                    err_y = max(-1.0, min(1.0, (ry - 240.0) / 240.0))
                    FACE_TRACKER_STATE['pan'] = round(max(15.0, min(165.0, 90.0 - err_x * 35.0)), 1)
                    FACE_TRACKER_STATE['tilt'] = round(max(30.0, min(120.0, 85.0 - err_y * 22.0)), 1)
                    FACE_TRACKER_STATE['x'] = rx
                    FACE_TRACKER_STATE['y'] = ry
                    FACE_TRACKER_STATE['faces'] = faces[:5]
                    FACE_TRACKER_STATE['face_detected'] = True
                    FACE_TRACKER_STATE['measured'] = True
                    FACE_TRACKER_STATE['status'] = 'TRACKING_ACTIVE'
                elif has_xy:
                    raw_fx = data.get('face_x') if 'face_x' in data else data.get('x')
                    raw_fy = data.get('face_y') if 'face_y' in data else data.get('y')
                    fx = _safe_float(raw_fx, 0.0, lo=-1.0, hi=1.0)
                    fy = _safe_float(raw_fy, 0.0, lo=-1.0, hi=1.0)
                    FACE_TRACKER_STATE['pan'] = round(max(15.0, min(165.0, 90.0 - fx * 35.0)), 1)
                    FACE_TRACKER_STATE['tilt'] = round(max(30.0, min(120.0, 85.0 - fy * 22.0)), 1)
                    FACE_TRACKER_STATE['x'] = fx
                    FACE_TRACKER_STATE['y'] = fy
                    FACE_TRACKER_STATE['face_detected'] = True
                    FACE_TRACKER_STATE['measured'] = True
                    FACE_TRACKER_STATE['status'] = 'TRACKING_ACTIVE'
                elif FACE_TRACKER_STATE['enabled']:
                    FACE_TRACKER_STATE['x'] = None
                    FACE_TRACKER_STATE['y'] = None
                    FACE_TRACKER_STATE['faces'] = []
                    FACE_TRACKER_STATE['face_detected'] = False
                    FACE_TRACKER_STATE['measured'] = False
                    FACE_TRACKER_STATE['status'] = 'AWAITING_CAMERA_DETECTION'
                else:
                    FACE_TRACKER_STATE['pan'] = 90.0
                    FACE_TRACKER_STATE['tilt'] = 85.0
                    FACE_TRACKER_STATE['x'] = None
                    FACE_TRACKER_STATE['y'] = None
                    FACE_TRACKER_STATE['faces'] = []
                    FACE_TRACKER_STATE['face_detected'] = False
                    FACE_TRACKER_STATE['measured'] = False
                    FACE_TRACKER_STATE['status'] = 'STANDBY'

                if 'pan' in data:
                    FACE_TRACKER_STATE['pan'] = _safe_float(data['pan'], FACE_TRACKER_STATE['pan'], lo=15.0, hi=165.0)
                if 'tilt' in data:
                    FACE_TRACKER_STATE['tilt'] = _safe_float(data['tilt'], FACE_TRACKER_STATE['tilt'], lo=30.0, hi=120.0)
                tracker_snap = dict(FACE_TRACKER_STATE)

            return self._reply(200, {
                'success': True,
                'tracker': tracker_snap
            })

        self._reply(404, {'error': 'Chưa hỗ trợ endpoint này'})


class DualStackServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6
    daemon_threads = True
    allow_reuse_address = True
    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except Exception:
            pass
        super().server_bind()


ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.allow_reuse_address = True


def _disable_windows_console_quick_edit():
    """Tắt QuickEdit Mode trên Windows CMD để click chuột vào cửa sổ không làm treo WriteConsole/HTTP."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        STD_INPUT_HANDLE = -10
        ENABLE_QUICK_EDIT_MODE = 0x0040
        ENABLE_EXTENDED_FLAGS = 0x0080
        h_in = kernel32.GetStdHandle(STD_INPUT_HANDLE)
        if not h_in or h_in == -1:
            return
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_in, ctypes.byref(mode)):
            new_mode = (mode.value & ~ENABLE_QUICK_EDIT_MODE) | ENABLE_EXTENDED_FLAGS
            kernel32.SetConsoleMode(h_in, new_mode)
    except Exception:
        pass


def run_server():
    _disable_windows_console_quick_edit()
    for _stream in (sys.stdout, sys.stderr):
        try:
            if _stream and hasattr(_stream, "reconfigure"):
                _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    os.makedirs(CFG, exist_ok=True)
    default_entry = "/dialogue_1on1.html?autonomous=1" if os.environ.get("LUMI_UI", "new").strip().lower() == "legacy" else "/lumi_studio.html?autonomous=1"
    print(f"=== Robot LUMI Autonomous OS Server v{LUMI_OS_VERSION} (LUMI-MASTER-SPEC-2026-V10.0) ===", flush=True)
    print(f"URL giao diện: http://127.0.0.1:{PORT}{default_entry}", flush=True)
    print(f"Thư mục gốc dự án: {ROOT}", flush=True)
    print(f"Thư mục cấu hình: {CFG}", flush=True)

    # Bind socket TRƯỚC để /api/healthz phản hồi tức thì (< 0.5s), không bị treo chờ POST/Prewarm
    bind_host = os.environ.get("LUMI_HOST", "127.0.0.1")
    try:
        if bind_host in ("0.0.0.0", "::"):
            try:
                httpd = DualStackServer(("::", PORT), Handler)
            except Exception:
                httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
        else:
            httpd = ThreadingHTTPServer((bind_host, PORT), Handler)
    except Exception as e:
        print(f"Không thể bind ({bind_host}:{PORT}): {e}, chuyển về 127.0.0.1", flush=True)
        httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)

    print(f"[+] Máy chủ HTTP + SSE đã mở cổng {PORT} (sẵn sàng tiếp nhận yêu cầu).", flush=True)

    def _bg_post_and_workers():
        try:
            post_report = RUNTIME_SUPERVISOR.run_post_diagnostics()
            failed_steps = [s.get("step") for s in post_report.get("steps", []) if not s.get("ok")]
            print(
                f"[POST] {post_report.get('passed', 0)}/{post_report.get('total', 10)} PASSED "
                f"(all_ok={post_report.get('all_ok')}, failed={failed_steps})",
                flush=True,
            )
        except Exception as exc:
            print(f"[POST] Cảnh báo khi chạy tự kiểm tra: {exc}", flush=True)

        try:
            OUTBOX_SYNC.start_background()
        except Exception as exc:
            print(f"[OUTBOX] Cảnh báo khi khởi chạy worker đồng bộ: {exc}", flush=True)

        try:
            REMINDER_MANAGER.start_background(poll_interval_s=1.0)
        except Exception as exc:
            print(f"[REMINDER] Cảnh báo khi khởi chạy bộ theo dõi hẹn giờ: {exc}", flush=True)
        try:
            TRAINING_ENGINE.start_background_worker(idle_interval_s=12.0)
        except Exception as exc:
            print(f"[TRAINING] Cảnh báo khi khởi chạy luồng huấn luyện ngầm: {exc}", flush=True)

        try:
            RUNTIME_SUPERVISOR.discover_capabilities(force_refresh=True)
        except Exception:
            pass

        try:
            threading.Thread(target=get_cached_weather, args=("hà nội", False), daemon=True, name="lumi-weather-warm").start()
        except Exception:
            pass

        if not os.environ.get("LUMI_DISABLE_PREWARM"):
            threading.Thread(target=EmbodiedReasoningAgent.prewarm_connections, daemon=True, name="lumi-llm-tls-warm").start()
            threading.Thread(target=prewarm_tts_connections, daemon=True, name="lumi-tts-tls-warm").start()
            threading.Thread(target=prewarm_tts_cache, daemon=True, name="lumi-tts-prewarm").start()
            try:
                from lumi_os.ai.offline_rag import sync_knowledge_docs as _auto_sync_rag
                threading.Thread(target=_auto_sync_rag, daemon=True, name="lumi-rag-sync").start()
            except Exception:
                pass
            threading.Thread(target=prewarm_stt_model, daemon=True, name="lumi-stt-warm").start()
            try:
                def _warm_rag_vectors():
                    try:
                        CONVERSATION_ENGINE.rag_engine.sync_vector_index(force=False)
                    except Exception:
                        pass
                threading.Thread(target=_warm_rag_vectors, daemon=True, name="lumi-rag-vector-warm").start()
            except Exception:
                pass

    threading.Thread(target=_bg_post_and_workers, daemon=True, name="lumi-post-boot").start()

    no_browser_flag = (
        "--no-browser" in sys.argv
        or str(os.environ.get("NO_BROWSER") or "").strip().lower() in ("1", "true", "yes")
        or str(os.environ.get("LUMI_NO_BROWSER") or "").strip().lower() in ("1", "true", "yes")
    )
    if not no_browser_flag:
        def _auto_open_ui():
            # Đợi 2.0s để nếu người dùng đã có sẵn tab Lumi đang mở (tự kết nối lại SSE/heartbeat), tuyệt đối không mở thêm tab trùng lặp!
            time.sleep(2.0)
            if TELEMETRY_HUB.active_client_count() > 0 or _LAST_BROWSER_CLIENT_SEEN_TS > 0.0:
                return
            lock_file = os.path.join(tempfile.gettempdir(), "lumi_ui_last_browser_open.lock")
            now = time.time()
            try:
                if os.path.exists(lock_file):
                    with open(lock_file, "r") as f:
                        last_t = float(f.read().strip() or "0")
                        if now - last_t < 25.0:
                            return
                with open(lock_file, "w") as f:
                    f.write(str(now))
            except Exception:
                pass
            default_entry = "/lumi_start.html" if os.environ.get("LUMI_UI", "new").strip().lower() == "legacy" else "/lumi_studio.html?autonomous=1"
            url = f"http://127.0.0.1:{PORT}{default_entry}"
            if os.environ.get("LUMI_BROWSER_MODE", "web").strip().lower() == "app":
                for candidate in (
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                ):
                    if os.path.isfile(candidate):
                        try:
                            subprocess.Popen([candidate, f"--app={url}"])
                            return
                        except Exception:
                            pass
            try:
                import webbrowser
                webbrowser.open_new_tab(url)
            except Exception:
                pass

        threading.Thread(target=_auto_open_ui, daemon=True).start()

    try:
        while True:
            try:
                httpd.serve_forever()
            except (KeyboardInterrupt, SystemExit):
                break
            except Exception as e:
                print(f"Server loop error: {e}", flush=True)
                time.sleep(1)
    finally:
        # Clean graceful shutdown (#65): flush WAL & stop background workers cleanly
        for fn in (
            ROS2_HW_CLIENT.disconnect,
            OUTBOX_SYNC.stop,
            REMINDER_MANAGER.stop_background,
            RUNTIME_SUPERVISOR.wal_checkpoint,
            httpd.server_close,
        ):
            try:
                fn()
            except Exception:
                pass


if __name__ == "__main__":
    run_server()
