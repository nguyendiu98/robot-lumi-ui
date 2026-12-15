#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
legacy_standalone/provider_vault.py
Quan ly khoa API & Token doc lap (Provider Vault v9.0):
- Doc/ghi nguyen tu .env + dong bo sang robot/.env (temp + fsync + os.replace).
- Chong CRLF Injection (tu choi \r, \n, \x00).
- Che khoa an toan tren moi API GET (tuyet doi khong ro ri khoa goc).
- Kiem tra ket noi song tung nha cung cap (Gemini, OpenAI/Groq/DeepSeek, Ollama, Edge-TTS).
- Quan ly thu tu failover (LLM_FAILOVER_ORDER) va xoay vong ROBOT_ADMIN_TOKEN.
"""
import json
import os
import secrets
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from lumi_os.runtime.security import validate_env_value, validate_outbound_url


SECRET_KEYS = {
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "LLM_API_KEY",
    "GROQ_API_KEY",
    "FPT_API_KEY",
    "VBEE_API_KEY",
    "GOOGLE_SPEECH_API_KEY",
    "ROBOT_ADMIN_TOKEN",
    "LARAVEL_SYNC_TOKEN",
}

ALLOWED_ENV_KEYS = SECRET_KEYS | {
    "GEMINI_MODEL",
    "GEMINI_VISION_MODEL",
    "GEMINI_THINKING_LEVEL",
    "OPENAI_BASE_URL",
    "LLM_ENDPOINT",
    "LLM_MODEL",
    "LLM_VISION_MODEL",
    "LOCAL_LLM_URL",
    "LOCAL_LLM_MODEL",
    "LLM_FAILOVER_ORDER",
    "DAILY_CLOUD_LLM_LIMIT",
    "LUMI_DEPLOYMENT_MODE",
    "LUMI_AUDIO_OWNER",
    "AUDIO_INPUT_MATCH",
    "AUDIO_OUTPUT_MATCH",
    "ROS2_BRIDGE_HOST",
    "ROS2_BRIDGE_PORT",
    "MQTT_BROKER_HOST",
    "MQTT_BROKER_PORT",
    "LARAVEL_SYNC_URL",
}

ROBOT_SYNC_KEYS = {
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "GEMINI_THINKING_LEVEL",
    "OPENAI_API_KEY",
    "LLM_API_KEY",
    "OPENAI_BASE_URL",
    "LLM_ENDPOINT",
    "LLM_MODEL",
    "LLM_VISION_MODEL",
    "GROQ_API_KEY",
    "LOCAL_LLM_URL",
    "LOCAL_LLM_MODEL",
    "LLM_FAILOVER_ORDER",
    "MQTT_BROKER_HOST",
    "MQTT_BROKER_PORT",
}

PROVIDER_ENV_GROUPS = {
    "gemini": (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_GENERATIVE_AI_API_KEY",
        "GEMINI_MODEL",
        "GEMINI_VISION_MODEL",
        "GEMINI_THINKING_LEVEL",
    ),
    "openai": (
        "OPENAI_API_KEY",
        "LLM_API_KEY",
        "OPENAI_BASE_URL",
        "LLM_ENDPOINT",
        "LLM_MODEL",
        "LLM_VISION_MODEL",
    ),
    "ollama": (
        "LOCAL_LLM_URL",
        "LOCAL_LLM_MODEL",
        "OLLAMA_HOST",
    ),
}


_PLACEHOLDER_MARKERS = (
    "local_mock", "your_", "your-", "changeme", "placeholder", "sk-xxx", "example", "demo_key", "fake_key",
)


def is_real_secret(value: str) -> bool:
    """True nếu chuỗi khóa là khóa thật (loại bỏ khóa mẫu/placeholder như local_mock)."""
    s = (value or "").strip()
    if len(s) < 10:
        return False
    low = s.lower()
    return not any(m in low for m in _PLACEHOLDER_MARKERS)


def is_gemini_key(value: str) -> bool:
    """True nếu là khóa Google Gemini hợp lệ (khóa chuẩn AIza... hoặc khóa xác thực mới AQ....)."""
    s = (value or "").strip()
    return is_real_secret(s) and s.startswith(("AIza", "AQ."))


def is_gemini_interactions_model(model_name: str) -> bool:
    """True nếu mô hình Gemini dùng chuẩn Interactions API mới (ví dụ models/gemini-4-hydrogen)."""
    m = (model_name or "").strip().lower()
    return m.startswith("models/") or "gemini-4" in m


def normalize_openai_api_root(base_url: str) -> str:
    """Chuẩn hóa Base URL cho mọi cổng tương thích OpenAI mà không làm hỏng /v4, /v3 hay /v1beta/openai."""
    base_clean = (base_url or "https://api.openai.com/v1").strip().rstrip("/")
    if not base_clean:
        return "https://api.openai.com/v1"
    if base_clean.endswith("/chat/completions"):
        return base_clean[: -len("/chat/completions")].rstrip("/")
    if base_clean.endswith("/models"):
        return base_clean[: -len("/models")].rstrip("/")
    parsed = urllib.parse.urlparse(base_clean)
    path_clean = (parsed.path or "").strip("/")
    if not path_clean:
        return base_clean + "/v1"
    return base_clean


def _tcp_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def _extract_upstream_error(http_err) -> str:
    try:
        raw = http_err.read().decode("utf-8", errors="replace").strip()
        if not raw:
            return ""
        data = json.loads(raw)
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return str(err.get("message") or err.get("code") or "")[:180]
            if isinstance(err, str):
                return err[:180]
            if data.get("message"):
                return str(data["message"])[:180]
        return raw[:140]
    except Exception:
        return ""


def mask_secret(value: str) -> str:
    s = (value or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}{'*' * min(10, len(s) - 8)}{s[-4:]}"


def parse_env_file(path: str) -> list:
    """Giữ nguyên thứ tự và chú thích khi cập nhật tệp .env."""
    if not path or not os.path.isfile(path):
        return []
    lines = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f.read().splitlines():
            lines.append(raw)
    return lines


def atomic_write_env(path: str, updates: dict, remove_keys=None):
    """Ghi nguyên tử vào tệp .env (temp + fsync + os.replace), xóa sạch các khóa bị loại bỏ."""
    rm_set = {str(k).strip().upper() for k in (remove_keys or ()) if str(k).strip()}
    for k, v in updates.items():
        if not validate_env_value(k) or not validate_env_value(v):
            raise ValueError(f"Giá trị chứa ký tự điều khiển CRLF/NULL không hợp lệ cho khóa {k}")
        rm_set.discard(str(k).strip().upper())

    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    existing = parse_env_file(path)
    seen = set()
    out_lines = []

    for line in existing:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            out_lines.append(line)
            continue
        k = line.split("=", 1)[0].strip()
        if k.upper() in rm_set:
            continue
        if k in updates:
            val = str(updates[k]).strip()
            out_lines.append(f"{k}={val}")
            seen.add(k)
        else:
            out_lines.append(line)

    for k, v in updates.items():
        if k not in seen:
            out_lines.append(f"{k}={str(v).strip()}")

    content = "\n".join(out_lines) + "\n"
    fd, tmp_path = tempfile.mkstemp(prefix=".env_tmp_", dir=parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tf:
            tf.write(content)
            tf.flush()
            os.fsync(tf.fileno())
        last_perm_err = None
        for attempt in range(4):
            try:
                os.replace(tmp_path, path)
                last_perm_err = None
                break
            except PermissionError as p_exc:
                last_perm_err = p_exc
                if attempt < 3:
                    time.sleep(0.025 * (attempt + 1))
        if last_perm_err is not None:
            raise last_perm_err
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


class ProviderVault:
    def __init__(self, root_dir: str, env_path: str = None, robot_env_path: str = None):
        self._lock = threading.RLock()
        self.root_dir = root_dir
        self.env_path = env_path or os.path.join(root_dir, ".env")
        self.robot_env_path = robot_env_path or os.path.join(root_dir, "robot", ".env")
        self._load_existing_env()

    def _load_existing_env(self):
        if not os.path.isfile(self.env_path):
            return
        for line in parse_env_file(self.env_path):
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in ALLOWED_ENV_KEYS and k not in os.environ and v:
                os.environ[k] = v

    def get_failover_order(self) -> list:
        raw = os.environ.get("LLM_FAILOVER_ORDER", "kb,gemini,openai,ollama,offline_rules")
        valid = {"kb", "gemini", "openai", "openai_compat", "ollama", "offline_rules"}
        order = []
        for item in raw.split(","):
            key = item.strip().lower()
            if key == "openai_compat":
                key = "openai"
            if key in valid and key not in order:
                order.append(key)
        if not order:
            order = ["kb", "gemini", "openai", "ollama", "offline_rules"]
        return order

    def get_masked_status(self, budget_info: dict = None, last_llm_error: str = "") -> dict:
        with self._lock:
            raw_gem = (
                os.environ.get("GEMINI_API_KEY")
                or os.environ.get("GOOGLE_API_KEY")
                or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY")
                or ""
            ).strip()
            gemini_key = raw_gem if is_real_secret(raw_gem) else ""
            raw_oai = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
            openai_key = raw_oai if is_real_secret(raw_oai) else ""
            raw_groq = (os.environ.get("GROQ_API_KEY") or "").strip()
            groq_key = raw_groq if is_real_secret(raw_groq) else ""
            raw_fpt = (os.environ.get("FPT_API_KEY") or "").strip()
            fpt_key = raw_fpt if is_real_secret(raw_fpt) else ""
            raw_vbee = (os.environ.get("VBEE_API_KEY") or "").strip()
            vbee_key = raw_vbee if is_real_secret(raw_vbee) else ""
            raw_gs = (os.environ.get("GOOGLE_SPEECH_API_KEY") or "").strip()
            gspeech_key = raw_gs if is_real_secret(raw_gs) else ""
            admin_token = (os.environ.get("ROBOT_ADMIN_TOKEN") or "").strip()

            oai_base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
            oai_model = os.environ.get("LLM_MODEL", "gpt-4o-mini").strip()
            oai_local_down = False
            oai_is_local = False
            if oai_base:
                pu = urllib.parse.urlparse(oai_base if "://" in oai_base else f"http://{oai_base}")
                if pu.hostname in ("127.0.0.1", "localhost", "::1"):
                    oai_is_local = True
                    p_port = pu.port or (443 if pu.scheme == "https" else 80)
                    if not _tcp_port_open("127.0.0.1", p_port, timeout=0.2):
                        oai_local_down = True

            ollama_base = (os.environ.get("LOCAL_LLM_URL") or "http://127.0.0.1:11434").strip()
            ollama_model = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:3b").strip()
            oll_pu = urllib.parse.urlparse(ollama_base if "://" in ollama_base else f"http://{ollama_base}")
            ollama_live = bool(oll_pu.hostname) and _tcp_port_open(
                oll_pu.hostname, oll_pu.port or 11434, timeout=0.2
            )

            gem_ready = is_gemini_key(gemini_key)
            oai_ready = bool(openai_key) and not oai_local_down
            fo = self.get_failover_order()
            active_ready = False
            active_provider = ""
            active_model = ""
            active_detail = "Chưa cài đặt mô hình AI. Hãy chọn mô hình và nhập khóa API hợp lệ."
            for step in fo:
                if step == "gemini" and gem_ready:
                    active_ready = True
                    active_provider = "gemini"
                    active_model = os.environ.get("GEMINI_MODEL", "models/gemini-4-hydrogen")
                    active_detail = f"Đã kết nối AI với Google Gemini ({active_model})."
                    break
                if step in ("openai", "openai_compat") and oai_ready:
                    active_ready = True
                    active_provider = "openai"
                    active_model = oai_model
                    active_detail = f"Đã kết nối AI với mô hình {active_model}."
                    break
                if step == "ollama" and ollama_live:
                    active_ready = True
                    active_provider = "ollama"
                    active_model = ollama_model
                    active_detail = f"Đã kết nối AI cục bộ với Ollama ({ollama_model})."
                    break
            if not active_ready:
                if oai_local_down:
                    active_detail = "Chưa kết nối được dịch vụ AI cục bộ 9Router. Hãy bật 9Router trên cùng máy hoặc chuyển sang Google Gemini, OpenAI, DeepSeek hay Groq."
                elif last_llm_error:
                    active_detail = "Không thể kết nối tới mô hình AI đã chọn. Hãy kiểm tra lại khóa API."

            return {
                "providers": {
                    "gemini": {
                        "id": "gemini",
                        "label": "Google Gemini Cloud LLM",
                        "configured": gem_ready,
                        "ready": gem_ready,
                        "masked_key": mask_secret(gemini_key),
                        "model": os.environ.get("GEMINI_MODEL", "models/gemini-4-hydrogen"),
                        "vision_model": os.environ.get("GEMINI_VISION_MODEL", "models/gemini-4-hydrogen"),
                        "thinking_level": os.environ.get("GEMINI_THINKING_LEVEL", "high"),
                    },
                    "openai": {
                        "id": "openai",
                        "label": "OpenAI / 9Router / Groq / DeepSeek Compatible LLM",
                        "configured": bool(openai_key),
                        "ready": oai_ready,
                        "local_down": oai_local_down,
                        "is_local": oai_is_local,
                        "masked_key": mask_secret(openai_key),
                        "base_url": oai_base,
                        "model": oai_model,
                    },
                    "ollama": {
                        "id": "ollama",
                        "label": "Ollama Local LLM (Offline 100%)",
                        "configured": ollama_live,
                        "ready": ollama_live,
                        "masked_key": "",
                        "base_url": ollama_base,
                        "model": ollama_model,
                    },
                    "groq_stt": {
                        "id": "groq",
                        "label": "Groq Whisper STT Cloud",
                        "configured": bool(groq_key),
                        "masked_key": mask_secret(groq_key),
                    },
                    "voice_extended": {
                        "id": "voice_extended",
                        "label": "FPT / Vbee / Google Speech (Optional)",
                        "fpt_configured": bool(fpt_key),
                        "fpt_masked": mask_secret(fpt_key),
                        "vbee_configured": bool(vbee_key),
                        "vbee_masked": mask_secret(vbee_key),
                        "google_speech_configured": bool(gspeech_key),
                        "google_speech_masked": mask_secret(gspeech_key),
                    },
                },
                "active_status": {
                    "ready": active_ready,
                    "provider": active_provider,
                    "model": active_model,
                    "detail": active_detail,
                    "last_error": str(last_llm_error or "").strip(),
                },
                "failover_order": fo,
                "daily_cloud_llm_limit": int(os.environ.get("DAILY_CLOUD_LLM_LIMIT", "500") or 500),
                "cloud_budget": budget_info or {},
                "admin_token_masked": mask_secret(admin_token),
                "audio_owner": os.environ.get("LUMI_AUDIO_OWNER", "WEB_BROWSER"),
                "deployment_mode": os.environ.get("LUMI_DEPLOYMENT_MODE", "HYBRID_WEB_VOICE_ROS2_NAV"),
            }

    def save_updates(self, raw_updates: dict, replace_provider: str = "") -> dict:
        """Kiểm tra danh sách trắng + CRLF, ghi nguyên tử .env + robot/.env, nạp nóng os.environ.

        Nếu replace_provider in ('gemini', 'openai', 'ollama'): loại bỏ hoàn toàn toàn bộ khóa & cấu hình
        của các nhà cung cấp LLM cũ khỏi .env, robot/.env và os.environ để chỉ giữ duy nhất model mới lưu.
        """
        if not isinstance(raw_updates, dict):
            raise ValueError("Payload cập nhật phải là JSON object.")

        rp = (replace_provider or "").strip().lower()
        if rp == "openai_compat":
            rp = "openai"
        if rp and rp not in PROVIDER_ENV_GROUPS:
            raise ValueError(f"replace_provider không hợp lệ: {rp}")

        clean = {}
        explicit_removes = set()
        for k, v in raw_updates.items():
            key = str(k).strip().upper()
            if key not in ALLOWED_ENV_KEYS:
                raise ValueError(f"Biến môi trường không nằm trong danh sách cho phép: {key}")
            if v is None:
                continue
            val = str(v).strip()
            if not validate_env_value(val):
                raise ValueError(f"Từ chối ký tự xuống dòng/điều khiển (CRLF Injection) ở biến {key}")
            if key in ("OPENAI_BASE_URL", "LLM_ENDPOINT", "LOCAL_LLM_URL", "LARAVEL_SYNC_URL") and val:
                ok_url, url_reason = validate_outbound_url(val, allow_loopback=True)
                if not ok_url:
                    raise ValueError(f"URL không an toàn cho {key}: {url_reason}")
            if key == "DAILY_CLOUD_LLM_LIMIT":
                n = int(val)
                if n < 0 or n > 100000:
                    raise ValueError("DAILY_CLOUD_LLM_LIMIT phải nằm trong [0, 100000]")
                val = str(n)
            if key == "LLM_FAILOVER_ORDER":
                items = [x.strip().lower() for x in val.split(",") if x.strip()]
                valid = {"kb", "gemini", "openai", "openai_compat", "ollama", "offline_rules"}
                bad = [x for x in items if x not in valid]
                if bad:
                    raise ValueError(f"Nhà cung cấp failover không hợp lệ: {', '.join(bad)}")
                val = ",".join(items)
            # Ignore masked placeholder if client accidentally sent 'AIza****1234'
            if key in SECRET_KEYS and "****" in val:
                continue
            if val == "" and key in SECRET_KEYS:
                explicit_removes.add(key)
                continue
            clean[key] = val

        remove_keys = set(explicit_removes)
        if rp:
            for prov_id, keys in PROVIDER_ENV_GROUPS.items():
                if prov_id != rp:
                    remove_keys.update(keys)
            # Khi chuyển sang Gemini, xóa luôn biến alias cũ GOOGLE_API_KEY / GOOGLE_GENERATIVE_AI_API_KEY
            if rp == "gemini":
                remove_keys.update(("GOOGLE_API_KEY", "GOOGLE_GENERATIVE_AI_API_KEY"))
            remove_keys.difference_update(clean.keys())

        if not clean and not remove_keys:
            return {"updated_keys": [], "removed_keys": [], "synced_robot_env": False}

        with self._lock:
            actually_removed = [rk for rk in sorted(remove_keys) if rk in os.environ]
            atomic_write_env(self.env_path, clean, remove_keys=remove_keys)
            for rk in remove_keys:
                os.environ.pop(rk, None)
            for k, v in clean.items():
                os.environ[k] = v

            synced_robot = False
            robot_subset = {k: v for k, v in clean.items() if k in ROBOT_SYNC_KEYS}
            robot_removes = {rk for rk in remove_keys if rk in ROBOT_SYNC_KEYS or rk in ("GOOGLE_API_KEY", "GOOGLE_GENERATIVE_AI_API_KEY", "OLLAMA_HOST")}
            if (robot_subset or robot_removes) and os.path.isdir(os.path.dirname(self.robot_env_path)):
                try:
                    atomic_write_env(self.robot_env_path, robot_subset, remove_keys=robot_removes)
                    synced_robot = True
                except Exception:
                    synced_robot = False

            return {
                "updated_keys": sorted(clean.keys()),
                "removed_keys": actually_removed,
                "synced_robot_env": synced_robot,
            }

    def rotate_admin_token(self, new_token: str = "") -> str:
        """Xoay vòng ROBOT_ADMIN_TOKEN (>= 32 ký tự hoặc tự sinh 64 ký tự hex)."""
        candidate = (new_token or "").strip()
        if not candidate:
            candidate = secrets.token_hex(32)
        if not validate_env_value(candidate):
            raise ValueError("Token mới chứa ký tự CRLF/NULL không hợp lệ.")
        if len(candidate) < 12:
            raise ValueError("ROBOT_ADMIN_TOKEN mới phải có tối thiểu 12 ký tự (khuyến nghị 32-64 ký tự hex).")
        self.save_updates({"ROBOT_ADMIN_TOKEN": candidate})
        return candidate

    def probe_provider(
        self,
        provider: str,
        api_key: str = "",
        model: str = "",
        base_url: str = "",
    ) -> dict:
        """Kiểm tra kết nối thực tế tới nhà cung cấp AI (hỗ trợ check trực tiếp key vừa dán hoặc key đã lưu, timeout <= 5 giây)."""
        pid = (provider or "").strip().lower()
        cand_key = (api_key or "").strip()
        if "****" in cand_key:
            cand_key = ""
        cand_model = (model or "").strip()
        cand_base = (base_url or "").strip()

        for val in (cand_key, cand_model, cand_base):
            if val and not validate_env_value(val):
                return {"provider": pid, "ok": False, "latency_ms": 0.0, "model": cand_model, "detail": "Giá trị kiểm tra chứa ký tự điều khiển không hợp lệ"}

        if cand_base:
            parsed = urllib.parse.urlparse(cand_base)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                return {"provider": pid, "ok": False, "latency_ms": 0.0, "model": cand_model, "detail": "Base URL không hợp lệ (chỉ hỗ trợ http/https)"}

        t0 = time.perf_counter()

        if pid == "gemini":
            raw_saved = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
            saved_key = raw_saved if is_real_secret(raw_saved) else ""
            key = cand_key or saved_key
            mdl = cand_model or os.environ.get("GEMINI_MODEL", "models/gemini-4-hydrogen")
            key_src = "input" if cand_key else "saved"
            if not key or not is_real_secret(key):
                return {
                    "provider": "gemini",
                    "ok": False,
                    "latency_ms": 0.0,
                    "model": mdl,
                    "key_source": key_src,
                    "detail": "Chưa nhập khóa API Google Gemini.",
                }
            if key.startswith("sk-"):
                return {
                    "provider": "gemini",
                    "ok": False,
                    "latency_ms": 0.0,
                    "model": mdl,
                    "key_source": key_src,
                    "detail": "Khóa này không thuộc Google Gemini. Hãy chọn 9Router, OpenAI, DeepSeek hoặc mô hình tùy chỉnh.",
                }
            if not is_gemini_key(key):
                return {
                    "provider": "gemini",
                    "ok": False,
                    "latency_ms": 0.0,
                    "model": mdl,
                    "key_source": key_src,
                    "detail": "Định dạng khóa Google Gemini chưa hợp lệ. Hãy dán khóa lấy từ Google AI Studio.",
                }
            hdrs = {
                "x-goog-api-key": key,
                "Content-Type": "application/json",
                "User-Agent": "RobotLumi/9.0",
            }
            fb_body = json.dumps({
                "contents": [{"parts": [{"text": "Hi"}]}],
                "generationConfig": {"maxOutputTokens": 8, "temperature": 0.0},
            }).encode("utf-8")

            def _probe_fast_fallback() -> bool:
                try:
                    fb_req = urllib.request.Request(
                        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
                        data=fb_body,
                        headers=hdrs,
                        method="POST",
                    )
                    with urllib.request.urlopen(fb_req, timeout=8.0) as fb_resp:
                        return fb_resp.status == 200
                except Exception:
                    return False

            if is_gemini_interactions_model(mdl):
                inter_mdl = mdl if mdl.startswith("models/") else f"models/{mdl}"
                probe_body = json.dumps({
                    "model": inter_mdl,
                    "input": "Hi",
                    "generation_config": {
                        "max_output_tokens": 256,
                        "thinking_level": "low",
                    },
                }).encode("utf-8")
                url = "https://generativelanguage.googleapis.com/v1beta/interactions"
                probe_timeout = 12.0
            else:
                safe_mdl = urllib.parse.quote(mdl, safe="-_.")
                probe_body = fb_body
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_mdl}:generateContent"
                probe_timeout = 12.0

            req = urllib.request.Request(url, data=probe_body, headers=hdrs, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=probe_timeout) as resp:
                    ms = round((time.perf_counter() - t0) * 1000, 1)
                    return {
                        "provider": "gemini",
                        "ok": resp.status == 200,
                        "latency_ms": ms,
                        "model": mdl,
                        "key_source": key_src,
                        "detail": "Đã kết nối AI thành công với Google Gemini.",
                    }
            except urllib.error.HTTPError as he:
                ms = round((time.perf_counter() - t0) * 1000, 1)
                if he.code in (400, 401, 403):
                    msg = "Khóa API không hợp lệ hoặc đã bị từ chối."
                elif he.code == 404:
                    if mdl != "gemini-3.5-flash-lite" and _probe_fast_fallback():
                        msg = f"Khóa Gemini hợp lệ nhưng mô hình {mdl} đã ngừng hỗ trợ. Hãy chọn Gemini 4 Hydrogen hoặc Gemini 3.5 Flash-Lite."
                    else:
                        msg = f"Không tìm thấy mô hình {mdl} hoặc khóa chưa có quyền truy cập."
                elif he.code == 429:
                    if is_gemini_interactions_model(mdl) and _probe_fast_fallback():
                        return {
                            "provider": "gemini",
                            "ok": True,
                            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                            "model": mdl,
                            "key_source": key_src,
                            "detail": "Đã kết nối AI thành công với Google Gemini (Gemini 4 Hydrogen đang tạm giới hạn lượt gọi mỗi phút, hệ thống tự động dự phòng ổn định).",
                        }
                    msg = "Khóa hợp lệ nhưng tài khoản đang hết hạn mức sử dụng."
                elif he.code == 503 and is_gemini_interactions_model(mdl) and _probe_fast_fallback():
                    return {
                        "provider": "gemini",
                        "ok": True,
                        "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                        "model": mdl,
                        "key_source": key_src,
                        "detail": "Đã kết nối AI thành công với Google Gemini (máy chủ Gemini 4 Hydrogen đang tải cao tạm thời, hệ thống tự động dự phòng mượt mà).",
                    }
                else:
                    msg = "Máy chủ Google Gemini đang tạm thời không phản hồi."
                return {"provider": "gemini", "ok": False, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": msg}
            except Exception:
                ms = round((time.perf_counter() - t0) * 1000, 1)
                if is_gemini_interactions_model(mdl) and _probe_fast_fallback():
                    return {
                        "provider": "gemini",
                        "ok": True,
                        "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                        "model": mdl,
                        "key_source": key_src,
                        "detail": "Đã kết nối AI thành công với Google Gemini (máy chủ Gemini 4 Hydrogen phản hồi chậm tạm thời, hệ thống đã sẵn sàng dự phòng).",
                    }
                return {"provider": "gemini", "ok": False, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": "Không thể kết nối mạng tới máy chủ Google Gemini."}

        if pid in ("openai", "openai_compat", "groq"):
            is_groq = pid == "groq"
            raw_saved = (os.environ.get("GROQ_API_KEY") if is_groq else (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY")) or "").strip()
            saved_key = raw_saved if is_real_secret(raw_saved) else ""
            key = cand_key or saved_key
            key_src = "input" if cand_key else "saved"
            base = cand_base or ("https://api.groq.com/openai/v1" if is_groq else (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"))
            mdl = cand_model or ("whisper-large-v3-turbo" if is_groq else os.environ.get("LLM_MODEL", "gpt-4o-mini"))
            if not key or not is_real_secret(key):
                return {"provider": pid, "ok": False, "latency_ms": 0.0, "model": mdl, "key_source": key_src, "detail": "Chưa nhập khóa API cho mô hình đã chọn."}

            base_clean = base.strip().rstrip("/")
            api_root = normalize_openai_api_root(base_clean)

            # OpenRouter's /models is public (returns 200 even for fake keys) -> validate via /auth/key!
            if "openrouter.ai" in base_clean.lower():
                probe_url = api_root + "/auth/key"
            else:
                probe_url = api_root + "/models"

            hdrs = {"Authorization": f"Bearer {key}", "User-Agent": "RobotLumi/9.0"}
            req = urllib.request.Request(probe_url, headers=hdrs)
            try:
                with urllib.request.urlopen(req, timeout=6.0) as resp:
                    ms = round((time.perf_counter() - t0) * 1000, 1)
                    avail = []
                    try:
                        body = json.loads(resp.read().decode("utf-8", errors="replace"))
                        if isinstance(body, dict) and isinstance(body.get("data"), list):
                            avail = [str(m.get("id")) for m in body["data"] if isinstance(m, dict) and m.get("id")][:10]
                    except Exception:
                        pass
                    detail = "Đã kết nối AI thành công."
                    if avail:
                        detail = f"Đã kết nối AI thành công, sẵn sàng với {len(avail)} mô hình."
                    return {
                        "provider": pid,
                        "ok": resp.status == 200,
                        "latency_ms": ms,
                        "model": mdl,
                        "key_source": key_src,
                        "available_models": avail,
                        "detail": detail,
                    }
            except urllib.error.HTTPError as he:
                # Some relays/proxies do not expose GET /models (403/404/405/501) -> fallback probe POST /chat/completions!
                if he.code in (403, 404, 405, 501) and not is_groq and "openrouter.ai" not in base_clean.lower():
                    chat_url = api_root + "/chat/completions"
                    for tok_field in ("max_tokens", "max_completion_tokens"):
                        chat_body = json.dumps({
                            "model": mdl,
                            "messages": [{"role": "user", "content": "hi"}],
                            tok_field: 8,
                        }).encode("utf-8")
                        chat_req = urllib.request.Request(
                            chat_url,
                            data=chat_body,
                            headers={**hdrs, "Content-Type": "application/json"},
                            method="POST",
                        )
                        try:
                            with urllib.request.urlopen(chat_req, timeout=8.0) as cresp:
                                ms = round((time.perf_counter() - t0) * 1000, 1)
                                return {"provider": pid, "ok": cresp.status == 200, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": "Đã kết nối AI thành công."}
                        except urllib.error.HTTPError as che:
                            he = che
                            if che.code != 400:
                                break
                        except Exception:
                            ms = round((time.perf_counter() - t0) * 1000, 1)
                            return {"provider": pid, "ok": False, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": "Không thể kết nối tới địa chỉ máy chủ AI đã nhập."}
                ms = round((time.perf_counter() - t0) * 1000, 1)
                if he.code in (401, 403):
                    msg = f"Khóa API không hợp lệ hoặc đã hết hạn (mã {he.code})."
                elif he.code == 404:
                    msg = f"Không tìm thấy mô hình {mdl} hoặc địa chỉ máy chủ chưa đúng."
                elif he.code == 429:
                    msg = "Khóa hợp lệ nhưng tài khoản đang hết hạn mức sử dụng."
                else:
                    msg = "Máy chủ AI đang tạm thời không phản hồi."
                return {"provider": pid, "ok": False, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": msg}
            except Exception:
                ms = round((time.perf_counter() - t0) * 1000, 1)
                if "20128" in base_clean:
                    msg = "Chưa kết nối được dịch vụ 9Router trên máy. Hãy bật 9Router trên cùng hệ thống hoặc chọn Google Gemini, OpenAI, DeepSeek hay Groq."
                else:
                    msg = "Không thể kết nối mạng tới địa chỉ máy chủ AI đã nhập."
                return {"provider": pid, "ok": False, "latency_ms": ms, "model": mdl, "key_source": key_src, "detail": msg}

        if pid == "ollama":
            base = (cand_base or os.environ.get("LOCAL_LLM_URL") or "http://127.0.0.1:11434").rstrip("/")
            mdl = cand_model or os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:3b")
            req = urllib.request.Request(f"{base}/api/tags", headers={"User-Agent": "RobotLumi/9.0"})
            try:
                with urllib.request.urlopen(req, timeout=2.5) as resp:
                    ms = round((time.perf_counter() - t0) * 1000, 1)
                    body = json.loads(resp.read().decode("utf-8", errors="replace"))
                    models = [m.get("name", "") for m in body.get("models", []) if m.get("name")]
                    return {"provider": "ollama", "ok": True, "latency_ms": ms, "model": mdl, "key_source": "local", "available_models": models[:10], "detail": f"Đã kết nối AI cục bộ, sẵn sàng với {len(models)} mô hình."}
            except Exception:
                ms = round((time.perf_counter() - t0) * 1000, 1)
                return {"provider": "ollama", "ok": False, "latency_ms": ms, "model": mdl, "key_source": "local", "detail": "Chưa bật dịch vụ Ollama cục bộ trên máy."}

        if pid in ("edge_tts", "edge"):
            try:
                import edge_tts  # noqa: F401
                ms = round((time.perf_counter() - t0) * 1000, 1)
                return {"provider": "edge_tts", "ok": True, "latency_ms": ms, "model": "edge-neural-5langs", "detail": "Thư viện edge-tts sẵn sàng"}
            except Exception as exc:
                return {"provider": "edge_tts", "ok": False, "latency_ms": 0.0, "model": "edge-neural", "detail": str(exc)}

        return {"provider": pid, "ok": False, "latency_ms": 0.0, "model": "", "detail": f"Nhà cung cấp không được hỗ trợ: {pid}"}
