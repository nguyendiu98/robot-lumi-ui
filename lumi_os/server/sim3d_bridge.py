#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROS 2 Rosbridge WebSocket Client, Gazebo Fortress 3D Telemetry & Voice-to-3D Bridge (LUMI OS v10.0)."""
import json
import os
import re
import select
import socket
import struct
import threading
import time

from lumi_os.paths import REPO_ROOT as ROOT, ensure_repo_sys_path

ensure_repo_sys_path()

from lumi_os.ai.campus_kb import CAMPUS_LOCATIONS
from lumi_os.server.scene_worlds_3d import (
    ALL_SCENE_3D_IDS,
    SCENE_3D_WORLDS,
    get_world_meta,
    get_world_stations_list,
    normalize_world_id,
    read_configured_scene_world,
)
from robot.lumi_core.capability_registry import (
    CAPABILITY_BY_ID,
    EXPRESSION_BY_ID,
    SMART_MODE_BY_ID,
)

try:
    from tb3_avoid.robot_control_dashboard import GLOBAL_ROBOT_ARBITER
except ImportError:
    from robot_control_dashboard import GLOBAL_ROBOT_ARBITER

STATE_LOCK = threading.RLock()
SIM3D_STATE_FILE = os.environ.get("LUMI_SIM3D_STATE_FILE") or os.path.join(ROOT, "data", "sim3d_state.json")
SIM3D_CAM_FILE = os.environ.get("LUMI_SIM3D_CAM_FILE") or os.path.join(ROOT, "data", "sim3d_front_cam.jpg")
SIM3D_CMD_INBOX_FILE = os.environ.get("LUMI_SIM3D_CMD_INBOX") or os.path.join(ROOT, "data", "sim3d_cmd_inbox.jsonl")
_SIM3D_LAUNCH_LOCK = threading.Lock()
_SIM3D_PROC = None
_SCENE_RELAUNCH_LOCK = threading.Lock()
_SCENE_RELAUNCH_TIMER = None
_SCENE_RELAUNCH_TARGET = ""
_WSL_IP_CACHE = {"ts": 0.0, "ip": "", "refreshing": False}
_BRIDGE_HOST_CACHE = {"ts": 0.0, "host": "127.0.0.1"}


def _build_enriched_nav_destinations():
    base_coords = {
        "thu_vien": ("library", ["thu_vien", "library", "sach"], 1.5, 1.2),
        "phong_dao_tao": ("academic", ["phong_dao_tao", "academic", "dao_tao", "a2-102"], -2.0, 2.0),
        "phong_ctsv": ("student_affairs", ["phong_ctsv", "student_affairs", "ctsv", "a2-208"], -1.5, -1.8),
        "hoi_truong_a": ("hall", ["hoi_truong_a", "hall", "sanh_chinh"], 0.0, 0.0),
        "nha_an_canteen": ("canteen", ["nha_an_canteen", "canteen", "nha_an"], 2.5, -2.0),
        "phong_lab_ai": ("lab_ai", ["phong_lab_ai", "lab_ai", "robotics", "c2-302"], 3.0, 1.5),
        "ky_tuc_xa": ("dormitory", ["ky_tuc_xa", "dormitory", "ktx"], -3.0, -1.0),
        "phong_hieu_truong": ("president", ["phong_hieu_truong", "president", "a1-205"], -0.5, 1.8),
        "phong_y_te": ("clinic", ["phong_y_te", "clinic", "y_te"], 1.2, -1.5),
        "nha_khach_chuyen_gia": ("guest_house", ["nha_khach_chuyen_gia", "guest_house"], -2.5, -2.2),
        "bai_do_xe": ("parking", ["bai_do_xe", "parking"], 3.4, -2.8),
        "san_van_dong": ("stadium", ["san_van_dong", "stadium"], 3.6, -0.8),
        "cay_atm": ("atm", ["cay_atm", "atm"], 0.8, -0.6),
    }
    items = []
    for kb_key, loc in CAMPUS_LOCATIONS.items():
        did, aliases, x, y = base_coords.get(kb_key, (kb_key, [kb_key], 0.0, 0.0))
        items.append({
            "id": did,
            "kb_key": kb_key,
            "aliases": aliases,
            "name": loc.get("name_vi", kb_key),
            "building": loc.get("location_vi", ""),
            "desc": f"{loc.get('location_vi', '')}. {loc.get('desc_vi', '')}".strip(" ."),
            "hours": loc.get("hours_vi", "Thứ Hai - Thứ Bảy (07:30 - 17:00)"),
            "translations": {
                "vi": f"{loc.get('location_vi', '')}. {loc.get('desc_vi', '')}".strip(" ."),
                "en": loc.get("en", ""),
                "zh": loc.get("zh", ""),
                "ko": loc.get("ko", ""),
                "ja": loc.get("ja", ""),
            },
            "x": x,
            "y": y,
        })
    return items


NAV_DESTINATIONS = _build_enriched_nav_destinations()

ACTIVE_NAV_TOUR = {
    "destination_id": None,
    "destination_name": None,
    "status": "IDLE",
    "ros2_connected": False,
    "target_x": 0.0,
    "target_y": 0.0,
    "progress": 0,
    "started_at": None,
    "message": "Sẵn sàng nhận lệnh dẫn đường khuôn viên",
}

VIETNAM_HERITAGE_STATIONS = [
    {"id": "khue_van_cac", "name": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "x": -3.4, "y": 0.8},
    {"id": "chua_mot_cot", "name": "Chùa Một Cột & Hồ Sen", "x": -2.4, "y": 3.2},
    {"id": "ngo_mon_hue", "name": "Cổng Ngọ Môn - Kinh thành Huế", "x": 0.6, "y": 4.8},
    {"id": "ho_guom", "name": "Hồ Gươm, Cầu Thê Húc & Tháp Rùa", "x": 2.6, "y": 2.4},
    {"id": "hoi_an", "name": "Phố Cổ Hội An & Giàn Đèn Lồng", "x": -3.2, "y": -2.6},
    {"id": "bia_tien_si", "name": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "x": 3.0, "y": -2.8},
]

