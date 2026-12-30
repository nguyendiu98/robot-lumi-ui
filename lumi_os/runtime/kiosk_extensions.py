#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Isolated Runtime Extensions for Approved Prompt B Features (Offline Status, Feedback, Handoff)."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import glob
import hashlib
import os
import secrets
import sqlite3
import threading


OFFLINE_HERO_LABELS = {
    "ONLINE_HYBRID": {
        "vi": "5 ngôn ngữ · Trực tuyến",
        "en": "5 Languages · Online AI",
        "zh": "5种语言 · 在线智能",
        "ko": "5개 국어 · 온라인 AI",
        "ja": "5言語対応 · オンラインAI",
    },
    "LOCAL_LLM": {
        "vi": "5 ngôn ngữ · AI Cục bộ",
        "en": "5 Languages · Local AI",
        "zh": "5种语言 · 本地模型",
        "ko": "5개 국어 · 로컬 AI",
        "ja": "5言語対応 · ローカルAI",
    },
    "OFFLINE_AUTONOMOUS": {
        "vi": "5 ngôn ngữ · Tự chủ Ngoại tuyến",
        "en": "5 Languages · Offline Ready",
        "zh": "5种语言 · 离线自主",
        "ko": "5개 국어 · 오프라인 자율",
        "ja": "5言語対応 · オフライン自律",
    },
}


def build_offline_status_snapshot(supervisor, kb_entries_count: int = 0) -> dict:
    """Build deterministic read-only offline/online readiness snapshot for Chat & Kiosk."""
    caps = {}
    if supervisor is not None and hasattr(supervisor, "discover_capabilities"):
        try:
            caps = supervisor.discover_capabilities(force_refresh=False) or {}
        except Exception:
            caps = {}

    kb_csv_path = getattr(supervisor, "kb_csv_path", "") if supervisor is not None else ""
    audio_fixed_dir = getattr(supervisor, "audio_fixed_dir", "") if supervisor is not None else ""
    kb_seed_ready = bool(kb_csv_path and os.path.isfile(kb_csv_path))
    fixed_wav_count = len(glob.glob(os.path.join(audio_fixed_dir, "*.wav"))) if audio_fixed_dir else 0

    cloud_ready = bool((caps.get("cloud_llm") or {}).get("ready"))
    local_llm_ready = bool((caps.get("local_llm") or {}).get("ready"))
    offline_ready = bool(kb_seed_ready and fixed_wav_count >= 5)

    if cloud_ready:
        mode = "ONLINE_HYBRID"
    elif local_llm_ready:
        mode = "LOCAL_LLM"
    else:
        mode = "OFFLINE_AUTONOMOUS"

    return {
        "success": True,
        "mode": mode,
        "cloud_ready": cloud_ready,
        "local_llm_ready": local_llm_ready,
        "offline_ready": offline_ready,
        "kb_seed_ready": kb_seed_ready,
        "kb_entries_count": max(0, int(kb_entries_count or 0)),
        "fixed_wav_count": fixed_wav_count,
        "supported_languages": ["vi", "en", "zh", "ko", "ja"],
        "labels": dict(OFFLINE_HERO_LABELS[mode]),
    }


ESTOP_ESCALATION_MESSAGES = {
    "vi": {
        "banner": "Khóa an toàn khẩn cấp đang kích hoạt — Động cơ và micro đã ngắt. Hệ thống đã ghi nhận và gửi cảnh báo tới nhân viên trực.",
        "unlock_btn": "Mở khóa an toàn",
    },
    "en": {
        "banner": "Emergency E-STOP locked — Motors and microphone halted. On-duty staff have been notified automatically.",
        "unlock_btn": "Release Safety Lock",
    },
    "zh": {
        "banner": "紧急安全锁已启动 — 电机与麦克风已断开，系统已自动通知值班人员。",
        "unlock_btn": "解除安全锁定",
    },
    "ko": {
        "banner": "비상 안전 잠금 작동 중 — 모터와 마이크가 차단되었으며 담당 직원에게 알림이 전송되었습니다.",
        "unlock_btn": "안전 잠금 해제",
    },
    "ja": {
        "banner": "緊急安全ロック作動中 — モーターとマイクを遮断し、担当スタッフへ自動通知しました。",
        "unlock_btn": "安全ロック解除",
    },
}


