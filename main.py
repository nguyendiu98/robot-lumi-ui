#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
  BỘ ĐIỀU PHỐI KHỞI ĐỘNG TỰ VẬN HÀNH 24/7 ROBOT LUMI (MASTER LAUNCHER v10.0)
  LUMI-MASTER-SPEC-2026-V10.0: Modular lumi_os + Zero-Touch Autonomous Runtime + ProcessSupervisor
  Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC)
================================================================================
"""

import atexit
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

_MANAGED_PROCS = []
_ACTIVE_SUPERVISORS = []
_CTRL_HANDLER_REF = None
_WIN_JOB_HANDLE = None


def _ensure_windows_job_object():
    """Tạo Win32 Job Object (KILL_ON_JOB_CLOSE) để đóng CMD luôn diệt sạch tiến trình con (0 zombie)."""
    global _WIN_JOB_HANDLE
    if os.name != "nt" or _WIN_JOB_HANDLE:
        return _WIN_JOB_HANDLE
    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.windll.kernel32
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_uint64),
                ("WriteOperationCount", ctypes.c_uint64),
                ("OtherOperationCount", ctypes.c_uint64),
                ("ReadTransferCount", ctypes.c_uint64),
                ("WriteTransferCount", ctypes.c_uint64),
                ("OtherTransferCount", ctypes.c_uint64),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        if ok:
            _WIN_JOB_HANDLE = job
            return job
    except Exception:
        pass
    return None


def _assign_proc_to_win_job(proc):
    if os.name != "nt" or not proc:
        return
    try:
        job = _ensure_windows_job_object()
        handle = getattr(proc, "_handle", None)
        if job and handle:
            import ctypes
            ctypes.windll.kernel32.AssignProcessToJobObject(job, int(handle))
    except Exception:
        pass


def _disable_windows_quick_edit():
    """Tắt QuickEdit Mode của Windows CMD để click chuột không làm treo stdout/stderr."""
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
            kernel32.SetConsoleMode(h_in, (mode.value & ~ENABLE_QUICK_EDIT_MODE) | ENABLE_EXTENDED_FLAGS)
    except Exception:
        pass


def _terminate_proc_tree(proc, timeout: float = 2.0):
    if not proc or proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                timeout=3.0,
            )
            proc.wait(timeout=1.5)
            return
        except Exception:
            pass
    try:
        proc.terminate()
        proc.wait(timeout=timeout)
        return
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass


def _cleanup_managed_procs():
    for sup in list(_ACTIVE_SUPERVISORS):
        try:
            sup.stop()
        except Exception:
            pass
    _ACTIVE_SUPERVISORS.clear()

    for proc in list(_MANAGED_PROCS):
        try:
            _terminate_proc_tree(proc, timeout=2.0)
        except Exception:
            pass
    _MANAGED_PROCS.clear()


def _install_windows_close_handler():
    """Đảm bảo khi người dùng đóng cửa sổ CMD bằng nút [X], tiến trình con được dọn sạch không để lại zombie."""
    global _CTRL_HANDLER_REF
    if os.name != "nt" or _CTRL_HANDLER_REF is not None:
        return
    try:
        import ctypes
        HANDLER_FUNC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)

        def _handler(ctrl_type):
            if ctrl_type in (2, 5, 6):  # CTRL_CLOSE_EVENT, CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT
                _cleanup_managed_procs()
            return False

        _CTRL_HANDLER_REF = HANDLER_FUNC(_handler)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_CTRL_HANDLER_REF, True)
    except Exception:
        pass


atexit.register(_cleanup_managed_procs)

for _st in (sys.stdout, sys.stderr):
    try:
        if _st and hasattr(_st, "reconfigure"):
            _st.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
TB3_PKG_DIR = os.path.join(ROOT_DIR, "tb3_avoid", "tb3_avoid")
TB3_SCRIPTS_DIR = os.path.join(ROOT_DIR, "tb3_avoid", "scripts")
KIOSK_PROFILE_DIR = os.path.join(ROOT_DIR, "data", "kiosk_browser_profile")
SUPERVISOR_CRASH_LOG = os.path.join(ROOT_DIR, "logs", "supervisor_crash.log")

for _p in (ROOT_DIR, os.path.join(ROOT_DIR, "tb3_avoid"), TB3_PKG_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _is_port_open(port: int, host: str = '127.0.0.1', timeout: float = 0.15) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def check_healthz(port: int = 8085, host: str = '127.0.0.1', timeout: float = 1.2) -> bool:
    """Kiểm tra sống siêu nhẹ /api/healthz (< 5 ms), tránh delay TCP retry trên Windows khi cổng chưa mở."""
    if not _is_port_open(port, host=host, timeout=0.12):
        return False
    url = f"http://{host}:{port}/api/healthz"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def find_kiosk_browser() -> str:
    """Tìm trình duyệt Chrome/Edge/Chromium trên Windows, WSL2 hoặc Linux."""
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe",
        "/mnt/c/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "/mnt/c/Program Files/Microsoft/Edge/Application/msedge.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return ""


def _format_profile_arg_for_browser(browser_bin: str, profile_dir: str) -> str:
    """Chuyển đường dẫn WSL /mnt/c/... sang C:\\... khi gọi Chrome/Edge Windows từ WSL2."""
    norm = os.path.abspath(profile_dir)
    if browser_bin.lower().endswith(".exe") and norm.startswith("/mnt/") and len(norm) > 6 and norm[6] == "/":
        drive = norm[5].upper()
        rest = norm[7:].replace("/", "\\")
        return f"{drive}:\\{rest}"
    return norm


def build_zero_touch_browser_cmd(
    url: str,
    kiosk: bool = False,
    browser_bin: str = None,
    profile_dir: str = None,
) -> list:
    """
    Xây dựng lệnh khởi chạy trình duyệt Zero-Touch 24/7 cách ly hồ sơ:
    - Không chạm hồ sơ trình duyệt cá nhân (--user-data-dir riêng)
    - Tự mở Autoplay + Mic không cần hộp thoại cấp quyền thủ công
    - Tắt hộp thoại khôi phục phiên sau mất điện
    """
    exe = browser_bin if browser_bin is not None else find_kiosk_browser()
    if not exe:
        return []
    prof = profile_dir or KIOSK_PROFILE_DIR
    os.makedirs(prof, exist_ok=True)
    prof_arg = _format_profile_arg_for_browser(exe, prof)

    cmd = [
        exe,
        f"--user-data-dir={prof_arg}",
        "--autoplay-policy=no-user-gesture-required",
        "--use-fake-ui-for-media-stream",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-session-crashed-bubble",
        "--disable-infobars",
    ]
    if kiosk:
        cmd.extend(["--kiosk", url])
    else:
        cmd.append(f"--app={url}")
    return cmd


class ProcessSupervisor:
    """
    Bộ giám sát tiến trình 24/7:
    - Khởi chạy máy chủ AI backend, kiểm tra /api/healthz.
    - Tự động khởi động lại với backoff (1s -> 2s -> 5s) nếu tiến trình thoát bất ngờ.
    - Ghi nhật ký sự cố vào logs/supervisor_crash.log.
    """

    def __init__(
        self,
        cmd: list,
        cwd: str = ROOT_DIR,
        env: dict = None,
        health_check_fn=None,
        backoff_schedule=None,
        crash_log_path: str = SUPERVISOR_CRASH_LOG,
        max_restarts: int = None,
        poll_interval: float = 0.25,
    ):
        self.cmd = list(cmd)
        self.cwd = cwd
        self.env = dict(os.environ if env is None else env)
        self.health_check_fn = health_check_fn
        self.backoff_schedule = list(backoff_schedule or [1.0, 2.0, 5.0])
        self.crash_log_path = crash_log_path
        self.max_restarts = max_restarts
        self.poll_interval = max(0.05, float(poll_interval))

        self.proc = None
        self.restart_count = 0
        self.last_exit_code = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._thread = None

    def _log_crash(self, message: str):
        try:
            os.makedirs(os.path.dirname(self.crash_log_path), exist_ok=True)
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            with open(self.crash_log_path, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {message}\n")
        except Exception:
            pass

    def _spawn(self):
        with self._lock:
            self.proc = subprocess.Popen(self.cmd, cwd=self.cwd, env=self.env)
            _assign_proc_to_win_job(self.proc)
            return self.proc

    def start(self):
        self._stop_event.clear()
        self._spawn()
        _ACTIVE_SUPERVISORS.append(self)
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        return self

    def wait_until_healthy(self, timeout: float = 10.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._stop_event.is_set():
                return False
            if self.health_check_fn:
                try:
                    if self.health_check_fn():
                        return True
                except Exception:
                    pass
            else:
                with self._lock:
                    if self.proc and self.proc.poll() is None:
                        return True
            time.sleep(0.15)
        return False

    def _watch_loop(self):
        while not self._stop_event.is_set():
            with self._lock:
                proc = self.proc
            if proc is not None:
                rc = proc.poll()
                if rc is not None:
                    self.last_exit_code = rc
                    if self._stop_event.is_set():
                        break
                    if self.max_restarts is not None and self.restart_count >= self.max_restarts:
                        self._log_crash(f"Child exited rc={rc}; reached max_restarts={self.max_restarts}")
                        break
                    delay = self.backoff_schedule[min(self.restart_count, len(self.backoff_schedule) - 1)]
                    next_num = self.restart_count + 1
                    self._log_crash(
                        f"Child exited unexpectedly (rc={rc}); restarting #{next_num} after {delay:.2f}s"
                    )
                    self.restart_count = next_num
                    if self._stop_event.wait(delay):
                        break
                    self._spawn()
            self._stop_event.wait(self.poll_interval)

    def stop(self):
        self._stop_event.set()
        with self._lock:
            proc = self.proc
            self.proc = None
        if proc and proc.poll() is None:
            _terminate_proc_tree(proc, timeout=2.5)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)


def _resolve_server_script() -> str:
    modular = os.path.join(ROOT_DIR, "lumi_os", "server", "app.py")
    if os.path.isfile(modular):
        return modular
    return os.path.join(ROOT_DIR, "legacy_standalone", "server.py")


def create_server_supervisor(port: int = 8085) -> ProcessSupervisor:
    server_script = _resolve_server_script()
    env = dict(
        os.environ,
        NO_BROWSER="1",
        UI_PORT=str(port),
        PYTHONPATH=ROOT_DIR,
        PYTHONUNBUFFERED="1",
        PYTHONUTF8="1",
    )
    return ProcessSupervisor(
        cmd=[sys.executable, "-u", server_script],
        cwd=ROOT_DIR,
        env=env,
        health_check_fn=lambda: check_healthz(port=port),
        backoff_schedule=[1.0, 2.0, 5.0],
    )


def ensure_server_running(port: int = 8085):
    """Khởi chạy AI Backend lumi_os.server.app có giám sát tự hồi phục nếu cổng chưa mở."""
    if check_healthz(port, timeout=1.0):
        print(f"[+] Máy chủ AI Backend trên cổng {port} đang hoạt động ổn định (tái sử dụng phiên hiện có).", flush=True)
        return None
    if _is_port_open(port, timeout=0.2):
        print(
            f"[!] Cảnh báo: Cổng {port} đang bị tiến trình khác chiếm giữ nhưng /api/healthz chưa phản hồi.",
            flush=True,
        )
        return None

    server_script = _resolve_server_script()
    if not os.path.isfile(server_script):
        print(f"[!] Không tìm thấy máy chủ backend: {server_script}", flush=True)
        return None

    print(f"[*] Khởi chạy Máy chủ AI Backend Robot LUMI OS v10.0 có giám sát 24/7 trên cổng {port}...", flush=True)
    sup = create_server_supervisor(port=port)
    sup.start()
    if not sup.wait_until_healthy(timeout=18.0):
        print(f"[!] Cảnh báo: /api/healthz trên cổng {port} chưa phản hồi sau 18 giây.", flush=True)
    return sup


def launch_zero_touch_ui(url: str, kiosk: bool = False):
    """Mở giao diện Chrome/Edge Zero-Touch (hoặc fallback trình duyệt hệ thống)."""
    if '--no-browser' in sys.argv or os.environ.get('NO_BROWSER') == '1':
        return None
    cmd = build_zero_touch_browser_cmd(url, kiosk=kiosk)
    if cmd:
        try:
            proc = subprocess.Popen(cmd, cwd=ROOT_DIR)
            _MANAGED_PROCS.append(proc)
            return proc
        except Exception as exc:
            print(f"[!] Không thể khởi chạy trình duyệt cách ly: {exc}")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    return None


def build_companion_3d_cmd(engine: str = "gazebo", headless: bool = False):
    """Tạo lệnh khởi chạy mô phỏng 3D thuần Gazebo Fortress + Foxglove (:8765) + ROSBridge (:9090)."""
    script_rel = "tb3_avoid/scripts/run_gazebo_foxglove.sh"
    extra = ["--headless"] if headless else []
    if os.name == 'nt':
        drive, rest = os.path.splitdrive(os.path.abspath(ROOT_DIR))
        wsl_root = f"/mnt/{drive[0].lower()}{rest.replace(os.sep, '/')}" if drive else ROOT_DIR.replace('\\', '/')
        return ["wsl", "-d", "Ubuntu-22.04", "bash", f"{wsl_root}/{script_rel}"] + extra
    return ["bash", os.path.join(ROOT_DIR, script_rel)] + extra


def _is_sim3d_state_fresh(max_age_s: float = 5.0) -> bool:
    """Kiểm tra data/sim3d_state.json còn tươi để tránh bật trùng cửa sổ Gazebo khi WSL không mirror cổng 9090."""
    state_file = os.environ.get("LUMI_SIM3D_STATE_FILE") or os.path.join(ROOT_DIR, "data", "sim3d_state.json")
    if not os.path.isfile(state_file):
        return False
    try:
        import json
        with open(state_file, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return (time.time() - float(raw.get("ts", 0))) < max_age_s
    except Exception:
        return False


def launch_companion_3d(enabled: bool = True, engine: str = "gazebo"):
    """Khởi chạy mô phỏng 3D thuần Gazebo Fortress + Foxglove (:8765) chạy nền sạch (không mở thêm CMD đen gây treo)."""
    if not enabled:
        return None
    if '--no-3d' in sys.argv or os.environ.get('LUMI_NO_3D') == '1' or os.environ.get('NO_BROWSER') == '1':
        return None
    if _is_port_open(9090, timeout=0.12) or _is_sim3d_state_fresh(5.0):
        print("[*] Mô phỏng 3D Gazebo Fortress đang chạy sẵn — bỏ qua khởi chạy trùng.", flush=True)
        return None

    sim_script = os.path.join(TB3_SCRIPTS_DIR, "run_gazebo_foxglove.sh")
    if not os.path.isfile(sim_script):
        return None

    cmd = build_companion_3d_cmd(engine="gazebo", headless=False)
    label = "Gazebo Fortress 3D + Foxglove (:8765)"
    show_console = '--show-3d-console' in sys.argv or os.environ.get('LUMI_SHOW_3D_CONSOLE') == '1'
    print(f"[*] Đang khởi chạy nền {label} + Cầu nối ROS 2 (:9090) (nhật ký: logs/sim3d_launch.log)...", flush=True)
    log_f = None
    try:
        env = dict(os.environ)
        if os.name != 'nt':
            env.setdefault("DISPLAY", ":0")
            env.setdefault("WAYLAND_DISPLAY", "wayland-0")
            if os.path.isdir("/mnt/wslg/runtime-dir"):
                env.setdefault("XDG_RUNTIME_DIR", "/mnt/wslg/runtime-dir")
        kwargs = {"cwd": ROOT_DIR, "env": env}
        if os.name == 'nt':
            if show_console:
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            else:
                os.makedirs(os.path.join(ROOT_DIR, "logs"), exist_ok=True)
                log_f = open(os.path.join(ROOT_DIR, "logs", "sim3d_launch.log"), "a", encoding="utf-8", errors="replace")
                kwargs["stdout"] = log_f
                kwargs["stderr"] = subprocess.STDOUT
                kwargs["stdin"] = subprocess.DEVNULL
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        else:
            kwargs["stdout"] = subprocess.DEVNULL
            kwargs["stderr"] = subprocess.DEVNULL
        proc = subprocess.Popen(cmd, **kwargs)
        _assign_proc_to_win_job(proc)
        _MANAGED_PROCS.append(proc)
        return proc
    except Exception as exc:
        print(f"[!] Không thể tự động mở {label}: {exc}", flush=True)
        return None
    finally:
        if log_f is not None:
            try:
                log_f.close()
            except Exception:
                pass


def _hold_supervisor(sup, url: str, keep_alive: bool, sim3d_proc=None):
    if not keep_alive:
        return
    print(f"[+] Robot Lumi đang hoạt động tự chủ 24/7 tại: {url}", flush=True)
    if sim3d_proc is not None:
        print("[+] Gazebo Fortress 3D + ROS Bridge (:9090) + Foxglove (:8765) đang chạy nền song song.", flush=True)
    print("    Nhấn Ctrl+C hoặc đóng cửa sổ để dừng toàn bộ hệ thống an toàn.", flush=True)
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n[*] Đang dừng giám sát, máy chủ và mô phỏng Gazebo Fortress 3D...", flush=True)
    finally:
        if sim3d_proc is not None and sim3d_proc.poll() is None:
            _terminate_proc_tree(sim3d_proc, timeout=2.5)
        if sup is not None:
            sup.stop()


def run_autonomous(kiosk: bool = False, keep_alive: bool = True, with_3d: bool = None):
    """Chế độ khởi động Zero-Touch mặc định: Backend + Trình duyệt mở ngay + 3D chạy nền không treo CMD."""
    port = int(os.environ.get("UI_PORT", "8085"))
    sup = ensure_server_running(port)
    path = "kiosk.html?autonomous=1" if kiosk else "dialogue_1on1.html?autonomous=1"
    url = f"http://127.0.0.1:{port}/{path}"
    print(f"\n[*] Chế độ tự vận hành Zero-Touch sẵn sàng tại: {url}", flush=True)
    # Mở giao diện Web NGAY khi backend sẵn sàng, không bị chặn bởi WSL/Gazebo 3D
    launch_zero_touch_ui(url, kiosk=kiosk)
    use_3d = (not kiosk) if with_3d is None else bool(with_3d)
    if '--with-3d' in sys.argv:
        use_3d = True
    sim3d_proc = launch_companion_3d(enabled=use_3d)
    _hold_supervisor(sup, url, keep_alive, sim3d_proc=sim3d_proc)


def run_dialogue_1on1(keep_alive: bool = False):
    run_autonomous(kiosk=False, keep_alive=keep_alive)


def run_web_kiosk(keep_alive: bool = False):
    run_autonomous(kiosk=True, keep_alive=keep_alive)


def run_mock_server():
    """Khởi chạy Mock Server Quản trị & Kiosk (cổng 8000, không cần Docker)."""
    print("\n[*] Đang khởi chạy Mock Server Quản trị tại http://localhost:8000 ...")
    mock_script = os.path.join(ROOT_DIR, "server", "mock_server.py")
    subprocess.call([sys.executable, mock_script], cwd=ROOT_DIR)


def run_simulation():
    """Khởi chạy mô phỏng 3D vật lý thật thuần Gazebo Fortress + Foxglove (:8765) (ROS 2 Humble)."""
    print("\n[*] Khởi chạy môi trường mô phỏng 3D Robot Lumi (Thuần Gazebo Fortress + Foxglove :8765)...")
    if os.name == 'nt':
        print("[THÔNG BÁO] Hệ điều hành Windows (Thuần Gazebo Fortress 3D):")
        print("  [1] Gazebo Fortress 3D vật lý thật + Foxglove Bridge (:8765) (Mặc định)")
        print("  [2] Lái xe bằng bàn phím CLI qua WSL2 (Teleop Twist Keyboard)")
        print("  [3] Chạy kiểm thử Benchmark CLI 5 kịch bản né vật cản")
        choice = input("  Chọn chế độ [1-3, mặc định 1]: ").strip()
        if choice in ['', '1']:
            subprocess.call([os.path.join(ROOT_DIR, "scripts", "gazebo_3d.bat")], shell=True)
        elif choice == '2':
            subprocess.call([os.path.join(ROOT_DIR, "scripts", "teleop.bat")], shell=True)
        elif choice == '3':
            subprocess.call([sys.executable, os.path.join(ROOT_DIR, "scripts", "chay_mo_phong_tb3.py")], cwd=ROOT_DIR)
        return

    sim_script = os.path.join(TB3_SCRIPTS_DIR, "run_gazebo_foxglove.sh")
    if os.path.isfile(sim_script):
        subprocess.call(["bash", sim_script], cwd=ROOT_DIR)
    else:
        print(f"[!] Không tìm thấy kịch bản Gazebo Fortress: {sim_script}")


def run_verify_tests():
    """Chạy kiểm định 4 cổng deploy_verify.py (hoặc fallback pytest + health check)."""
    verify_script = os.path.join(ROOT_DIR, "scripts", "deploy_verify.py")
    if os.path.isfile(verify_script):
        return subprocess.call([sys.executable, verify_script], cwd=ROOT_DIR)
    rc1 = subprocess.call([sys.executable, "-m", "pytest", "-v"], cwd=ROOT_DIR)
    rc2 = subprocess.call([sys.executable, os.path.join(ROOT_DIR, "scripts", "kiem_tra_toan_dien.py")], cwd=ROOT_DIR)
    rc3 = subprocess.call([sys.executable, os.path.join(ROOT_DIR, "scripts", "chay_mo_phong_tb3.py")], cwd=ROOT_DIR)
    return 0 if (rc1 == 0 and rc2 == 0 and rc3 == 0) else 1


def print_menu():
    print("""