HPC_CAMPUS_STATIONS = [
    {"id": "academic", "name": "Phòng Đào tạo A2-102", "x": -3.3, "y": 3.1},
    {"id": "library", "name": "Thư viện trung tâm", "x": 3.2, "y": 3.0},
    {"id": "hall", "name": "Hội trường A", "x": 3.0, "y": -3.0},
    {"id": "canteen", "name": "Canteen HPC", "x": -3.0, "y": -3.0},
    {"id": "dormitory", "name": "Ký túc xá HPC", "x": 0.0, "y": 3.8},
]

def _ws_pack_masked_text(payload_str: str) -> bytes:
    raw = payload_str.encode('utf-8')
    mask = os.urandom(4)
    plen = len(raw)
    if plen < 126:
        hdr = bytes([0x81, 0x80 | plen]) + mask
    elif plen <= 65535:
        hdr = bytes([0x81, 0x80 | 126]) + struct.pack('!H', plen) + mask
    else:
        hdr = bytes([0x81, 0x80 | 127]) + struct.pack('!Q', plen) + mask
    masked = bytes([b ^ mask[i % 4] for i, b in enumerate(raw)])
    return hdr + masked


def _discover_wsl_eth0_ip(cache_ttl: float = 60.0) -> str:
    """Phát hiện IPv4 của WSL2 Ubuntu-22.04 không chặn luồng HTTP (luôn trả cache ngay, làm mới nền)."""
    if os.name != "nt":
        return ""
    now = time.monotonic()
    need_bg = False
    with STATE_LOCK:
        cached_ip = _WSL_IP_CACHE["ip"]
        if (now - _WSL_IP_CACHE["ts"]) >= cache_ttl and not _WSL_IP_CACHE.get("refreshing"):
            _WSL_IP_CACHE["refreshing"] = True
            need_bg = True

    if need_bg:
        def _bg_probe():
            ip = ""
            try:
                import subprocess
                r = subprocess.run(
                    ["wsl", "-d", "Ubuntu-22.04", "hostname", "-I"],
                    capture_output=True,
                    text=True,
                    timeout=1.4,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if r.returncode == 0:
                    for tok in (r.stdout or "").split():
                        if re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", tok) and not tok.startswith("127."):
                            ip = tok
                            break
            except Exception:
                ip = ""
            with STATE_LOCK:
                _WSL_IP_CACHE["ts"] = time.monotonic()
                _WSL_IP_CACHE["ip"] = ip
                _WSL_IP_CACHE["refreshing"] = False

        threading.Thread(target=_bg_probe, daemon=True, name="lumi-wsl-ip-probe").start()
    return cached_ip


def _read_fresh_sim3d_json(max_age_s: float = 4.0):
    if not os.path.isfile(SIM3D_STATE_FILE):
        return None
    try:
        with open(SIM3D_STATE_FILE, 'r', encoding='utf-8') as f:
            raw = json.load(f)
        if isinstance(raw, dict) and (time.time() - float(raw.get('ts', 0))) < max_age_s:
            return raw
    except Exception:
        pass
    return None


def resolve_gazebo_bridge_host(fresh_state: dict = None) -> str:
    """Tự động chuẩn hóa địa chỉ host kết nối Gazebo ROSBridge (:9090) & Foxglove (:8765) giữa Windows và WSL2."""
    env_host = (os.environ.get('ROS2_BRIDGE_HOST') or '').strip()
    ros_port = int(os.environ.get('ROS2_BRIDGE_PORT', '9090'))
    if env_host and env_host not in ('127.0.0.1', 'localhost'):
        return env_host

    now = time.monotonic()
    # Ưu tiên bridge_host được gazebo_lumi_controller ghi trực tiếp vào sim3d_state.json
    st = fresh_state if isinstance(fresh_state, dict) else _read_fresh_sim3d_json(4.0)
    candidates = []
    if isinstance(st, dict) and st.get('bridge_host'):
        candidates.append(str(st['bridge_host']).strip())
    with STATE_LOCK:
        if _BRIDGE_HOST_CACHE["host"] and (now - _BRIDGE_HOST_CACHE["ts"]) < 15.0:
            candidates.append(_BRIDGE_HOST_CACHE["host"])
    if os.name == "nt":
        wsl_ip = _discover_wsl_eth0_ip(30.0)
        if wsl_ip:
            candidates.append(wsl_ip)
    candidates.append('127.0.0.1')

    seen = set()
    ordered = []
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            ordered.append(c)

    for host in ordered:
        if is_tcp_port_open(host, ros_port, timeout=0.14, cache_ttl=3.0):
            with STATE_LOCK:
                _BRIDGE_HOST_CACHE["host"] = host
                _BRIDGE_HOST_CACHE["ts"] = now
            return host

    return ordered[0] if ordered else '127.0.0.1'


def _append_cmd_inbox(topic: str, msg_dict: dict) -> bool:
    """Ghi lệnh vào hàng đợi tệp dùng chung data/sim3d_cmd_inbox.jsonl (thread-safe zero-drop Windows <-> WSL2)."""
    try:
        line = json.dumps({"ts": round(time.time(), 3), "topic": str(topic or ""), "msg": msg_dict}, ensure_ascii=False, allow_nan=False) + "\n"
        with STATE_LOCK:
            os.makedirs(os.path.dirname(SIM3D_CMD_INBOX_FILE), exist_ok=True)
            # Tự cắt gọn file nếu vượt 64KB
            if os.path.isfile(SIM3D_CMD_INBOX_FILE) and os.path.getsize(SIM3D_CMD_INBOX_FILE) > 65536:
                with open(SIM3D_CMD_INBOX_FILE, "w", encoding="utf-8") as f:
                    f.write("")
            with open(SIM3D_CMD_INBOX_FILE, "a", encoding="utf-8") as f:
                f.write(line)
        return True
    except Exception:
        return False


def is_rosbridge_online(timeout: float = 0.2) -> bool:
    ros_port = int(os.environ.get('ROS2_BRIDGE_PORT', '9090'))
    ros_host = resolve_gazebo_bridge_host()
    if is_tcp_port_open(ros_host, ros_port, timeout=timeout, cache_ttl=2.0):
        return True
    # Khi Gazebo đang chạy và xuất sim3d_state.json tươi, kênh tệp dự phòng vẫn cho phép nhận lệnh tức thì
    return _read_fresh_sim3d_json(3.5) is not None


def publish_rosbridge(topic: str, msg_type: str, msg_dict: dict, timeout: float = 0.35) -> bool:
    """Gửi bản tin ROS 2 thật qua rosbridge_websocket (:9090) tự dò IP WSL2, tự động dự phòng qua kênh tệp Gazebo."""
    ros_port = int(os.environ.get('ROS2_BRIDGE_PORT', '9090'))
    ros_host = resolve_gazebo_bridge_host()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect((ros_host, ros_port))
            s.sendall(
                f"GET / HTTP/1.1\r\nHost: {ros_host}:{ros_port}\r\nUpgrade: websocket\r\n"
                "Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                "Sec-WebSocket-Version: 13\r\n\r\n".encode('ascii')
            )
            s.recv(512)
            adv = json.dumps({"op": "advertise", "topic": topic, "type": msg_type})
            pub = json.dumps({"op": "publish", "topic": topic, "type": msg_type, "msg": msg_dict})
            s.sendall(_ws_pack_masked_text(adv))
            time.sleep(0.025)
            s.sendall(_ws_pack_masked_text(pub))
            time.sleep(0.025)
            return True
    except Exception:
        if _read_fresh_sim3d_json(4.0) is not None:
            return _append_cmd_inbox(topic, msg_dict)
        return False


def publish_rosbridge_async(topic: str, msg_type: str, msg_dict: dict):
    threading.Thread(
        target=publish_rosbridge,
        args=(topic, msg_type, msg_dict),
        daemon=True,
    ).start()


_PORT_PROBE_LOCK = threading.Lock()
_PORT_PROBE_CACHE = {}


def is_tcp_port_open(host: str, port: int, timeout: float = 0.12, cache_ttl: float = 4.0) -> bool:
    key = (str(host), int(port))
    now = time.monotonic()
    with _PORT_PROBE_LOCK:
        cached = _PORT_PROBE_CACHE.get(key)
        if cached and (now - cached[0]) < cache_ttl:
            return cached[1]
    ok = False
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setblocking(False)
        err = sock.connect_ex((str(host), int(port)))
        if err == 0:
            ok = True
        else:
            _, w, e = select.select([], [sock], [sock], max(0.03, min(0.25, float(timeout))))
            if w and not e:
                so_err = sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                ok = (so_err == 0)
    except OSError:
        ok = False
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
    with _PORT_PROBE_LOCK:
        _PORT_PROBE_CACHE[key] = (now, ok)
    return ok


def read_sim3d_telemetry() -> dict:
    """Đọc trạng thái đo Gazebo Fortress 3D thật từ data/sim3d_state.json và tự dò IP cầu nối ROSBridge/Foxglove."""
    ros_port = int(os.environ.get('ROS2_BRIDGE_PORT', '9090'))
    fg_port = int(os.environ.get('FOXGLOVE_BRIDGE_PORT', '8765'))
    data = _read_fresh_sim3d_json(3.5)
    fresh = data is not None
    ros_host = resolve_gazebo_bridge_host(fresh_state=data)
    bridge_up = is_tcp_port_open(ros_host, ros_port, timeout=0.14, cache_ttl=3.0)
    foxglove_up = is_tcp_port_open(ros_host, fg_port, timeout=0.14, cache_ttl=3.0)
    engine = "gazebo_fortress" if fresh else None
    return {
        "running": bool(fresh),
        "engine": engine,
        "bridge_host": ros_host,
        "ros2_bridge_active": bool(bridge_up),
        "foxglove_bridge_active": bool(foxglove_up),
        "telemetry": data if fresh else None,
        "bridge_endpoint": f"ws://{ros_host}:{ros_port}",
        "foxglove_endpoint": f"ws://{ros_host}:{fg_port}",
    }


def build_sim3d_command(engine: str = "gazebo", world: str = None) -> list:
    """Tạo lệnh khởi chạy mô phỏng 3D thuần Gazebo Fortress (đủ 10 phong cảnh Sáng/Tối + Văn Miếu + HPC)."""
    wkey = normalize_world_id(world)
    script_rel = "simulation/scripts/run_gazebo_foxglove.sh"
    extra = ["--world", wkey]
    if os.name == 'nt':
        drive, rest = os.path.splitdrive(os.path.abspath(ROOT))
        wsl_root = f"/mnt/{drive[0].lower()}{rest.replace(os.sep, '/')}" if drive else ROOT.replace('\\', '/')
        return ["wsl", "-d", "Ubuntu-22.04", "bash", f"{wsl_root}/{script_rel}"] + extra
    return ["bash", os.path.join(ROOT, script_rel)] + extra


def launch_sim3d_window(engine: str = "gazebo", world: str = None) -> dict:
    """Khởi chạy hoặc chuyển bối cảnh mô phỏng 3D thuần Gazebo Fortress khớp 1-1 với phong cảnh đang chọn."""
    import subprocess
    global _SIM3D_PROC
    eng = "gazebo"
    wkey = normalize_world_id(world)
    os.environ["LUMI_GAZEBO_WORLD"] = wkey
    meta = get_world_meta(wkey)
    world_label = meta["name_vi"]
    snap = read_sim3d_telemetry()
    cur_world = ((snap.get("telemetry") or {}).get("world") or "").strip().lower()
    same_target = (
        snap["running"]
        and snap["ros2_bridge_active"]
        and cur_world == wkey
    )
    if same_target:
        return {
            "started": False,
            "already_running": True,
            "requested_engine": eng,
            "world": wkey,
            "world_name": world_label,
            "sdf_file": meta["sdf_file"],
            "stations": get_world_stations(wkey),
            "message": f"Bối cảnh Gazebo Fortress 3D ({world_label}) đang hoạt động.",
            **snap,
        }

    with _SIM3D_LAUNCH_LOCK:
        if _SIM3D_PROC is not None and _SIM3D_PROC.poll() is None and same_target:
            return {
                "started": False,
                "already_running": True,
                "requested_engine": eng,
                "world": wkey,
                "world_name": world_label,
                "sdf_file": meta["sdf_file"],
                "stations": get_world_stations(wkey),
                "message": f"Tiến trình Gazebo Fortress 3D ({world_label}) đang khởi động.",
                **snap,
            }
        cmd = build_sim3d_command(engine=eng, world=wkey)
        try:
            env = dict(os.environ)
            env["LUMI_GAZEBO_WORLD"] = wkey
            if os.name != 'nt':
                env.setdefault("DISPLAY", ":0")
                env.setdefault("WAYLAND_DISPLAY", "wayland-0")
                if os.path.isdir("/mnt/wslg/runtime-dir"):
                    env.setdefault("XDG_RUNTIME_DIR", "/mnt/wslg/runtime-dir")
            kwargs = {"cwd": ROOT, "env": env}
            log_f = None
            if os.name == 'nt':
                log_dir = os.path.join(ROOT, "logs")
                os.makedirs(log_dir, exist_ok=True)
                log_f = open(os.path.join(log_dir, "sim3d_launch.log"), "a", encoding="utf-8", errors="replace")
                kwargs["stdout"] = log_f
                kwargs["stderr"] = subprocess.STDOUT
                kwargs["stdin"] = subprocess.DEVNULL
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            else:
                kwargs["stdout"] = subprocess.DEVNULL
                kwargs["stderr"] = subprocess.DEVNULL
                kwargs["start_new_session"] = True
            try:
                _SIM3D_PROC = subprocess.Popen(cmd, **kwargs)
            finally:
                if log_f is not None:
                    try:
                        log_f.close()
                    except Exception:
                        pass
            label = f"Gazebo Fortress 3D — {world_label}"
            return {
                "started": True,
                "already_running": False,
                "requested_engine": eng,
                "world": wkey,
                "world_name": world_label,
                "sdf_file": meta["sdf_file"],
                "stations": get_world_stations(wkey),
                "pid": _SIM3D_PROC.pid,
                "message": f"Đã khởi chạy {label} + cầu nối ROS 2 (:9090). Chờ vài giây để nạp cảnh 3D.",
                **snap,
            }
        except Exception as exc:
            return {
                "started": False,
                "already_running": False,
                "requested_engine": eng,
                "world": wkey,
                "world_name": world_label,
                "sdf_file": meta["sdf_file"],
                "stations": get_world_stations(wkey),
                "error": str(exc),
                "message": f"Không thể mở Gazebo Fortress 3D: {exc}",
                **snap,
            }


def _norm_vn_ascii(text: str) -> str:
    import unicodedata
    s = unicodedata.normalize('NFD', str(text or '').lower())
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')
    s = s.replace('đ', 'd').replace('_', ' ').replace('-', ' ')
    return ' '.join(s.split())


def parse_sim3d_voice_motion(user_text: str) -> dict:
    """Nhận diện tự nhiên mọi câu lệnh điều khiển di chuyển 3D tiếng Việt & tiếng Anh (có khử đồng âm chặt chẽ)."""
    raw = str(user_text or '').strip()
    if not raw:
        return {}
    raw_low = raw.lower()
    low = _norm_vn_ascii(raw)
    padded = f" {low} "
    words = low.split()

    # Tránh cướp quyền lệnh điều khiển nhạc / mở bài hát (vd: "tạm dừng nhạc", "mở bài đi về nhà", "stop music")
    has_media_subject = any(m in padded for m in (
        " nhac ", " bai hat ", " bai ca ", " ca khuc ", " mp3 ", " music ",
        " song ", " audio ", " playlist ", " youtube ", " video ",
        " mo bai ", " bat bai ", " phat bai ", " nghe bai ", " tam dung ",
        " pause ", " resume ",
    ))
    has_explicit_robot_move = any(r in padded for r in (
        " robot ", " xe ", " di chuyen ", " mo phong ", " gazebo ", " tuan tra ",
    ))
    if has_media_subject and not has_explicit_robot_move:
        return {}

    # Tránh cướp câu hỏi ngày tháng, lịch trình, trò chơi, thành ngữ ẩn dụ, hoặc câu hỏi sở thích (#73)
    non_motion_contexts = (
        " ngay bao nhieu ", " ngay may ", " thu may ", " thang may ", " nam bao nhieu ",
        " lui lich ", " tien len mien nam ", " choi tien len ", " danh bai tien len ",
        " quay dau la bo ", " kiem tra thong tin ", " cho mot chut ", " mot chut nhe ",
        " robot lumi dang ", " thich di dao ", " co thich ",
        " tien bo ", " tien hoa ", " tien hanh ", " tien do ", " tien toi ", " tien si ",
        " lui mot buoc ", " lui buoc ", " quay lai van de ", " quay lai cau ",
        " dung suy nghi ", " dung hoc ", " nhin ve tuong lai ", " re nhanh ",
        " di chuyen du lieu ", " di chuyen file ", " quay vong ",
    )
    if any(c in padded for c in non_motion_contexts):
        return {}
    if "?" in raw and " di dao " in padded:
        return {}
    if re.search(r"\blui\s+lai\s+\d+\s*(?:ngay|tuan|thang|nam|gio|phut)\b", low):
        return {}

    # Tránh nhầm câu hỏi thông tin thuần túy (trừ khi có động từ ra lệnh di chuyển rõ ràng, không phải đồng âm)
    is_info_q = ("?" in raw) or any(q in padded for q in (" o dau ", " la gi ", " bao nhieu ", " may gio ", " wifi ", " hoc phi "))
    has_explicit_motion_verb = any(v in padded for v in (
        " di ", " chay ", " buoc ", " re ", " queo ",
        " quay ", " xoay ", " ngung ", " tuan tra ", " tu lai ",
        " tu hanh ", " move ", " go ", " turn ", " rotate ", " reverse ",
        " back up ", " stop ", " halt ", " patrol ",
    )) or (
        (" tien " in padded and not (re.search(r"\b(?:tiền|tiện|tiễn|tiên)\b", raw_low) and not re.search(r"\btiến\b", raw_low)))
        or (" dung " in padded and not (re.search(r"\b(?:đúng|dùng|đựng|dựng)\b", raw_low) and not re.search(r"\bdừng\b", raw_low)))
        or (" lui " in padded and len(words) <= 4 and not any(w in padded for w in (" cho ", " kiem tra ", " thong tin ")))
    )
    if is_info_q and not has_explicit_motion_verb:
        return {}

    # Trích xuất khoảng cách nếu người dùng nói rõ ("2 mét", "1.5m", "3 bước")
    distance_m = None
    m_dist = re.search(r'(\d+(?:[.,]\d+)?)\s*(met|meters|meter|m|buoc)\b', low)
    if m_dist:
        try:
            val = float(m_dist.group(1).replace(',', '.'))
            unit = m_dist.group(2)
            distance_m = round(max(0.3, min(5.0, val * (0.5 if unit == 'buoc' else 1.0))), 2)
        except Exception:
            distance_m = None

    # Khử đồng âm tiếng Việt có dấu / theo ngữ cảnh cho từng hướng
    homonym_blocked = set()
    if re.search(r"\b(?:đúng|dùng|đựng|dựng|nội\s+dung|dung\s+lượng|chân\s+dung)\b", raw_low) and not re.search(r"\bdừng\b", raw_low):
        homonym_blocked.add("stop")
    if re.search(r"\b(?:tiền|tiện|tiễn|tiên)\b", raw_low) and not re.search(r"\btiến\b", raw_low):
        homonym_blocked.add("forward")
    if re.search(r"\b(?:trái\s+cây|bạn\s+trai|con\s+trai|đẹp\s+trai|trải|trại)\b", raw_low) and not re.search(r"\b(?:rẽ|quẹo|quay|xoay|sang|bên)\s+trái\b", raw_low):
        homonym_blocked.add("left")
    if re.search(r"\b(?:phải\s+(?:đi|làm|học|ngủ|ăn|chờ|có|biết|không|là)|không\s+phải|có\s+phải|phái)\b", raw_low) and not re.search(r"\b(?:rẽ|quẹo|quay|xoay|sang|bên)\s+phải\b", raw_low):
        homonym_blocked.add("right")

    # Thứ tự ưu tiên rõ ràng: Dừng -> Quay đầu 180° -> Tự hành -> Lùi/Phía sau -> Tiến/Phía trước -> Trái -> Phải
    motion_rules = [
        ("stop", (
            "dung lai", "dung xe", "dung di", "dung yen", "ngung lai", "thoi di",
            "stop moving", "halt", "freeze",
        ), ("dung", "stop")),
        ("turn_around", (
            "quay dau", "quay nguoc lai", "quay 180", "xoay 180", "xoay nguoc lai",
            "quay lai phia sau", "turn around", "u turn",
        ), ()),
        ("auto_patrol", (
            "tu lai", "tu hanh", "tuan tra", "di dao", "auto patrol", "patrol",
        ), ()),
        ("backward", (
            "di ve phia sau", "ve phia sau", "ra phia sau", "lui ve phia sau",
            "di lui", "lui lai", "lui ve", "lui ra", "lui xuong", "chay lui",
            "chay ve sau", "buoc lui", "di ra sau", "di ve sau", "quay lui",
            "move backward", "move back", "go backward", "go back", "back up", "reverse",
        ), ("lui", "phia sau", "backward")),
        ("forward", (
            "di ve phia truoc", "ve phia truoc", "ra phia truoc", "tien ve phia truoc",
            "di len phia truoc", "tien len", "tien toi", "di tien", "di thang",
            "di len", "di toi", "chay toi", "chay thang", "chay len", "buoc toi",
            "di ra truoc", "di ve truoc", "move forward", "go forward", "go ahead",
            "go straight", "walk forward",
        ), ("tien", "phia truoc", "forward")),
        ("left", (
            "re trai", "queo trai", "quay trai", "quay sang trai", "xoay trai",
            "xoay sang trai", "sang trai", "qua trai", "di sang trai", "di ben trai",
            "turn left", "rotate left", "go left",
        ), ("trai",)),
        ("right", (
            "re phai", "queo phai", "quay phai", "quay sang phai", "xoay phai",
            "xoay sang phai", "sang phai", "qua phai", "di sang phai", "di ben phai",
            "turn right", "rotate right", "go right",
        ), ("phai",)),
    ]

    # Động từ lệnh di chuyển rõ ràng (KHÔNG cho các từ đơn như "lui" tự kích hoạt chính nó trong câu dài!)
    explicit_cmd_verbs = (
        " robot ", " xe ", " di ", " chay ", " buoc ", " re ", " queo ",
        " quay ", " xoay ", " move ", " go ", " turn ", " rotate ", " reverse ",
    )
    has_other_cmd_verb = any(v in padded for v in explicit_cmd_verbs)

    for action, phrases, short_tokens in motion_rules:
        if action in homonym_blocked:
            continue
        if any(f" {p} " in padded for p in phrases):
            return {"action": action, "distance_m": distance_m}
        if short_tokens:
            if low in short_tokens:
                return {"action": action, "distance_m": distance_m}
            if len(words) <= 6 and has_other_cmd_verb and any(f" {t} " in padded for t in short_tokens):
                return {"action": action, "distance_m": distance_m}
    return {}


def build_sim3d_motion_reply(action: str, dispatched: bool, distance_m=None, lang: str = 'vi', estop_locked: bool = False) -> str:
    """Tạo câu phản hồi tự nhiên xác nhận lệnh điều khiển di chuyển Robot 3D."""
    is_en = str(lang or 'vi').lower().startswith('en')
    if estop_locked:
        return (
            "Emergency stop (E-Stop) is currently active, so I cannot move until safety lock is released."
            if is_en else
            "Khóa dừng khẩn cấp E-Stop đang kích hoạt nên Robot Lumi chưa thể di chuyển. Vui lòng mở khóa E-Stop trước."
        )
    dist_vi = f" khoảng {distance_m} mét" if distance_m else ""
    dist_en = f" about {distance_m} meters" if distance_m else ""
    if not dispatched:
        return (
            "I understood your movement command, but the Gazebo Fortress 3D bridge (:9090) is not connected yet. Please launch Gazebo 3D first."
            if is_en else
            "Mình đã nhận lệnh di chuyển, nhưng cầu nối Gazebo Fortress 3D (:9090) chưa kết nối. Vui lòng khởi chạy Gazebo 3D trước nhé."
        )
    labels_vi = {
        "forward": f"Dạ vâng! Robot Lumi đang di chuyển tiến về phía trước{dist_vi} trên mô phỏng 3D.",
        "backward": f"Dạ vâng! Robot Lumi đang đi lùi về phía sau{dist_vi} trên mô phỏng 3D.",
        "left": "Dạ vâng! Robot Lumi đang xoay sang trái trên mô phỏng 3D.",
        "right": "Dạ vâng! Robot Lumi đang xoay sang phải trên mô phỏng 3D.",
        "turn_around": "Dạ vâng! Robot Lumi đang quay đầu 180 độ trên mô phỏng 3D.",
        "stop": "Dạ vâng! Robot Lumi đã dừng lại an toàn.",
        "auto_patrol": "Dạ vâng! Robot Lumi đã bật chế độ tuần tra tự hành né vật cản bằng cảm biến LiDAR 3D.",
    }
    labels_en = {
        "forward": f"Certainly! Moving forward{dist_en} in the 3D simulation now.",
        "backward": f"Certainly! Reversing backward{dist_en} in the 3D simulation now.",
        "left": "Certainly! Turning left in the 3D simulation now.",
        "right": "Certainly! Turning right in the 3D simulation now.",
        "turn_around": "Certainly! Turning around 180 degrees in the 3D simulation now.",
        "return_home": "Certainly! Navigating back to the central lobby home position (0, 0).",
        "pattern_square": "Certainly! Driving a closed square trajectory to demonstrate kinematics.",
        "spin_360": "Certainly! Performing a 360-degree panoramic observation spin.",
        "stop": "Certainly! Robot Lumi has come to a safe stop.",
        "auto_patrol": "Certainly! Autonomous LiDAR patrol mode is now active.",
    }
    labels_vi.update({
        "return_home": "Dạ vâng! Robot Lumi đang tự động quay về vị trí trung tâm xuất phát (0, 0).",
        "pattern_square": "Dạ vâng! Robot Lumi đang di chuyển theo quỹ đạo hình vuông khép kín trên mô phỏng 3D.",
        "spin_360": "Dạ vâng! Robot Lumi đang xoay quan sát toàn cảnh 360 độ xung quanh sảnh.",
    })
    return (labels_en if is_en else labels_vi).get(action, labels_vi["stop"])


def build_vision_report_reply(sim_snap: dict, lang: str = 'vi') -> str:
    """Tạo báo cáo trung thực về các đồ vật và vật cản phía trước từ cảm biến LiDAR + Camera 3D thật."""
    is_en = str(lang or 'vi').lower().startswith('en')
    tel = (sim_snap or {}).get("telemetry") or {}
    if not (sim_snap or {}).get("running") or not tel:
        return (
            "The 3D simulator is not running yet, so I cannot read LiDAR or front camera sensors right now."
            if is_en else
            "Mô phỏng 3D hiện chưa chạy nên Lumi chưa đọc được cảm biến LiDAR và Camera phía trước. Hãy mở Gazebo 3D trước nhé."
        )
    objs = tel.get("detected_objects") or []
    f_min = tel.get("front_min", 4.0)
    l_min = tel.get("left_min", 4.0)
    r_min = tel.get("right_min", 4.0)
    alert = tel.get("obstacle_alert", "SAFE")
    if is_en:
        if objs:
            top_txt = "; ".join(f"{o.get('name_en', o.get('name_vi'))} at {o.get('distance_m')}m ({o.get('angle_deg')} deg)" for o in objs[:4])
            return f"Front LiDAR clearance is {f_min}m (Left {l_min}m, Right {r_min}m, status {alert}). Detected ahead: {top_txt}."
        return f"The corridor ahead is clear ({f_min}m front, {l_min}m left, {r_min}m right)."
    if objs:
        parts = [f"{o.get('name_vi')} ({o.get('direction_vi')}, cách {o.get('distance_m')}m)" for o in objs[:4]]
        status_vi = "NGUY HIỂM - CẦN TRÁNH" if alert == "DANGER" else ("CẨN THẬN" if alert == "CAUTION" else "AN TOÀN")
        return (
            f"Qua cảm biến LiDAR và Camera trước (trống thẳng {f_min}m, trái {l_min}m, phải {r_min}m — mức {status_vi}), "
            f"Lumi đang nhìn thấy: {', '.join(parts)}."
        )
    return f"Lối đi phía trước hiện đang thông thoáng: thẳng trước mặt trống {f_min}m, bên trái {l_min}m, bên phải {r_min}m."


def execute_robot_capability(cap_id: str, extra_params: dict = None, lang: str = 'vi') -> dict:
    """Thực thi trực tiếp một chức năng theo mã cap_id trong kho 1,204 năng lực của Robot Lumi."""
    cap = CAPABILITY_BY_ID.get(str(cap_id or '').strip().upper())
    if not cap:
        return {"success": False, "error": "E_UNKNOWN_CAPABILITY", "message": f"Không tìm thấy mã chức năng: {cap_id}"}
    params = dict(cap.get("params") or {})
    if isinstance(extra_params, dict):
        params.update(extra_params)
    atype = cap["action_type"]

    if atype == "move":
        if GLOBAL_ROBOT_ARBITER.estop_triggered:
            return {"success": False, "blocked_estop": True, "cap": cap, "message": "Không thể di chuyển khi E-Stop đang khóa."}
        payload = {"action": params.get("action", "stop"), "duration_s": float(params.get("duration_s", 2.8))}
        if params.get("distance_m") is not None:
            payload["distance_m"] = float(params["distance_m"])
        ok = publish_rosbridge("/lumi/cmd/move", "std_msgs/msg/String", {"data": json.dumps(payload)})
        return {"success": True, "dispatched": ok, "cap": cap, "message": build_sim3d_motion_reply(payload["action"], ok, payload.get("distance_m"), lang=lang)}

    if atype == "nav_goal":
        if GLOBAL_ROBOT_ARBITER.estop_triggered:
            return {"success": False, "blocked_estop": True, "cap": cap, "message": "Không thể dẫn đường khi E-Stop đang khóa."}
        payload = {"id": params.get("id", "custom"), "name": params.get("name", cap["name_vi"]), "x": float(params.get("x", 0.0)), "y": float(params.get("y", 0.0)), "yaw": 0.0}
        ok = publish_rosbridge("/robot/nav_goal", "std_msgs/msg/String", {"data": json.dumps(payload)})
        return {"success": True, "dispatched": ok, "cap": cap, "message": f"Đã gửi lệnh dẫn đường 3D tới {payload['name']}." if ok else "Chưa kết nối cầu nối 3D (:9090)."}

    if atype == "expression":
        expr = str(params.get("expression") or "HAPPY").upper()
        dur = float(params.get("duration_s", 7.0))
        ok = publish_rosbridge("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": expr, "duration_s": dur})})
        info = EXPRESSION_BY_ID.get(expr, {"name_vi": expr})
        return {"success": True, "dispatched": ok, "cap": cap, "expression": expr, "message": f"Robot Lumi đã chuyển biểu cảm 3D sang: {info['name_vi']}."}

    if atype == "smart_mode":
        mode = str(params.get("mode") or "CONCIERGE_GREET").upper()
        ok = publish_rosbridge("/lumi/cmd/mode", "std_msgs/msg/String", {"data": json.dumps({"mode": mode})})
        info = SMART_MODE_BY_ID.get(mode, {"name_vi": mode})
        return {"success": True, "dispatched": ok, "cap": cap, "mode": mode, "message": f"Đã kích hoạt chế độ thông minh: {info['name_vi']}."}

    if atype == "vision_scan":
        publish_rosbridge_async("/lumi/cmd/expression", "std_msgs/msg/String", {"data": json.dumps({"expression": "CURIOUS", "duration_s": 5.0})})
        sim_snap = read_sim3d_telemetry()
        return {"success": True, "dispatched": bool(sim_snap.get("running")), "cap": cap, "telemetry": sim_snap.get("telemetry"), "message": build_vision_report_reply(sim_snap, lang=lang)}

    return {
        "success": True,
        "dispatched": True,
        "cap": cap,
        "message": f"Đã sẵn sàng thực thi chức năng [{cap['cap_id']}]: {cap['name_vi']} (Ví dụ giọng nói: \"{cap['voice_example']}\").",
    }


