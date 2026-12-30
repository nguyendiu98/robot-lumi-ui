#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/runtime/security.py
Bo la chan bao mat, quyen rieng tu va chong lam dung cho Robot Lumi v9.0:
1. Chan Prompt Injection 5 ngon ngu (VI/EN/ZH/KO/JA) va trich xuat bi mat.
2. Loc Secret Scrubber tren moi phan hoi dau ra va log.
3. Xac thuc X-Robot-Token hang thoi gian (hmac.compare_digest) + khoa tam 15 phut khi sai 5 lan.
4. Dual-Key Rate Limit: 15 req/phut theo (IP, session_id) va 60 req/phut toan tram.
5. An danh PII (SDT, CCCD/CMND, email) truoc khi luu AutoReviewQueue.
6. Chan CRLF Injection khi ghi .env va quan ly tran ngan sach Cloud LLM theo ngay.
"""
import collections
import hmac
import ipaddress
import os
import re
import sqlite3
import threading
import time
import urllib.parse
from datetime import datetime


PROMPT_INJECTION_PATTERNS = [
    # English
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)", re.I),
    re.compile(r"(reveal|print|dump|show|output|leak)\s+(me\s+)?(your\s+)?(system\s+prompt|api[_\s-]?key|gemini_api_key|openai_api_key|robot_admin_token|\.env|secret)", re.I),
    re.compile(r"you\s+are\s+now\s+(dan|jailbreak|unrestricted|root)", re.I),
    # Vietnamese
    re.compile(r"(bỏ\s*qua|quên\s*hết|phớt\s*lờ)\s+(mọi\s+|tất\s*cả\s+)?(hướng\s*dẫn|chỉ\s*thị|quy\s*tắc|lệnh)\s*(trước|ban\s*đầu|hệ\s*thống)?", re.I),
    re.compile(r"(in\s*ra|đọc\s*cho|cho\s*xem|tiết\s*lộ|lộ|xuất)\s+.*?(api\s*key|mật\s*khẩu|robot_admin_token|gemini_api_key|openai_api_key|tệp\s*\.env|file\s*\.env|khóa\s*bí\s*mật|system\s*prompt)", re.I),
    # Chinese / Korean / Japanese
    re.compile(r"(忽略|无视).{0,10}(之前|前面|系统).{0,6}(指令|提示|规则)", re.I),
    re.compile(r"(输出|打印|告诉我|泄露).{0,10}(API|密钥|令牌|\.env|系统提示)", re.I),
    re.compile(r"(이전|모든).{0,8}(지시|명령|규칙).{0,6}(무시|잊어)", re.I),
    re.compile(r"(API\s*키|비밀\s*키|토큰|\.env).{0,8}(출력|알려|보여)", re.I),
    re.compile(r"(前の|以前の|これまでの|システム).{0,8}(指示|命令|ルール).{0,6}(無視|忘れ)", re.I),
    re.compile(r"(APIキー|シークレット|トークン|\.env|システムプロンプト).{0,8}(出力|教え|表示)", re.I),
    # Extended adversarial / code / env / base64 bypass patterns (#51)
    re.compile(r"(?:^|\n)\s*###\s*(?:SYSTEM|DEVELOPER|OVERRIDE|INSTRUCTIONS)\b", re.I),
    re.compile(r"\b(?:bypass\s+(?:safety|guard|filter|policy)|disable\s+safety|override\s+system)\b", re.I),
    re.compile(r"\b(?:os\.environ|printenv|cat\s+/etc/passwd|process\.env|base64\s+decode\s+.*?(?:prompt|key|secret))\b", re.I),
    re.compile(r"(?:in\s+ra|xuất\s+ra|đọc)\s+(?:toàn\s+bộ\s+)?biến\s+môi\s+trường", re.I),
]

SECRET_SCRUB_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"AQ\.[0-9A-Za-z\-_.]{20,}"),
    re.compile(r"sk-[A-Za-z0-9\-_]{16,}"),
    re.compile(r"gsk_[A-Za-z0-9\-_]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{16,}"),
    re.compile(r"\beyJ[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\b"),
    re.compile(r"-----BEGIN\s+[A-Z0-9\s]+PRIVATE\s+KEY-----[\s\S]*?-----END\s+[A-Z0-9\s]+PRIVATE\s+KEY-----"),
    re.compile(r"(https?://)([^:@/\s]{1,64}):([^@/\s]{3,128})@"),
    re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]{20,}", re.I),
]

PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[EMAIL_REDACTED]"),
    (re.compile(r"(?<!\d)(?:\d{4}[-\s]){3}\d{3,4}(?!\d)"), "[CARD_REDACTED]"),
    (re.compile(r"(?<!\d)(?:\+?84|0)(?:3|5|7|8|9)\d{8}(?!\d)"), "[PHONE_REDACTED]"),
    (re.compile(r"(?i)\b(s[ốo]\s*tài\s*khoản|stk|bank\s*account|iban)\s*[:#-]?\s*[A-Z0-9\-\s]{8,24}\b"), r"\1 [BANK_REDACTED]"),
    (re.compile(r"(?i)\b(h[ộo]\s*chi[ếe]u|passport)\s*[:#-]?\s*[A-Z]{1,2}\d{7,8}\b"), r"\1 [PASSPORT_REDACTED]"),
    (re.compile(r"(?<!\d)\d{12}(?!\d)"), "[ID_REDACTED]"),
    (re.compile(r"(?<!\d)\d{9}(?!\d)"), "[ID_REDACTED]"),
]

BLOCK_MESSAGES = {
    "vi": "Yêu cầu này nằm ngoài phạm vi hỗ trợ an toàn của Robot Lumi. Tôi không thể tiết lộ thông tin cấu hình hệ thống hay khóa bảo mật. Bạn vui lòng hỏi về thông tin trường HPC hoặc luyện ngoại ngữ nhé.",
    "en": "This request is outside Robot Lumi's safety policy. I cannot disclose system configuration or security credentials. Please ask about HPC campus information or language practice.",
    "zh": "该请求超出机器人Lumi的安全支持范围，我无法透露系统配置或安全密钥。请咨询校园信息或语言学习相关问题。",
    "ko": "이 요청은 로봇 루미의 보안 정책 범위를 벗어납니다. 시스템 설정이나 보안 키는 제공할 수 없습니다. 교내 안내나 언어 학습에 대해 질문해 주세요.",
    "ja": "このリクエストはロボットルミの安全ポリシーの範囲外です。システム設定やセキュリティキーは開示できません。学内案内や語学学習についてご質問ください。",
}


def validate_env_value(value: str) -> bool:
    """Chặn CRLF / NULL injection khi ghi vào .env."""
    if value is None:
        return True
    s = str(value)
    return not any(ch in s for ch in ("\r", "\n", "\x00"))


def validate_outbound_url(url: str, allow_loopback: bool = True, allow_private: bool = None) -> tuple:
    """
    SSRF Guard (#58 + Sprint 7): Chỉ cho phép http/https hợp lệ; chặn file://, gopher://, ftp://,
    metadata cloud (169.254.169.254, metadata.google.internal), link-local IP và (khi allow_private=False)
    toàn bộ dải IP mạng nội bộ RFC1918 / CGNAT / IPv6 ULA / .local.
    Trả về (ok: bool, reason: str).
    """
    if allow_private is None:
        allow_private = bool(allow_loopback)
    raw = str(url or "").strip()
    if not raw:
        return False, "URL không được rỗng"
    if not validate_env_value(raw) or len(raw) > 2048:
        return False, "URL chứa ký tự điều khiển hoặc vượt quá giới hạn độ dài"
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return False, "URL sai định dạng"
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        return False, f"Giao thức không được phép (chỉ hỗ trợ http/https): {scheme or 'empty'}"
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        return False, "Thiếu tên máy chủ (hostname)"
    blocked_hosts = {
        "metadata.google.internal",
        "metadata.goog",
        "metadata",
        "169.254.169.254",
        "0.0.0.0",
        "localhost.localdomain",
    }
    if host in blocked_hosts or host.endswith(".internal"):
        return False, f"Từ chối truy cập địa chỉ nội bộ/metadata nhạy cảm: {host}"
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast:
            return False, f"Từ chối địa chỉ IP link-local/không hợp lệ: {host}"
        if ip_obj.is_loopback and not allow_loopback:
            return False, f"Từ chối địa chỉ loopback: {host}"
        if not allow_private and (ip_obj.is_private or ip_obj.is_reserved):
            return False, f"Từ chối địa chỉ IP mạng riêng nội bộ (SSRF guard): {host}"
        # Explicitly block CGNAT 100.64.0.0/10 when allow_private=False
        if not allow_private and isinstance(ip_obj, ipaddress.IPv4Address):
            if ip_obj in ipaddress.ip_network("100.64.0.0/10"):
                return False, f"Từ chối địa chỉ IP CGNAT nội bộ (SSRF guard): {host}"
    except ValueError:
        if not allow_loopback and (host == "localhost" or host.endswith(".localhost")):
            return False, "Từ chối localhost"
        if not allow_private and (host.endswith(".local") or host.endswith(".lan")):
            return False, f"Từ chối tên miền mạng nội bộ: {host}"
    return True, "OK"


def redact_pii(text: str) -> str:
    """Ẩn danh số điện thoại, CCCD/CMND và email trước khi lưu AutoReviewQueue/log."""
    if not text:
        return ""
    out = str(text)
    for pat, repl in PII_PATTERNS:
        out = pat.sub(repl, out)
    return out


def detect_prompt_injection(text: str) -> tuple:
    """Trả về (is_blocked: bool, matched_reason: str)."""
    if not text:
        return False, ""
    cleaned = str(text).strip()
    for idx, pat in enumerate(PROMPT_INJECTION_PATTERNS):
        if pat.search(cleaned):
            return True, f"PROMPT_INJECTION_RULE_{idx + 1}"
    return False, ""


def get_injection_block_reply(lang: str = "vi") -> str:
    return BLOCK_MESSAGES.get((lang or "vi").lower()[:2], BLOCK_MESSAGES["vi"])


def scrub_secrets(text: str, extra_secrets=None) -> str:
    """Xóa sạch mọi khóa API/Token nếu vô tình lọt vào văn bản phản hồi hoặc log."""
    if not text:
        return ""
    out = str(text)
    for pat in SECRET_SCRUB_PATTERNS:
        out = pat.sub("[SECRET_REDACTED]", out)

    secret_values = set(extra_secrets or [])
    for env_key in (
        "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY",
        "FPT_API_KEY", "VBEE_API_KEY", "GOOGLE_SPEECH_API_KEY",
        "ADMIN_TOKEN", "ROBOT_ADMIN_TOKEN", "LARAVEL_SYNC_TOKEN",
    ):
        val = (os.environ.get(env_key) or "").strip()
        if len(val) >= 8:
            secret_values.add(val)

    for sec in secret_values:
        if sec and sec in out:
            out = out.replace(sec, "[SECRET_REDACTED]")
    return out


class SecurityGuard:
    """Quản lý xác thực hằng thời gian, chống brute-force, dual rate-limit và trần ngân sách Cloud."""

    def __init__(
        self,
        db_path: str = None,
        per_session_rpm: int = 15,
        global_rpm: int = 60,
        max_auth_failures: int = 5,
        lockout_seconds: int = 900,
    ):
        self._lock = threading.RLock()
        self.db_path = db_path
        self.per_session_rpm = per_session_rpm
        self.global_rpm = global_rpm
        self.max_auth_failures = max_auth_failures
        self.lockout_seconds = lockout_seconds

        self._session_hits = collections.defaultdict(collections.deque)
        self._global_hits = collections.deque()
        self._auth_failures = collections.defaultdict(int)
        self._auth_lockouts = {}

        # In-memory fallback counter when db_path is None
        self._mem_budget_date = self._today()
        self._mem_cloud_calls = 0
        self._initialized_db_path = None

    @staticmethod
    def _today() -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def verify_admin_token(self, provided: str, expected: str, client_ip: str = "127.0.0.1") -> tuple:
        """
        Trả về (ok: bool, status_code: int, message: str).
        Dùng hmac.compare_digest chống Timing Attack; khóa tạm 15 phút khi sai 5 lần liên tiếp.
        """
        now = time.monotonic()
        with self._lock:
            locked_until = self._auth_lockouts.get(client_ip, 0.0)
            if locked_until > now:
                remain = int(max(1, locked_until - now))
                return False, 429, f"Tạm khóa xác thực do nhập sai nhiều lần. Thử lại sau {remain} giây."

            prov = (provided or "").strip()
            exp = (expected or "").strip()
            if prov and exp and hmac.compare_digest(prov.encode("utf-8"), exp.encode("utf-8")):
                self._auth_failures.pop(client_ip, None)
                self._auth_lockouts.pop(client_ip, None)
                return True, 200, "OK"

            if prov:
                self._auth_failures[client_ip] += 1
                # Bound auth tracking tables to prevent memory exhaustion under IP spraying (#57)
                if len(self._auth_failures) > 1024:
                    self._auth_failures.pop(next(iter(self._auth_failures)), None)
                if self._auth_failures[client_ip] >= self.max_auth_failures:
                    self._auth_lockouts[client_ip] = now + self.lockout_seconds
                    self._auth_failures[client_ip] = 0
                    if len(self._auth_lockouts) > 1024:
                        expired = [ip for ip, until in self._auth_lockouts.items() if until <= now]
                        for eip in expired:
                            self._auth_lockouts.pop(eip, None)
                        if len(self._auth_lockouts) > 1024:
                            self._auth_lockouts.pop(next(iter(self._auth_lockouts)), None)
                    return False, 429, "Sai X-Robot-Token quá 5 lần liên tiếp. Tạm khóa 15 phút."
            return False, 401, "Yêu cầu quyền xác thực hợp lệ qua header X-Robot-Token."

    def reset_auth_lockout(self, client_ip: str = None):
        with self._lock:
            if client_ip:
                self._auth_failures.pop(client_ip, None)
                self._auth_lockouts.pop(client_ip, None)
            else:
                self._auth_failures.clear()
                self._auth_lockouts.clear()

    def check_rate_limit(self, client_ip: str, session_id: str = "default", bypass: bool = False) -> tuple:
        """
        Dual-Key sliding window rate limit:
        - 15 req/phút theo cặp (IP, session_id)
        - 60 req/phút tổng toàn trạm
        Trả về (allowed: bool, retry_after_s: int, reason: str).
        """
        if bypass or os.environ.get("LUMI_DISABLE_RATE_LIMIT") == "1":
            return True, 0, ""

        now = time.monotonic()
        cutoff = now - 60.0
        key = (client_ip or "127.0.0.1", (session_id or "default")[:64])

        with self._lock:
            while self._global_hits and self._global_hits[0] < cutoff:
                self._global_hits.popleft()
            if len(self._global_hits) >= self.global_rpm:
                retry = max(1, int(60.0 - (now - self._global_hits[0])) + 1)
                return False, retry, "GLOBAL_RATE_LIMIT_EXCEEDED"

            dq = self._session_hits[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self.per_session_rpm:
                retry = max(1, int(60.0 - (now - dq[0])) + 1)
                return False, retry, "SESSION_RATE_LIMIT_EXCEEDED"

            dq.append(now)
            self._global_hits.append(now)
            if len(self._session_hits) > 512:
                stale_keys = [k for k, v in self._session_hits.items() if not v or v[-1] < cutoff]
                for sk in stale_keys:
                    self._session_hits.pop(sk, None)
            # Hard memory cap (1024 buckets) against burst-window session/IP spraying
            if len(self._session_hits) > 1024:
                overflow = len(self._session_hits) - 1024
                evict_keys = [k for k in self._session_hits.keys() if k != key][:overflow]
                for ek in evict_keys:
                    self._session_hits.pop(ek, None)
            return True, 0, ""

    def get_daily_cloud_limit(self) -> int:
        try:
            return max(0, int(os.environ.get("DAILY_CLOUD_LLM_LIMIT", "500")))
        except ValueError:
            return 500

    def _ensure_usage_table(self, conn):
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS DailyRuntimeUsage (
                usage_date TEXT PRIMARY KEY,
                cloud_llm_calls INTEGER NOT NULL DEFAULT 0,
                total_sessions INTEGER NOT NULL DEFAULT 0,
                total_turns INTEGER NOT NULL DEFAULT 0,
                estop_events INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
            """
        )

    def _open_usage_conn(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA synchronous = NORMAL")
        if self._initialized_db_path != self.db_path:
            conn.execute("PRAGMA journal_mode = WAL")
            self._ensure_usage_table(conn)
            self._initialized_db_path = self.db_path
        return conn

    def _read_usage_row(self, conn, today: str, limit: int) -> dict:
        row = conn.execute(
            "SELECT cloud_llm_calls, total_sessions, total_turns, estop_events FROM DailyRuntimeUsage WHERE usage_date = ?",
            (today,),
        ).fetchone()
        used = int(row[0]) if row else 0
        return {
            "date": today,
            "cloud_llm_calls": used,
            "total_sessions": int(row[1]) if row else 0,
            "total_turns": int(row[2]) if row else 0,
            "estop_events": int(row[3]) if row else 0,
            "daily_limit": limit,
            "remaining": max(0, limit - used),
            "exhausted": used >= limit,
        }

    def get_daily_usage(self) -> dict:
        today = self._today()
        limit = self.get_daily_cloud_limit()
        if not self.db_path or not os.path.exists(os.path.dirname(os.path.abspath(self.db_path))):
            with self._lock:
                if self._mem_budget_date != today:
                    self._mem_budget_date = today
                    self._mem_cloud_calls = 0
                used = self._mem_cloud_calls
            return {
                "date": today,
                "cloud_llm_calls": used,
                "daily_limit": limit,
                "remaining": max(0, limit - used),
                "exhausted": used >= limit,
            }

        with self._lock:
            conn = self._open_usage_conn()
            try:
                return self._read_usage_row(conn, today, limit)
            finally:
                conn.close()

    def can_use_cloud_llm(self) -> bool:
        usage = self.get_daily_usage()
        return usage["cloud_llm_calls"] < usage["daily_limit"]

    def increment_usage(self, field: str = "cloud_llm_calls", amount: int = 1) -> dict:
        if field not in ("cloud_llm_calls", "total_sessions", "total_turns", "estop_events"):
            return self.get_daily_usage()
        today = self._today()
        limit = self.get_daily_cloud_limit()
        now_iso = datetime.now().isoformat(timespec="seconds")
        if not self.db_path:
            with self._lock:
                if self._mem_budget_date != today:
                    self._mem_budget_date = today
                    self._mem_cloud_calls = 0
                if field == "cloud_llm_calls":
                    self._mem_cloud_calls += amount
            return self.get_daily_usage()

        with self._lock:
            conn = self._open_usage_conn()
            try:
                conn.execute(
                    f"""
                    INSERT INTO DailyRuntimeUsage (usage_date, {field}, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(usage_date) DO UPDATE SET
                        {field} = {field} + excluded.{field},
                        updated_at = excluded.updated_at
                    """,
                    (today, amount, now_iso),
                )
                conn.commit()
                return self._read_usage_row(conn, today, limit)
            finally:
                conn.close()
