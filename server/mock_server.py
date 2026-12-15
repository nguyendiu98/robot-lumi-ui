"""Server HTTP phát triển & Dashboard mô phỏng (Python ThreadingHTTPServer).

Cung cấp đầy đủ các endpoint API v1 theo tài liệu 09 và tương thích hoàn toàn
với giao diện Web Voice OS (`web/dialogue_1on1.html`) & Kiosk (`web/kiosk.html`):
- GET  /api/v1/knowledge/search?q=...&lang=...&limit=3
- GET  /api/v1/knowledge/export?since=...
- POST /api/v1/turns
- GET  /api/system_stats, /api/voices, /api/weather, /api/metrics
- GET/POST /api/robot/arbiter, /api/robot/nav_goal, /api/robot/nav_status, /api/robot/nav_cancel
- GET/POST /api/pedagogy/profile, /api/pedagogy/drills, /api/vision/telemetry
- GET  /admin (Dashboard theo dõi robot và lịch sử turns đã thoát HTML chống XSS)
"""
import csv
import html
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import psutil
except ImportError:
    psutil = None

if getattr(sys.stdout, 'encoding', None) != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


def load_env():
    """Nạp biến môi trường từ tệp .env ở thư mục gốc mà KHÔNG ghi đè biến đã đặt sẵn."""
    env_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k and v and not os.environ.get(k):
                        os.environ[k] = v


load_env()

PORT = int(os.getenv('SERVER_PORT', '8000') or '8000')
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA_DIR = os.path.join(ROOT_DIR, 'data')
WEB_DIR = os.path.join(ROOT_DIR, 'web')
KB_CSV = os.path.join(DATA_DIR, 'kb_seed.csv')
MAX_BODY_BYTES = 2 * 1024 * 1024

STATE_LOCK = threading.RLock()
TURNS_HISTORY = []
SYNCED_OUTBOX_EVENTS = {}
STARTED_AT = time.time()
ROBOT_STATUS = {
    'online': True,
    'state': 'IDLE',
    'robot_id': os.getenv('ROBOT_ID', 'lumi-01'),
    'estop': False,
    'autonomous_enabled': False,
    'safe_distance': 0.60,
    'stop_distance': 0.35,
    'linear_speed': 0.15,
    'angular_speed': 0.50,
    'last_seen': time.strftime('%H:%M:%S'),
}
NAV_STATE = {
    'active': False,
    'status': 'IDLE',
    'target_name': '',
    'progress': 0,
    'started_at': 0.0,
    'x': 0.0,
    'y': 0.0,
}

ROUTER_URL = os.getenv('LLM_ENDPOINT', 'http://localhost:20128/v1/chat/completions')
ROUTER_KEY = os.getenv('LLM_API_KEY', '')
ROUTER_MODEL = os.getenv('LLM_MODEL', 'gh/gpt-4o-mini')