def dispatch_voice_to_sim3d(user_text: str, reply_text: str, lang: str = 'vi', pre_motion: dict = None) -> dict:
    """Liên thông giọng nói/văn bản trực tiếp sang Robot 3D thuần Gazebo Fortress: HUD + di chuyển + dẫn đường."""
    if not is_rosbridge_online(timeout=0.15):
        return {}

    # 1. Cập nhật bảng thông số nổi 3D HUD trên đầu robot
    publish_rosbridge_async(
        "/lumi/hud_text",
        "std_msgs/msg/String",
        {"data": json.dumps({"fsm_state": "SPEAKING", "user_text": user_text[:80], "bot_reply": reply_text[:90], "lang": lang})},
    )

    if GLOBAL_ROBOT_ARBITER.estop_triggered:
        return {"blocked_estop": True}

    # 2. Nhận diện lệnh di chuyển trực tiếp bằng giọng nói (tiến, lùi, về phía trước/sau, rẽ trái/phải, quay đầu, dừng)
    motion = pre_motion if pre_motion is not None else parse_sim3d_voice_motion(user_text)
    if motion and motion.get("action"):
        act = motion["action"]
        payload = {"action": act, "duration_s": 2.8}
        if motion.get("distance_m") is not None:
            payload["distance_m"] = motion["distance_m"]
        ok = publish_rosbridge("/lumi/cmd/move", "std_msgs/msg/String", {"data": json.dumps(payload)})
        return {"type": "move", "action": act, "distance_m": motion.get("distance_m"), "dispatched": ok}

    low = _norm_vn_ascii(user_text)
    # 3. Nhận diện lệnh dẫn đường bằng giọng nói (Danh lam Việt Nam + Khuôn viên HPC)
    wants_guide = any(k in low for k in ("dan ", "dua toi", "di toi", "di den", "chi duong", "tham quan", "guide me", "take me to", "go to "))
    if wants_guide:
        vn_landmarks = [
            {"id": "khue_van_cac", "name": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "aliases": ["khue van cac", "van mieu", "quoc tu giam"], "x": -3.4, "y": 0.8},
            {"id": "chua_mot_cot", "name": "Chùa Một Cột & Hồ Sen", "aliases": ["chua mot cot", "dien huu", "ho sen"], "x": -2.4, "y": 3.2},
            {"id": "ngo_mon_hue", "name": "Cổng Ngọ Môn - Kinh thành Huế", "aliases": ["ngo mon", "kinh thanh hue", "co do hue", "lau ngu phung"], "x": 0.6, "y": 4.8},
            {"id": "ho_guom", "name": "Hồ Gươm, Cầu Thê Húc & Tháp Rùa", "aliases": ["ho guom", "ho hoan kiem", "cau the huc", "thap rua"], "x": 2.6, "y": 2.4},
            {"id": "hoi_an", "name": "Phố Cổ Hội An & Giàn Đèn Lồng", "aliases": ["hoi an", "pho co", "den long"], "x": -3.2, "y": -2.6},
            {"id": "bia_tien_si", "name": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "aliases": ["bia tien si", "vuon bia", "rua da"], "x": 3.0, "y": -2.8},
        ]
        active_scene_stations = get_world_stations(read_configured_scene_world())
        for d in (active_scene_stations + vn_landmarks + NAV_DESTINATIONS):
            candidates = [
                _norm_vn_ascii(d.get('name', '')),
                _norm_vn_ascii(d.get('id', '')),
            ] + [_norm_vn_ascii(a) for a in (d.get('aliases') or [])]
            if any(c and len(c) >= 3 and c in low for c in candidates):
                payload = {"id": d['id'], "name": d['name'], "x": float(d.get('x', 0.0)), "y": float(d.get('y', 0.0)), "yaw": 0.0}
                ok = publish_rosbridge("/robot/nav_goal", "std_msgs/msg/String", {"data": json.dumps(payload)})
                if ok:
                    with STATE_LOCK:
                        ACTIVE_NAV_TOUR.update({
                            "destination_id": d['id'],
                            "destination_name": d['name'],
                            "ros2_connected": True,
                            "status": "DISPATCHED_ROS2",
                            "target_x": payload["x"],
                            "target_y": payload["y"],
                            "progress": 0,
                            "started_at": time.time(),
                            "message": f"Đang dẫn đường trên Mô phỏng 3D tới: {d['name']}",
                        })
                return {"type": "nav_goal", "destination": payload, "dispatched": ok}

    # HUD text đã được đồng bộ ngầm ở đầu hàm; KHÔNG gắn thẻ sim3d_action khi không có lệnh 3D thật
    return {}