def build_estop_escalation_notice(lang: str = "vi", event_id: str = "") -> dict:
    """Return 5-language safety escalation confirmation payload for E-STOP triggers."""
    code = str(lang or "vi").strip().lower()[:2]
    if code not in ESTOP_ESCALATION_MESSAGES:
        code = "vi"
    msg = ESTOP_ESCALATION_MESSAGES[code]
    return {
        "staff_notified": True,
        "event_id": str(event_id or ""),
        "lang": code,
        "banner_text": msg["banner"],
        "unlock_label": msg["unlock_btn"],
        "i18n": {k: dict(v) for k, v in ESTOP_ESCALATION_MESSAGES.items()},
    }


VALID_LANGS = {"vi", "en", "zh", "ko", "ja"}
VALID_MODES = {"qa", "pronounce", "roleplay", "translate"}


class SessionFeedbackStore:
    """Zero-PII SQLite store for 1-tap session ratings (P0 #6) with UNIQUE idempotency_key."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._schema_ready = False
        self._salt = "lumi_zero_pii_feedback_v10"

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=8.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection) -> None:
        if self._schema_ready:
            return
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS SessionFeedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_hash TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                lang TEXT NOT NULL DEFAULT 'vi',
                mode TEXT NOT NULL DEFAULT 'qa',
                source TEXT NOT NULL DEFAULT 'web',
                idempotency_key TEXT UNIQUE,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        self._schema_ready = True

    def _hash_session(self, session_id: str) -> str:
        raw = str(session_id or "").strip() or secrets.token_hex(8)
        return hashlib.sha256(f"{self._salt}:{raw}".encode("utf-8")).hexdigest()[:24]

    def record_feedback(
        self,
        session_id: str,
        rating: int,
        lang: str = "vi",
        mode: str = "qa",
        source: str = "web",
        idempotency_key: str = "",
    ) -> dict:
        try:
            score = int(rating)
        except (TypeError, ValueError) as exc:
            raise ValueError("Rating must be an integer between 1 and 5") from exc
        if isinstance(rating, bool) or score < 1 or score > 5:
            raise ValueError("Rating must be between 1 and 5")

        safe_lang = str(lang or "vi").strip().lower()[:2]
        if safe_lang not in VALID_LANGS:
            safe_lang = "vi"
        safe_mode = str(mode or "qa").strip().lower()[:16]
        if safe_mode not in VALID_MODES:
            safe_mode = "qa"
        safe_src = "kiosk" if str(source or "").strip().lower() == "kiosk" else "web"
        s_hash = self._hash_session(session_id)
        idem = str(idempotency_key or "").strip()[:80] or f"fb_{s_hash}"
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                self._ensure_schema(conn)
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO SessionFeedback
                        (session_hash, rating, lang, mode, source, idempotency_key, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (s_hash, score, safe_lang, safe_mode, safe_src, idem, now_iso),
                )
                conn.commit()
                duplicate = cur.rowcount == 0
                row = conn.execute(
                    "SELECT id, session_hash, rating, lang, mode, source, created_at FROM SessionFeedback WHERE idempotency_key = ?",
                    (idem,),
                ).fetchone()
            finally:
                conn.close()

        return {
            "success": True,
            "duplicate": duplicate,
            "item": dict(row) if row else {"session_hash": s_hash, "rating": score},
        }

    def get_summary(self, limit: int = 20) -> dict:
        cap = max(1, min(100, int(limit or 20)))
        with self._lock:
            conn = self._connect()
            try:
                self._ensure_schema(conn)
                rows = conn.execute(
                    "SELECT rating FROM SessionFeedback"
                ).fetchall()
                recent = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT id, session_hash, rating, lang, mode, source, created_at FROM SessionFeedback ORDER BY id DESC LIMIT ?",
                        (cap,),
                    ).fetchall()
                ]
            finally:
                conn.close()

        total = len(rows)
        dist = {str(k): 0 for k in range(1, 6)}
        sum_pts = 0
        for r in rows:
            val = int(r["rating"])
            sum_pts += val
            dist[str(val)] = dist.get(str(val), 0) + 1
        avg_val = (
            float((Decimal(sum_pts) / Decimal(total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if total > 0
            else 0.0
        )
        return {
            "success": True,
            "total": total,
            "avg_rating": avg_val,
            "distribution": dist,
            "items": recent,
        }


HANDOFF_CONFIRM_I18N = {
    "vi": "Đã gửi yêu cầu #{code} tới bàn trực. Nhân viên hỗ trợ sẽ tới ngay.",
    "en": "Support request #{code} sent. A staff member will assist you shortly.",
    "zh": "人工协助请求 #{code} 已发送，工作人员将尽快为您服务。",
    "ko": "직원 지원 요청 #{code}이 접수되었습니다. 곧 안내해 드리겠습니다.",
    "ja": "スタッフ呼出リクエスト #{code} を送信しました。まもなく参ります。",
}


class HandoffTicketStore:
    """Offline-first SQLite queue for Human Staff Handoff tickets (P0 #1) with CSPRNG codes."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._schema_ready = False

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=8.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection) -> None:
        if self._schema_ready:
            return
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS HandoffTickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_code TEXT NOT NULL UNIQUE,
                reason TEXT NOT NULL,
                lang TEXT NOT NULL DEFAULT 'vi',
                location TEXT NOT NULL DEFAULT 'Sảnh HPC',
                status TEXT NOT NULL DEFAULT 'OPEN',
                idempotency_key TEXT UNIQUE,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        self._schema_ready = True

    def create_ticket(
        self,
        reason: str = "",
        lang: str = "vi",
        location: str = "Sảnh HPC",
        idempotency_key: str = "",
    ) -> dict:
        safe_lang = str(lang or "vi").strip().lower()[:2]
        if safe_lang not in VALID_LANGS:
            safe_lang = "vi"
        clean_reason = " ".join(str(reason or "").split())[:240] or "Yêu cầu nhân viên hỗ trợ trực tiếp"
        clean_loc = " ".join(str(location or "").split())[:80] or "Sảnh HPC"
        ticket_code = f"HO-{secrets.token_hex(3).upper()}"
        idem = str(idempotency_key or "").strip()[:80] or f"ho_{secrets.token_hex(8)}"
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                self._ensure_schema(conn)
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO HandoffTickets
                        (ticket_code, reason, lang, location, status, idempotency_key, created_at)
                    VALUES (?, ?, ?, ?, 'OPEN', ?, ?)
                    """,
                    (ticket_code, clean_reason, safe_lang, clean_loc, idem, now_iso),
                )
                conn.commit()
                duplicate = cur.rowcount == 0
                row = conn.execute(
                    "SELECT id, ticket_code, reason, lang, location, status, created_at FROM HandoffTickets WHERE idempotency_key = ?",
                    (idem,),
                ).fetchone()
            finally:
                conn.close()

        item = dict(row) if row else {
            "ticket_code": ticket_code,
            "reason": clean_reason,
            "lang": safe_lang,
            "location": clean_loc,
            "status": "OPEN",
            "created_at": now_iso,
        }
        tpl = HANDOFF_CONFIRM_I18N.get(safe_lang, HANDOFF_CONFIRM_I18N["vi"])
        return {
            "success": True,
            "duplicate": duplicate,
            "ticket": item,
            "message": tpl.format(code=item["ticket_code"]),
        }

    def list_tickets(self, status: str = "", limit: int = 30) -> dict:
        cap = max(1, min(100, int(limit or 30)))
        st_filter = str(status or "").strip().upper()
        with self._lock:
            conn = self._connect()
            try:
                self._ensure_schema(conn)
                if st_filter in {"OPEN", "RESOLVED"}:
                    rows = conn.execute(
                        "SELECT id, ticket_code, reason, lang, location, status, created_at FROM HandoffTickets WHERE status = ? ORDER BY id DESC LIMIT ?",
                        (st_filter, cap),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT id, ticket_code, reason, lang, location, status, created_at FROM HandoffTickets ORDER BY id DESC LIMIT ?",
                        (cap,),
                    ).fetchall()
            finally:
                conn.close()
        items = [dict(r) for r in rows]
        return {"success": True, "total": len(items), "items": items}