def load_kb():
    items = []
    if os.path.isfile(KB_CSV):
        with open(KB_CSV, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for idx, r in enumerate(reader, 1):
                try:
                    is_active = int(r.get('is_active') or 1)
                except (TypeError, ValueError):
                    is_active = 1
                items.append({
                    'id': idx,
                    'category': (r.get('category') or '').strip(),
                    'lang': (r.get('lang') or 'vi').strip(),
                    'title': (r.get('title') or '').strip(),
                    'content': (r.get('content') or '').strip(),
                    'keywords': (r.get('keywords') or '').strip(),
                    'is_active': is_active,
                })
    return items


def call_9router(query: str, mode: str = 'qa', lang: str = 'vi') -> str:
    """Gọi 9Router Proxy hoặc fallback tra cứu kho tri thức CSV."""
    items = load_kb()
    matched = []
    if mode == 'qa':
        words = [w for w in query.replace('?', ' ').replace(',', ' ').split() if len(w) > 1]
        scored = []
        for it in items:
            if not it.get('is_active'):
                continue
            if it.get('lang') and lang and it.get('lang') != lang:
                continue
            text = f"{it['title']} {it['content']} {it['keywords']}".lower()
            score = sum(3 if w.lower() in it['title'].lower() else 1 for w in words if w.lower() in text)
            if score > 0:
                scored.append((score, it))
        scored.sort(key=lambda x: x[0], reverse=True)
        matched = [f"- {it['title']}: {it['content']}" for _, it in scored[:3]]
        kb_context = "\n".join(matched)

        system_prompt = (
            "Bạn là Robot Lumi, hướng dẫn viên thông minh, thân thiện của Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC).\n"
            "Dưới đây là thông tin thực tế từ hệ thống trường:\n"
            f"{kb_context if kb_context else '(Không có dữ liệu văn bản cụ thể)'}\n\n"
            "Nhiệm vụ: Hãy trả lời câu hỏi của người dùng dựa trên thông tin trên một cách tự nhiên, ngắn gọn (1-3 câu)."
        )
    elif mode == 'translate':
        is_vietnamese = any(c in "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ" for c in query.lower())
        target_lang = "tiếng Anh (English)" if is_vietnamese else "tiếng Việt"
        system_prompt = f"Bạn là trợ lý dịch thuật song ngữ của Robot Lumi. Dịch chính xác câu sau sang {target_lang}, chỉ xuất bản dịch tự nhiên."
    else:
        system_prompt = (
            "You are Lumi, an enthusiastic language practice partner for HPC students.\n"
            "Respond naturally in 1-2 conversational sentences and ask a follow-up question."
        )

    payload = {
        'model': ROUTER_MODEL,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': query},
        ],
        'temperature': 0.3,
        'max_tokens': 160,
    }

    if ROUTER_KEY:
        try:
            req = urllib.request.Request(
                ROUTER_URL,
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {ROUTER_KEY}',
                },
            )
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                raw = resp.read().decode('utf-8', errors='ignore')
                try:
                    data = json.loads(raw)
                except ValueError:
                    data = json.loads(raw.strip().split('\n')[0])
                return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"[!] 9Router call error: {e}")

    if matched:
        return f"Theo thông tin tra cứu từ HPC: {matched[0].lstrip('- ')}"
    return f"Xin chào! Lumi đã ghi nhận câu hỏi: '{query}'. Bạn có thể hỏi về thư viện, phòng đào tạo A2-102, ký túc xá hoặc căng tin trường HPC."


def resolve_safe_asset_path(base_dir: str, rel_path: str):
    """Chặn tuyệt đối lỗ hổng Path Traversal (../, %2e%2e, symlink escape)."""
    decoded = urllib.parse.unquote(rel_path or '').split('?')[0].lstrip('/\\')
    base_real = os.path.realpath(base_dir)
    target_real = os.path.realpath(os.path.join(base_real, decoded))
    if not (target_real == base_real or target_real.startswith(base_real + os.sep)):
        return None
    return target_real


def _nav_snapshot():
    """Trả về trạng thái dẫn đường trung thực (không tự bịa tiến độ theo đồng hồ)."""
    with STATE_LOCK:
        if ROBOT_STATUS.get('estop') and NAV_STATE['active']:
            NAV_STATE['active'] = False
            NAV_STATE['status'] = 'E_STOPPED'
        return dict(NAV_STATE)


class LumiServerHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        if not os.getenv('LUMI_QUIET_HTTP'):
            super().log_message(format, *args)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Robot-Token, X-Admin-Key')
        self.end_headers()

    def _serve_file(self, file_path: str, content_type: str):
        if file_path and os.path.isfile(file_path):
            with open(file_path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404, 'File Not Found')

    def _read_json_body(self):
        raw_len = self.headers.get('Content-Length', '0')
        try:
            length = int(raw_len)
        except (TypeError, ValueError):
            self._send_json({'error': 'Invalid Content-Length header'}, code=400)
            return None
        if length < 0:
            self._send_json({'error': 'Negative Content-Length header'}, code=400)
            return None
        if length > MAX_BODY_BYTES:
            self._send_json({'error': 'Payload Too Large'}, code=413)
            return None
        body = self.rfile.read(length).decode('utf-8', errors='replace') if length > 0 else '{}'
        try:
            data = json.loads(body) if body.strip() else {}
            if not isinstance(data, dict):
                self._send_json({'error': 'JSON body must be an object'}, code=400)
                return None
            return data
        except ValueError:
            self._send_json({'error': 'Invalid JSON payload'}, code=400)
            return None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path in ('/', '/index.html'):
            self.send_response(302)
            self.send_header('Location', '/dialogue_1on1.html')
            self.end_headers()
            return

        if path == '/dialogue_1on1.html':
            self._serve_file(os.path.join(WEB_DIR, 'dialogue_1on1.html'), 'text/html; charset=utf-8')
        elif path in ('/kiosk', '/kiosk.html'):
            self._serve_file(os.path.join(WEB_DIR, 'kiosk.html'), 'text/html; charset=utf-8')
        elif path.startswith('/assets/'):
            rel = path[len('/assets/'):]
            target_asset = resolve_safe_asset_path(os.path.join(WEB_DIR, 'assets'), rel)
            if target_asset is None:
                self.send_error(403, 'Forbidden')
                return
            ext = os.path.splitext(target_asset)[1].lower()
            ctype = {
                '.css': 'text/css; charset=utf-8',
                '.js': 'text/javascript; charset=utf-8',
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.svg': 'image/svg+xml',
                '.woff2': 'font/woff2',
                '.json': 'application/json; charset=utf-8',
            }.get(ext, 'application/octet-stream')
            self._serve_file(target_asset, ctype)
        elif path == '/site.webmanifest':
            self._serve_file(os.path.join(WEB_DIR, 'site.webmanifest'), 'application/manifest+json; charset=utf-8')
        elif path == '/robots.txt':
            self._serve_file(os.path.join(WEB_DIR, 'robots.txt'), 'text/plain; charset=utf-8')
        elif path == '/sitemap.xml':
            self._serve_file(os.path.join(WEB_DIR, 'sitemap.xml'), 'application/xml; charset=utf-8')
        elif path == '/favicon.ico':
            fav_svg = os.path.join(WEB_DIR, 'assets', 'img', 'favicon.svg')
            if os.path.isfile(fav_svg):
                self._serve_file(fav_svg, 'image/svg+xml')
            else:
                self.send_response(204)
                self.end_headers()
        elif path in ('/admin', '/dashboard'):
            self._send_dashboard()
        elif path == '/api/healthz':
            self._send_json({'ok': True, 'success': True, 'pid': os.getpid(), 'uptime_s': round(time.time() - STARTED_AT, 2)})
        elif path == '/api/system/capabilities':
            self._send_json({
                'success': True,
                'capabilities': {
                    'server_backend': {'status': 'ACTIVE', 'detail': f'Mock Server :{PORT}'},
                    'audio_assets': {'status': 'ACTIVE', 'detail': 'Static WAV directory'},
                    'sqlite_store': {'status': 'DEGRADED', 'detail': 'In-memory mock store'},
                    'ros2_bridge': {'status': 'OFFLINE', 'detail': 'Mock mode'},
                    'camera_device': {'status': 'OFFLINE', 'detail': 'Mock mode'},
                    'cloud_llm': {'status': 'ACTIVE' if ROUTER_KEY else 'OFFLINE', 'detail': ROUTER_MODEL},
                    'tts_engine': {'status': 'DEGRADED', 'detail': 'Browser Web Speech fallback'},
                    'stt_backend': {'status': 'OFFLINE', 'detail': 'Browser Web Speech primary'},
                    'laravel_sync': {'status': 'ACTIVE', 'detail': '/api/v1/sync ready'},
                },
            })
        elif path == '/api/config/tuning':
            tuning_path = os.path.join(ROOT_DIR, 'config', 'runtime_tuning.json')
            tuning = {}
            if os.path.isfile(tuning_path):
                try:
                    with open(tuning_path, 'r', encoding='utf-8') as tf:
                        tuning = json.load(tf)
                except Exception:
                    tuning = {}
            self._send_json({'success': True, 'tuning': tuning})
        elif path == '/api/audio/profile':
            ap_path = os.path.join(ROOT_DIR, 'config', 'audio_params.json')
            prof = {}
            if os.path.isfile(ap_path):
                try:
                    with open(ap_path, 'r', encoding='utf-8') as af:
                        prof = json.load(af)
                except Exception:
                    prof = {}
            self._send_json({'success': True, 'audio_profile': prof})
        elif path == '/api/robot/nav_destinations':
            self._send_json({
                'success': True,
                'destinations': [
                    {'id': 'library', 'name': 'Thư viện trung tâm', 'building': 'Tòa B2 - Tầng 2', 'hours': '07:30 - 17:00', 'x': 1.5, 'y': 1.2},
                    {'id': 'academic', 'name': 'Phòng Đào tạo', 'building': 'Tòa A2 - Phòng 102', 'hours': '07:30 - 17:00', 'x': -2.0, 'y': 2.0},
                    {'id': 'student_affairs', 'name': 'Phòng Công tác Sinh viên', 'building': 'Tòa A2 - Phòng 208', 'hours': '07:30 - 17:00', 'x': -1.5, 'y': -1.8},
                    {'id': 'hall', 'name': 'Hội trường A', 'building': 'Sảnh chính tầng 1', 'hours': '07:00 - 21:00', 'x': 0.0, 'y': 0.0},
                    {'id': 'canteen', 'name': 'Nhà ăn Canteen', 'building': 'Tòa C1 - Tầng 1', 'hours': '06:30 - 20:00', 'x': 2.5, 'y': -2.0},
                ],
            })
        elif path == '/api/system_stats':
            cpu_pct = round(float(psutil.cpu_percent(interval=None)), 1) if psutil else 12.0
            mem = psutil.virtual_memory() if psutil else None
            ram_gb = round(mem.used / (1024 ** 3), 2) if mem else 1.8
            ram_pct = round(float(mem.percent), 1) if mem else 38.0
            with STATE_LOCK:
                nav = _nav_snapshot()
                self._send_json({
                    'cpu': cpu_pct,
                    'cpu_pct': cpu_pct,
                    'cpu_percent': cpu_pct,
                    'ram_gb': ram_gb,
                    'ram_pct': ram_pct,
                    'ram_percent': ram_pct,
                    'temp_c': 46.0,
                    'battery_voltage': 12.4,
                    'status': 'ONLINE',
                    'robot_id': ROBOT_STATUS['robot_id'],
                    'state': ROBOT_STATUS.get('state', 'IDLE'),
                    'estop_triggered': bool(ROBOT_STATUS.get('estop', False)),
                    'arbiter_mode': 'ESTOP_LOCKED' if ROBOT_STATUS.get('estop') else ('AUTONOMOUS_SECTOR_MIN' if ROBOT_STATUS.get('autonomous_enabled') else 'MANUAL_TELEOP'),
                    'nav_status': nav['status'],
                    'nav_progress': nav['progress'],
                })
        elif path == '/api/robot/arbiter':
            with STATE_LOCK:
                self._send_json({
                    'success': True,
                    'status': {
                        'mode': 'ESTOP_LOCKED' if ROBOT_STATUS['estop'] else ('AUTONOMOUS_SECTOR_MIN' if ROBOT_STATUS['autonomous_enabled'] else 'MANUAL_TELEOP'),
                        'estop_triggered': ROBOT_STATUS['estop'],
                        'autonomous_enabled': ROBOT_STATUS['autonomous_enabled'],
                        'safe_distance': ROBOT_STATUS['safe_distance'],
                        'stop_distance': ROBOT_STATUS['stop_distance'],
                        'linear_speed': ROBOT_STATUS['linear_speed'],
                        'angular_speed': ROBOT_STATUS['angular_speed'],
                    }
                })
        elif path == '/api/robot/nav_status':
            self._send_json({'success': True, 'nav': _nav_snapshot()})
        elif path == '/api/robot/teleop/status':
            with STATE_LOCK:
                self._send_json({
                    'estop_triggered': ROBOT_STATUS.get('estop', False),
                    'arbiter_mode': 'AUTONOMOUS_SECTOR_MIN' if ROBOT_STATUS.get('autonomous_enabled') else 'MANUAL_TELEOP',
                    'linear_vel': 0.0,
                    'angular_vel': 0.0,
                    'battery_voltage': 12.4,
                    'cliff_detected': False,
                })
        elif path == '/api/robot/lidar/sector_min':
            self._send_json({'front': 1.45, 'left': 1.25, 'right': 1.30, 'min_dist': 1.25, 'rays': [1.2, 1.35, 1.45, 1.4, 1.3]})
        elif path == '/api/voices':
            self._send_json({
                'success': True,
                'voices': {
                    'vi': [
                        {'id': 'lumi_sweet', 'gender': 'nu', 'label': 'Lumi Hoài My (Nữ - Tự nhiên)'},
                        {'id': 'thanh_huyen', 'gender': 'nu', 'label': 'Thanh Huyền (Nữ - Miền Bắc)'},
                        {'id': 'nam_minh', 'gender': 'nam', 'label': 'Nam Minh (Nam - Chuyên nghiệp)'},
                    ],
                    'en': [
                        {'id': 'jenny', 'gender': 'nu', 'label': 'Jenny (US Female - Warm)'},
                        {'id': 'aria', 'gender': 'nu', 'label': 'Aria (US Female - Tutor)'},
                        {'id': 'guy', 'gender': 'nam', 'label': 'Guy (US Male - Clear)'},
                    ],
                    'zh': [
                        {'id': 'xiaoxiao', 'gender': 'nu', 'label': 'Xiaoxiao (女 - 标准普通话)'},
                        {'id': 'yunxi', 'gender': 'nam', 'label': 'Yunxi (男 - 沉稳)'},
                    ],
                    'ko': [
                        {'id': 'sunhi', 'gender': 'nu', 'label': 'Sun-Hi (여성 - 표준어)'},
                        {'id': 'injoon', 'gender': 'nam', 'label': 'In-Joon (남성 - 표준어)'},
                    ],
                    'ja': [
                        {'id': 'nanami', 'gender': 'nu', 'label': 'Nanami (女性 - 標準語)'},
                        {'id': 'keita', 'gender': 'nam', 'label': 'Keita (男性 - 標準語)'},
                    ],
                }
            })
        elif path == '/api/weather':
            self._send_json({
                'success': True,
                'location': 'Hà Nội (HPC)',
                'temp_c': 27,
                'condition': 'Quang mây, thoáng mát',
                'source': 'mock_dev',
            })
        elif path == '/api/metrics':
            with STATE_LOCK:
                lats = [int((t.get('latency_ms') or {}).get('total', 0)) for t in TURNS_HISTORY if isinstance(t.get('latency_ms'), dict)]
                lats_sorted = sorted(lats)
                avg_ms = round(sum(lats) / len(lats)) if lats else 0
                p50 = lats_sorted[len(lats_sorted) // 2] if lats_sorted else 0
                p95 = lats_sorted[int(len(lats_sorted) * 0.95)] if lats_sorted else 0
                self._send_json({
                    'total_turns': len(TURNS_HISTORY),
                    'avg_latency_ms': avg_ms,
                    'p50_ms': p50,
                    'p95_ms': p95,
                    'pass_rate_pct': 100.0,
                    'recent': TURNS_HISTORY[:15],
                })
        elif path == '/api/pedagogy/profile':
            self._send_json({
                'success': True,
                'profile': {
                    'mastery_level': 'B1 Intermediate',
                    'total_assessments': 24,
                    'overall_average_score': 87,
                    'fluency_score': 88,
                    'accuracy_score': 85,
                    'recommended_mode': 'practice',
                    'achievements': ['Lumi Explorer', 'Clear Articulation'],
                }
            })
        elif path == '/api/pedagogy/drills':
            lang = params.get('lang', ['en'])[0]
            drills = [
                {'id': 1, 'target_text': 'Where is the Central Library located?', 'text': 'Where is the Central Library located?', 'phonetic_guide': '/weər ɪz ðə ˈsentrəl ˈlaɪbrəri ləʊˈkeɪtɪd/', 'focus': 'L/R linking', 'difficulty': 'A2'},
                {'id': 2, 'target_text': 'Could you guide me to Academic Affairs room A2-102?', 'text': 'Could you guide me to Academic Affairs room A2-102?', 'phonetic_guide': '/kʊd juː ɡaɪd miː tuː ˌækəˈdemɪk əˈfeəz/', 'focus': 'Polite intonation', 'difficulty': 'B1'},
                {'id': 3, 'target_text': 'What are the opening hours of Student Affairs?', 'text': 'What are the opening hours of Student Affairs?', 'phonetic_guide': '/wɒt ɑːr ði ˈəʊpənɪŋ ˈaʊəz/', 'focus': 'Connected speech', 'difficulty': 'B1'},
            ]
            self._send_json({'success': True, 'lang': lang, 'drills': drills})
        elif path == '/api/vision/telemetry':
            self._send_json({
                'success': True,
                'luma_pct': 64.0,
                'brightness': 163.2,
                'est_distance_m': 1.15,
                'people_count': 1,
                'optical_metrics': {'lux_est': 320, 'exposure_ok': True},
                'faces': [{'est_distance_m': 1.15, 'cx': 0.5, 'cy': 0.48}],
            })
        elif path == '/api/tts':
            self.send_response(204)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
        elif path == '/api/v1/knowledge/search':
            q = params.get('q', [''])[0].strip().lower()
            lang = params.get('lang', ['vi'])[0].strip()
            try:
                limit = max(1, min(int(params.get('limit', ['3'])[0]), 50))
            except ValueError:
                limit = 3
            items = load_kb()
            results = []
            if q:
                words = [w for w in q.replace('?', ' ').replace(',', ' ').split() if len(w) > 1]
                for item in items:
                    if not item['is_active']:
                        continue
                    if lang and item['lang'] != lang:
                        continue
                    text = f"{item['title']} {item['content']} {item['keywords']}".lower()
                    score = sum(2 if w in item['title'].lower() else 1 for w in words if w in text)
                    if score > 0:
                        results.append((score, item))
                results.sort(key=lambda x: x[0], reverse=True)
                results = [it for _, it in results[:limit]]
            self._send_json(results)
        elif path == '/api/v1/knowledge/export':
            self._send_json(load_kb())
        elif path == '/api/v1/status':
            with STATE_LOCK:
                self._send_json(dict(ROBOT_STATUS))
        else:
            self.send_error(404, 'Not Found')

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        data = self._read_json_body()
        if data is None:
            return

        if path in ('/api/chat', '/api/v1/chat', '/api/vision/chat'):
            query = str(data.get('text') or data.get('query') or '').strip()
            mode = str(data.get('mode') or 'qa')
            lang = str(data.get('lang') or 'vi')
            tid = str(data.get('turn_id') or f"turn-{int(time.time() * 1000)}")
            t_start = time.time()

            reply = call_9router(query, mode=mode, lang=lang)
            latency = int((time.time() - t_start) * 1000)

            turn = {
                'turn_uid': tid,
                'robot_id': ROBOT_STATUS['robot_id'],
                'mode': mode,
                'lang_in': lang,
                'text_in': query,
                'lang_out': 'en' if mode == 'translate' else lang,
                'text_out': reply,
                'latency_ms': {'total': latency, 't_llm': latency},
            }
            with STATE_LOCK:
                TURNS_HISTORY.insert(0, turn)
                if len(TURNS_HISTORY) > 100:
                    TURNS_HISTORY.pop()

            self._send_json({
                'status': 'success',
                'reply': reply,
                'text': reply,
                'language': 'en' if mode == 'translate' else lang,
                'turn_id': tid,
                'mode': mode,
                'latency_ms': latency,
                'action': None,
            })
        elif path == '/api/robot/arbiter':
            with STATE_LOCK:
                if 'estop' in data or data.get('action') in ('estop', 'release_estop'):
                    act = str(data.get('action') or '').lower()
                    if act == 'release_estop':
                        ROBOT_STATUS['estop'] = False
                    elif act == 'estop':
                        ROBOT_STATUS['estop'] = True
                    else:
                        ROBOT_STATUS['estop'] = bool(data.get('estop'))
                    if ROBOT_STATUS['estop']:
                        ROBOT_STATUS['autonomous_enabled'] = False
                        NAV_STATE['active'] = False
                        NAV_STATE['status'] = 'ESTOP_HALTED'
                if 'autonomous_enabled' in data and not ROBOT_STATUS['estop']:
                    ROBOT_STATUS['autonomous_enabled'] = bool(data['autonomous_enabled'])
                for k in ('safe_distance', 'stop_distance', 'linear_speed', 'angular_speed'):
                    if k in data:
                        ROBOT_STATUS[k] = float(data[k])
                self._send_json({'success': True, 'estop_triggered': ROBOT_STATUS['estop'], 'status': dict(ROBOT_STATUS)})
        elif path == '/api/robot/nav_goal':
            with STATE_LOCK:
                if ROBOT_STATUS['estop']:
                    self._send_json({'success': False, 'error': 'E-Stop đang kích hoạt'}, code=409)
                    return
                NAV_STATE.update({
                    'active': True,
                    'status': 'NAVIGATING',
                    'target_name': str(data.get('name') or 'Điểm đến'),
                    'progress': 5,
                    'started_at': time.time(),
                    'x': float(data.get('x', 0.0)),
                    'y': float(data.get('y', 0.0)),
                })
                self._send_json({'success': True, 'nav': dict(NAV_STATE)})
        elif path == '/api/robot/nav_cancel':
            with STATE_LOCK:
                NAV_STATE['active'] = False
                NAV_STATE['status'] = 'CANCELLED'
                self._send_json({'success': True, 'nav': dict(NAV_STATE)})
        elif path == '/api/robot/choreography':
            self._send_json({'success': True, 'action': str(data.get('action') or 'WAVE')})
        elif path == '/api/robot/face_tracker':
            self._send_json({'success': True, 'enabled': bool(data.get('enabled', True))})
        elif path == '/api/robot/expression':
            expr = str(data.get('state') or data.get('expression') or 'IDLE')
            with STATE_LOCK:
                ROBOT_STATUS['state'] = expr
            self._send_json({'status': 'success', 'state': expr})
        elif path == '/api/robot/teleop/estop':
            with STATE_LOCK:
                ROBOT_STATUS['estop'] = bool(data.get('estop', True))
            self._send_json({'status': 'success', 'estop_triggered': ROBOT_STATUS['estop']})
        elif path == '/api/robot/estop':
            with STATE_LOCK:
                ROBOT_STATUS['estop'] = True
                ROBOT_STATUS['autonomous_enabled'] = False
                NAV_STATE['active'] = False
                NAV_STATE['status'] = 'E_STOPPED'
            self._send_json({'success': True, 'estop_locked': True, 'estop_triggered': True})
        elif path == '/api/robot/estop/unlock':
            with STATE_LOCK:
                ROBOT_STATUS['estop'] = False
            self._send_json({'success': True, 'estop_locked': False, 'estop_triggered': False})
        elif path == '/api/session/start':
            sid = str(data.get('session_id') or f"sess_{int(time.time() * 1000)}")
            self._send_json({'success': True, 'session_id': sid, 'privacy_reset_sec': 180})
        elif path == '/api/session/reset':
            new_sid = f"sess_{int(time.time() * 1000)}"
            self._send_json({'success': True, 'new_session_id': new_sid, 'message': 'Đã tạo phiên riêng tư mới'})
        elif path == '/api/v1/sync':
            eid = str(data.get('event_id') or f"evt_{int(time.time() * 1000)}")
            with STATE_LOCK:
                already = eid in SYNCED_OUTBOX_EVENTS
                if not already:
                    SYNCED_OUTBOX_EVENTS[eid] = data
            self._send_json({'success': True, 'event_id': eid, 'deduplicated': already})
        elif path == '/api/stt':
            self._send_json({'status': 'unavailable', 'error': 'Mock server không có động cơ STT; sử dụng Web Speech API trình duyệt.'}, code=503)
        elif path == '/api/v1/turns':
            with STATE_LOCK:
                TURNS_HISTORY.insert(0, data)
                if len(TURNS_HISTORY) > 100:
                    TURNS_HISTORY.pop()
            self._send_json({'status': 'success', 'turn_uid': data.get('turn_uid')})
        else:
            self.send_error(404, 'Not Found')

    def _send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def _send_dashboard(self):
        kb_count = len(load_kb())
        turns_rows = ''
        with STATE_LOCK:
            snapshot_turns = list(TURNS_HISTORY[:15])
            total_turns = len(TURNS_HISTORY)
            rid = html.escape(str(ROBOT_STATUS['robot_id']))
            rstate = html.escape(str(ROBOT_STATUS['state']))

        for t in snapshot_turns:
            uid = html.escape(str(t.get('turn_uid', '—')))
            mode = html.escape(str(t.get('mode', 'qa')))
            tin = html.escape(str(t.get('text_in', '')))
            lin = html.escape(str(t.get('lang_in', '')))
            tout = html.escape(str(t.get('text_out', '')))
            lout = html.escape(str(t.get('lang_out', '')))
            lat = html.escape(str((t.get('latency_ms') or {}).get('total', '—')))
            turns_rows += f"""
            <tr>
                <td class="mono">{uid}</td>
                <td><span class="tag">{mode}</span></td>
                <td>{tin} <small class="muted">[{lin}]</small></td>
                <td>{tout} <small class="muted">[{lout}]</small></td>
                <td class="lat">{lat} ms</td>
            </tr>
            """
        if not turns_rows:
            turns_rows = '<tr><td colspan="5" class="empty">Chưa có lượt hội thoại nào</td></tr>'

        page = f"""<!DOCTYPE html>
<html lang="vi" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LUMI OS v10.0 - Trạm mô phỏng Dev</title>
    <meta name="description" content="Trạm kiểm thử cục bộ Robot LUMI OS v10.0 (Mock Server): kiểm tra hội thoại, kho tri thức HPC và đồng bộ Outbox.">
    <meta name="robots" content="noindex, nofollow, noarchive">
    <meta name="theme-color" content="#F1F5F9">
    <link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg">
    <style>
        :root {{
            color-scheme: light;
            --bg-canvas: #F1F5F9;
            --bg-surface: #FFFFFF;
            --bg-subtle: #EDF2F7;
            --border-hairline: #CBD5E1;
            --border-strong: #64748B;
            --text-primary: #0F172A;
            --text-secondary: #1E293B;
            --text-muted: #334155;
            --accent-primary: #1D3B64;
            --status-safe: #0C5230;
            --surface-safe-tint: #EBF9F1;
            --surface-accent-tint: #E8F0FA;
        }}
        [data-theme="dark"] {{
            color-scheme: dark;
            --bg-canvas: #090A0C;
            --bg-surface: #131519;
            --bg-subtle: #1A1D23;
            --border-hairline: #252932;
            --border-strong: #3B414F;
            --text-primary: #F2F4F7;
            --text-secondary: #D1D5DE;
            --text-muted: #AEB4C2;
            --accent-primary: #B4BCCB;
            --status-safe: #58E096;
            --surface-safe-tint: #102118;
            --surface-accent-tint: #1D2129;
        }}
        body {{ font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; background: var(--bg-canvas); color: var(--text-primary); margin: 0; padding: 24px; line-height: 1.55; }}
        .wrap {{ max-width: 1160px; margin: 0 auto; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--border-hairline); padding-bottom: 16px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 20px; font-weight: 700; margin: 0; letter-spacing: -0.02em; }}
        .header-right {{ display: flex; align-items: center; gap: 8px; }}
        .badge {{ background: var(--surface-safe-tint); color: var(--status-safe); border: 1px solid var(--status-safe); padding: 5px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
        .btn {{ appearance: none; background: var(--bg-surface); color: var(--text-primary); border: 1px solid var(--border-strong); border-radius: 6px; padding: 6px 12px; font-size: 12.5px; font-weight: 600; cursor: pointer; text-decoration: none; }}
        .grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px; }}
        @media (max-width: 760px) {{ .grid {{ grid-template-columns: 1fr; }} }}
        .card {{ background: var(--bg-surface); border: 1px solid var(--border-hairline); border-radius: 10px; padding: 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06); }}
        .card-title {{ font-size: 11.5px; color: var(--text-muted); font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; margin-bottom: 8px; }}
        .stat {{ font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--text-primary); }}
        .stat-safe {{ color: var(--status-safe); }}
        .muted {{ color: var(--text-muted); font-size: 12px; margin-top: 4px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; margin-top: 10px; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border-hairline); }}
        th {{ background: var(--bg-subtle); color: var(--text-secondary); font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
        .mono {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; color: var(--accent-primary); font-size: 12.5px; }}
        .tag {{ background: var(--surface-accent-tint); color: var(--accent-primary); border: 1px solid var(--border-hairline); padding: 2px 8px; border-radius: 4px; font-size: 11.5px; font-weight: 600; }}
        .lat {{ color: var(--accent-primary); font-weight: 600; font-variant-numeric: tabular-nums; }}
        .empty {{ text-align: center; padding: 20px; color: var(--text-muted); }}
    </style>
</head>
<body>
    <div class="wrap">
        <div class="header">
            <h1>LUMI OS v10.0 / HPC - Máy chủ mô phỏng phát triển</h1>
            <div class="header-right">
                <span class="badge">API v1 ONLINE (:{PORT})</span>
                <button type="button" id="mockThemeBtn" class="btn">Đổi Sáng / Tối</button>
                <a href="/dialogue_1on1.html" class="btn">Mở Voice OS</a>
            </div>
        </div>
        <div class="grid">
            <div class="card">
                <div class="card-title">Trạng thái Robot</div>
                <div class="stat stat-safe">Trực tuyến</div>
                <div class="muted">Thiết bị: {rid} (Trạng thái: {rstate})</div>
            </div>
            <div class="card">
                <div class="card-title">Kho tri thức trường HPC</div>
                <div class="stat">{kb_count}</div>
                <div class="muted">Nạp từ data/kb_seed.csv</div>
            </div>
            <div class="card">
                <div class="card-title">Tổng lượt hội thoại</div>
                <div class="stat">{total_turns}</div>
                <div class="muted">Ghi nhận qua REST POST /api/v1/turns</div>
            </div>
        </div>
        <div class="card">
            <div class="card-title">Nhật ký hội thoại gần nhất</div>
            <table>
                <thead>
                    <tr><th>Mã lượt</th><th>Chế độ</th><th>Người hỏi</th><th>Robot trả lời</th><th>Độ trễ</th></tr>
                </thead>
                <tbody>
                    {turns_rows}
                </tbody>
            </table>
        </div>
    </div>
    <script>
      (function () {{
        const btn = document.getElementById('mockThemeBtn');
        const saved = localStorage.getItem('lumi_admin_theme') || 'light';
        document.documentElement.setAttribute('data-theme', saved);
        if (btn) btn.addEventListener('click', function () {{
          const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
          document.documentElement.setAttribute('data-theme', next);
          localStorage.setItem('lumi_admin_theme', next);
        }});
      }})();
    </script>
</body>
</html>
"""
        body = page.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)


def _disable_windows_quick_edit():
    if os.name != 'nt':
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        h_in = kernel32.GetStdHandle(-10)
        if not h_in or h_in == -1:
            return
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_in, ctypes.byref(mode)):
            kernel32.SetConsoleMode(h_in, (mode.value & ~0x0040) | 0x0080)
    except Exception:
        pass


def run():
    _disable_windows_quick_edit()
    server = ThreadingHTTPServer(('0.0.0.0', PORT), LumiServerHandler)
    print(f'Robot Lumi Mock API & Dashboard đang chạy tại http://localhost:{PORT}', flush=True)
    print(f'Trang quản trị nhanh: http://localhost:{PORT}/admin', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()


if __name__ == '__main__':
    run()