def get_world_stations(world: str = None) -> list:
    return get_world_stations_list(world)


def _schedule_scene_relaunch(wkey: str, delay_s: float = 0.45):
    """Chống chạy chồng tiến trình WSL khi người dùng bấm chọn liên tiếp nhiều phong cảnh."""
    global _SCENE_RELAUNCH_TIMER, _SCENE_RELAUNCH_TARGET
    with _SCENE_RELAUNCH_LOCK:
        _SCENE_RELAUNCH_TARGET = wkey
        if _SCENE_RELAUNCH_TIMER is not None:
            try:
                _SCENE_RELAUNCH_TIMER.cancel()
            except Exception:
                pass

        def _fire():
            with _SCENE_RELAUNCH_LOCK:
                target = _SCENE_RELAUNCH_TARGET
            if target:
                launch_sim3d_window(engine="gazebo", world=target)

        _SCENE_RELAUNCH_TIMER = threading.Timer(delay_s, _fire)
        _SCENE_RELAUNCH_TIMER.daemon = True
        _SCENE_RELAUNCH_TIMER.start()


def sync_sim3d_with_scene(scene_id: str, allow_relaunch: bool = True) -> dict:
    """Tự động đồng bộ 1-1 phong cảnh 3D Gazebo Fortress ngay khi người dùng chọn phong cảnh Web."""
    wkey = normalize_world_id(scene_id)
    meta = get_world_meta(wkey)
    os.environ["LUMI_GAZEBO_WORLD"] = wkey
    snap = read_sim3d_telemetry()
    cur_world = ((snap.get("telemetry") or {}).get("world") or "").strip().lower()
    dispatched = False
    auto_relaunching = False

    if snap.get("running"):
        dispatched = publish_rosbridge("/lumi/cmd/world", "std_msgs/msg/String", {"data": json.dumps({"world": wkey})})
        can_relaunch = (
            allow_relaunch
            and cur_world != wkey
            and not os.environ.get("PYTEST_CURRENT_TEST")
            and os.environ.get("LUMI_DISABLE_SIM3D_AUTO_RELAUNCH") != "1"
        )
        if can_relaunch:
            _schedule_scene_relaunch(wkey)
            auto_relaunching = True

    return {
        "world": wkey,
        "world_name": meta["name_vi"],
        "mode": meta["mode"],
        "sdf_file": meta["sdf_file"],
        "gazebo_running": bool(snap.get("running")),
        "dispatched": bool(dispatched),
        "auto_relaunching": auto_relaunching,
        "stations": get_world_stations(wkey),
        "message": (
            f"Đã tự động chuyển cảnh 3D Gazebo sang {meta['name_vi']}."
            if auto_relaunching else
            f"Đã khớp cảnh 3D Gazebo: {meta['name_vi']}."
        ),
    }