================================================================================
     ROBOT LUMI AUTONOMOUS OS v10.0 - BỘ ĐIỀU PHỐI HỢP NHẤT (GAZEBO 3D & AI)
================================================================================
 [1]  KHỞI CHẠY TỰ VẬN HÀNH 24/7 ZERO-TOUCH (Web Voice OS :8085 + Gazebo 3D)
 [2]  MÔ PHỎNG 3D THUẦN GAZEBO FORTRESS + FOXGLOVE (:8765) (ROS 2 Humble)
 [3]  MÀN HÌNH CẢM ỨNG WEB KIOSK TỰ ĐỘNG (kiosk.html?autonomous=1)
 [4]  KIỂM ĐỊNH 4 CỔNG & TOÀN BỘ BỘ TEST (deploy_verify.py)
 [5]  MOCK SERVER QUẢN TRỊ & KIOSK (localhost:8000 - không cần Docker)
 [0]  Thoát
================================================================================""")


def interactive_menu():
    while True:
        print_menu()
        try:
            choice = input("  Nhập lựa chọn [0-5, mặc định: 1]: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nĐã thoát.")
            break

        if choice in ['', '1']:
            run_dialogue_1on1(keep_alive=False)
        elif choice == '2':
            run_simulation()
        elif choice == '3':
            run_web_kiosk(keep_alive=False)
        elif choice == '4':
            run_verify_tests()
        elif choice == '5':
            run_mock_server()
        elif choice == '0':
            print("\nĐã thoát chương trình.")
            break
        else:
            print("\n[!] Lựa chọn không hợp lệ!")

        print("\nNhấn Enter để quay lại Menu chính...")
        try:
            input()
        except Exception:
            break


def main():
    _disable_windows_quick_edit()
    _install_windows_close_handler()
    flags = {'--no-browser', '--no-3d', '--with-3d', '--gazebo', '--show-3d-console'}
    args = [a.lower().strip() for a in sys.argv[1:] if a.lower().strip() not in flags]
    if not args:
        # Mặc định Zero-Touch 24/7 + Gazebo Fortress 3D chạy nền sạch
        run_autonomous(kiosk=False, keep_alive=True)
        return

    arg = args[0]
    if arg in ('-h', '--help', 'help'):
        print_menu()
        print("Cách dùng dòng lệnh (CLI):")
        print("  python3 main.py                       : Tự vận hành 24/7 + Gazebo Fortress 3D + Foxglove (:8765) (mặc định)")
        print("  python3 main.py --no-3d               : Tự vận hành 24/7 chỉ chạy Web Voice OS :8085 (tắt 3D)")
        print("  python3 main.py 1  (-v, --voice)      : Web Voice OS 1:1 + Gazebo Fortress 3D (localhost:8085)")
        print("  python3 main.py 2  (-s, --simulation) : Chỉ mở Gazebo Fortress 3D + Foxglove (:8765)")
        print("  python3 main.py 3  (-w, --kiosk)      : Web Kiosk toàn màn hình (thêm --with-3d nếu cần 3D)")
        print("  python3 main.py 4  (-t, --test)       : Kiểm định 4 cổng deploy_verify.py")
        print("  python3 main.py 5  (-m, --mock)       : Mock Server Quản trị (localhost:8000)")
        print("  python3 main.py --menu                : Menu kỹ thuật tương tác")
        return
    if arg in ('--autonomous', 'auto', '1', '--voice', '-v', '--1on1', '--chat'):
        run_autonomous(kiosk=False, keep_alive=True)
        return
    if arg in ('2', '--simulation', '-s'):
        run_simulation()
        return
    if arg in ('3', '--web', '-w', '--kiosk'):
        run_autonomous(kiosk=True, keep_alive=True)
        return
    if arg in ('4', '--test', '-t', '--verify'):
        sys.exit(run_verify_tests())
    if arg in ('5', '--mock', '-m', '--server'):
        run_mock_server()
        return
    if arg in ('--menu', 'menu'):
        interactive_menu()
        return
    print(f"[!] Tham số không hợp lệ: {arg}. Dùng --help để xem hướng dẫn.")
    sys.exit(2)


if __name__ == "__main__":
    main()