def switch_sim3d_world(world: str = None, relaunch: bool = False) -> dict:
    """Chuyển bản đồ thế giới 3D sang bất kỳ phong cảnh nào trong 10 phong cảnh Sáng/Tối hoặc vietnam/hpc."""
    wkey = normalize_world_id(world)
    meta = get_world_meta(wkey)
    world_label = meta["name_vi"]
    os.environ["LUMI_GAZEBO_WORLD"] = wkey
    snap = read_sim3d_telemetry()
    cur_world = ((snap.get("telemetry") or {}).get("world") or "").strip().lower()
    dispatched = publish_rosbridge("/lumi/cmd/world", "std_msgs/msg/String", {"data": json.dumps({"world": wkey})})

    should_relaunch = (
        relaunch
        and not os.environ.get("PYTEST_CURRENT_TEST")
        and os.environ.get("LUMI_DISABLE_SIM3D_AUTO_RELAUNCH") != "1"
        and (not snap.get("running") or cur_world != wkey)
    )
    if should_relaunch:
        res = launch_sim3d_window(engine="gazebo", world=wkey)
        res["success"] = True
        res["world"] = wkey
        res["world_name"] = world_label
        res["sdf_file"] = meta["sdf_file"]
        res["dispatched"] = dispatched
        res["stations"] = get_world_stations(wkey)
        return res

    return {
        "success": True,
        "world": wkey,
        "world_name": world_label,
        "mode": meta["mode"],
        "sdf_file": meta["sdf_file"],
        "dispatched": dispatched,
        "stations": get_world_stations(wkey),
        "message": (
            f"Đã chuyển bản đồ 3D sang {world_label}."
            if dispatched else
            f"Đã ghi nhận bối cảnh 3D mục tiêu: {world_label} (sẵn sàng nạp khi khởi chạy Gazebo 3D)."
        ),
    }


def start_guided_tour(world: str = None) -> dict:
    """Kích hoạt chế độ Hướng dẫn viên Toàn khuôn viên (GUIDED_TOUR) qua ROS 2 cho bối cảnh 3D hiện tại."""
    if GLOBAL_ROBOT_ARBITER.estop_triggered:
        return {"success": False, "blocked_estop": True, "message": "Không thể khởi động tour khi E-Stop đang khóa."}
    wkey = normalize_world_id(world)
    meta = get_world_meta(wkey)
    dispatched = publish_rosbridge("/lumi/cmd/mode", "std_msgs/msg/String", {"data": json.dumps({"mode": "GUIDED_TOUR", "world": wkey})})
    stations = get_world_stations(wkey)
    with STATE_LOCK:
        ACTIVE_NAV_TOUR.update({
            "destination_id": "guided_tour",
            "destination_name": f"Tour {meta['name_vi']} ({len(stations)} trạm)",
            "status": "DISPATCHED_ROS2" if dispatched else "QUEUED_NO_ROS2_BRIDGE",
            "ros2_connected": bool(dispatched),
            "progress": 0,
            "started_at": time.time(),
            "message": f"Đang dẫn đoàn tham quan {meta['name_vi']}" if dispatched else "Chưa kết nối cầu nối 3D (:9090)",
        })
    return {
        "success": True,
        "dispatched": dispatched,
        "world": wkey,
        "world_name": meta["name_vi"],
        "stations": stations,
        "active_tour": dict(ACTIVE_NAV_TOUR),
    }
