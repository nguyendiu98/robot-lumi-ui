#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/productivity.py
Smart Reminders, Timers & Countdown Alarms Engine for Robot LUMI OS v10.0.

Capabilities:
- Natural Vietnamese & English voice command parsing for timers, countdowns,
  clock-time reminders, listing active alarms, and canceling by keyword/ID/all.
- SQLite-persisted storage (WAL mode, thread-safe) surviving restarts.
- Background due-checker callback hook publishing real-time SSE `reminder_due`
  alerts to connected Web HMI clients.
- Strict non-hijacking guards so temporal queries, repeat-last-reply commands,
  or number counting are never misrouted.
"""
import math
import os
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

try:
    from lumi_os.runtime.security import scrub_secrets
except ImportError:
    def scrub_secrets(text, extra_secrets=None):
        return str(text or "")


VN_TZ = timezone(timedelta(hours=7))


def format_duration_human(seconds: float, lang: str = "vi") -> str:
    """Format a duration in seconds into natural Vietnamese or English speech."""
    total = max(0, int(round(float(seconds or 0))))
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    parts = []
    if lang == "en":
        if days:
            parts.append(f"{days} {'day' if days == 1 else 'days'}")
        if hours:
            parts.append(f"{hours} {'hour' if hours == 1 else 'hours'}")
        if mins:
            parts.append(f"{mins} {'minute' if mins == 1 else 'minutes'}")
        if secs or not parts:
            parts.append(f"{secs} {'second' if secs == 1 else 'seconds'}")
        return " ".join(parts)
    if days:
        parts.append(f"{days} ngày")
    if hours:
        parts.append(f"{hours} giờ")
    if mins:
        parts.append(f"{mins} phút")
    if secs or not parts:
        parts.append(f"{secs} giây")
    return " ".join(parts)


class ReminderTimerManager:
    """Thread-safe SQLite-backed Reminders, Timers & Countdown Alarms Manager."""

    MIN_DURATION_SEC = 3
    MAX_DURATION_SEC = 30 * 86400

    # Strict exclusions so repeat/temporal/music/counting utterances are never hijacked
    _NON_REMINDER_PHRASES = (
        "nhac lai cau",
        "nhac lai di",
        "nhac lai giup",
        "nhac lai lan",
        "nhac lai cho",
        "hay nhac lai",
        "vua noi gi",
        "dem so tu",
        "dem tu 1",
        "mo bai",
        "bat nhac",
        "phat nhac",
        "ngay nay tuan sau",
        "hom nay la thu",
        "may gio roi",
        "bay gio la may gio",
        "con bao nhieu ngay nua den",
    )

    def __init__(self, db_path: str = None):
        self._lock = threading.RLock()
        if db_path:
            self.db_path = db_path
        else:
            from lumi_os.paths import DB_PATH
            self.db_path = DB_PATH
        self._stop_event = threading.Event()
        self._watcher_thread = None
        self._on_due_callbacks = []
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _init_schema(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS Reminders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL DEFAULT 'default_session',
                        kind TEXT NOT NULL DEFAULT 'reminder',
                        label TEXT NOT NULL DEFAULT 'Hẹn giờ',
                        trigger_at REAL NOT NULL,
                        trigger_iso TEXT NOT NULL,
                        duration_sec REAL,
                        lang TEXT NOT NULL DEFAULT 'vi',
                        status TEXT NOT NULL DEFAULT 'ACTIVE',
                        created_at TEXT NOT NULL,
                        triggered_at TEXT
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_reminders_status_trigger ON Reminders(status, trigger_at)"
                )
                conn.commit()
            finally:
                conn.close()

    def register_due_callback(self, callback):
        if callable(callback):
            with self._lock:
                if callback not in self._on_due_callbacks:
                    self._on_due_callbacks.append(callback)

    # ------------------------------------------------------------------
    # CRUD Operations
    # ------------------------------------------------------------------

    def create_reminder(
        self,
        label: str,
        trigger_at: float,
        kind: str = "reminder",
        duration_sec: float = None,
        session_id: str = "default_session",
        lang: str = "vi",
        now_ts: float = None,
    ) -> dict:
        if isinstance(trigger_at, bool) or (now_ts is not None and isinstance(now_ts, bool)):
            raise ValueError("Thời gian hẹn không hợp lệ.")
        now_ref = float(now_ts) if now_ts is not None else time.time()
        trig_ts = float(trigger_at)
        if not math.isfinite(now_ref) or not math.isfinite(trig_ts):
            raise ValueError("Thời gian hẹn phải là giá trị số hữu hạn.")
        delta = trig_ts - now_ref
        if delta < self.MIN_DURATION_SEC:
            raise ValueError(f"Thời gian hẹn phải lớn hơn hoặc bằng {self.MIN_DURATION_SEC} giây.")
        if delta > self.MAX_DURATION_SEC:
            raise ValueError("Thời gian hẹn không được vượt quá 30 ngày.")

        clean_kind = "timer" if str(kind or "").lower() == "timer" else "reminder"
        clean_lang = (str(lang or "vi").strip().lower()[:2]) or "vi"
        default_lbl = (
            ("Timer" if clean_lang == "en" else "Hẹn giờ")
            if clean_kind == "timer"
            else ("Reminder" if clean_lang == "en" else "Nhắc nhở")
        )
        clean_label = scrub_secrets(str(label or "").strip())[:160] or default_lbl
        trig_dt = datetime.fromtimestamp(trig_ts, tz=VN_TZ)
        trig_iso = trig_dt.isoformat(timespec="seconds")
        created_iso = datetime.fromtimestamp(now_ref, tz=VN_TZ).isoformat(timespec="seconds")
        dur_val = round(float(duration_sec if duration_sec is not None else delta), 2)

        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO Reminders (
                        session_id, kind, label, trigger_at, trigger_iso,
                        duration_sec, lang, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?)
                    """,
                    (
                        str(session_id or "default_session")[:64],
                        clean_kind,
                        clean_label,
                        trig_ts,
                        trig_iso,
                        dur_val,
                        clean_lang,
                        created_iso,
                    ),
                )
                rid = cur.lastrowid
                conn.commit()
                row = conn.execute("SELECT * FROM Reminders WHERE id = ?", (rid,)).fetchone()
                return self._row_to_dict(row, now_ts=now_ref)
            finally:
                conn.close()

    def _row_to_dict(self, row, now_ts: float = None) -> dict:
        if row is None:
            return {}
        now_ref = float(now_ts) if now_ts is not None else time.time()
        rem_sec = max(0.0, round(float(row["trigger_at"]) - now_ref, 1)) if row["status"] == "ACTIVE" else 0.0
        trig_dt = datetime.fromtimestamp(float(row["trigger_at"]), tz=VN_TZ)
        return {
            "id": int(row["id"]),
            "session_id": row["session_id"],
            "kind": row["kind"],
            "label": row["label"],
            "trigger_at": float(row["trigger_at"]),
            "trigger_iso": row["trigger_iso"],
            "trigger_time_str": trig_dt.strftime("%H:%M:%S %d/%m/%Y"),
            "duration_sec": row["duration_sec"],
            "remaining_sec": rem_sec,
            "remaining_human": format_duration_human(rem_sec, lang=row["lang"] or "vi"),
            "lang": row["lang"],
            "status": row["status"],
            "created_at": row["created_at"],
            "triggered_at": row["triggered_at"],
        }

    def list_reminders(
        self,
        status: str = "ACTIVE",
        session_id: str = None,
        limit: int = 50,
        now_ts: float = None,
    ) -> list:
        lim = max(1, min(int(limit or 50), 200))
        st = str(status or "ACTIVE").strip().upper()
        now_ref = float(now_ts) if now_ts is not None else time.time()
        with self._lock:
            conn = self._connect()
            try:
                clauses = []
                params = []
                if st != "ALL":
                    clauses.append("status = ?")
                    params.append(st)
                if session_id:
                    clauses.append("session_id = ?")
                    params.append(str(session_id)[:64])
                where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
                order_sql = "ORDER BY trigger_at ASC" if st == "ACTIVE" else "ORDER BY id DESC"
                rows = conn.execute(
                    f"SELECT * FROM Reminders {where_sql} {order_sql} LIMIT ?",
                    (*params, lim),
                ).fetchall()
                return [self._row_to_dict(r, now_ts=now_ref) for r in rows]
            finally:
                conn.close()

    def cancel_reminder(self, reminder_id: int = None, keyword: str = None, cancel_all: bool = False) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                if cancel_all:
                    cur = conn.execute(
                        "UPDATE Reminders SET status = 'CANCELLED' WHERE status = 'ACTIVE'"
                    )
                    conn.commit()
                    return {"cancelled_count": cur.rowcount, "cancelled_ids": [], "mode": "all"}

                if reminder_id is not None:
                    cur = conn.execute(
                        "UPDATE Reminders SET status = 'CANCELLED' WHERE id = ? AND status = 'ACTIVE'",
                        (int(reminder_id),),
                    )
                    conn.commit()
                    return {
                        "cancelled_count": cur.rowcount,
                        "cancelled_ids": [int(reminder_id)] if cur.rowcount else [],
                        "mode": "id",
                    }

                active_rows = conn.execute(
                    "SELECT * FROM Reminders WHERE status = 'ACTIVE' ORDER BY id DESC"
                ).fetchall()
                if not active_rows:
                    return {"cancelled_count": 0, "cancelled_ids": [], "mode": "none"}

                if keyword:
                    kw_no = strip_accents(keyword.lower().strip())
                    matched = [
                        r for r in active_rows
                        if kw_no and kw_no in strip_accents((r["label"] or "").lower())
                    ]
                    if matched:
                        ids = [int(r["id"]) for r in matched]
                        conn.executemany(
                            "UPDATE Reminders SET status = 'CANCELLED' WHERE id = ?",
                            [(i,) for i in ids],
                        )
                        conn.commit()
                        return {
                            "cancelled_count": len(ids),
                            "cancelled_ids": ids,
                            "cancelled_labels": [r["label"] for r in matched],
                            "mode": "keyword",
                        }

                # Default: cancel the most recently created active reminder/timer
                latest = active_rows[0]
                conn.execute("UPDATE Reminders SET status = 'CANCELLED' WHERE id = ?", (latest["id"],))
                conn.commit()
                return {
                    "cancelled_count": 1,
                    "cancelled_ids": [int(latest["id"])],
                    "cancelled_labels": [latest["label"]],
                    "mode": "latest",
                }
            finally:
                conn.close()

    def snooze_reminder(self, extra_seconds: float, reminder_id: int = None, now_ts: float = None) -> dict:
        """Lùi thời gian kích hoạt của hẹn giờ/nhắc nhở đang hoạt động thêm extra_seconds giây."""
        if isinstance(extra_seconds, bool) or not math.isfinite(float(extra_seconds)):
            raise ValueError("Thời gian hoãn không hợp lệ.")
        add_s = float(extra_seconds)
        if add_s < self.MIN_DURATION_SEC or add_s > self.MAX_DURATION_SEC:
            raise ValueError("Thời gian hoãn phải từ 3 giây đến 30 ngày.")
        now_ref = float(now_ts) if now_ts is not None else time.time()
        with self._lock:
            conn = self._connect()
            try:
                if reminder_id is not None:
                    row = conn.execute(
                        "SELECT * FROM Reminders WHERE id = ? AND status = 'ACTIVE'",
                        (int(reminder_id),),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM Reminders WHERE status = 'ACTIVE' ORDER BY trigger_at ASC LIMIT 1"
                    ).fetchone()
                if not row:
                    return None
                base_ts = max(now_ref, float(row["trigger_at"]))
                new_ts = base_ts + add_s
                if new_ts - now_ref > self.MAX_DURATION_SEC:
                    raise ValueError("Thời gian sau khi hoãn vượt quá giới hạn 30 ngày.")
                new_iso = datetime.fromtimestamp(new_ts, tz=VN_TZ).isoformat(timespec="seconds")
                new_dur = round(float(row["duration_sec"] or 0.0) + add_s, 2)
                conn.execute(
                    "UPDATE Reminders SET trigger_at = ?, trigger_iso = ?, duration_sec = ? WHERE id = ?",
                    (new_ts, new_iso, new_dur, int(row["id"])),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM Reminders WHERE id = ?", (int(row["id"]),)).fetchone()
                return self._row_to_dict(updated, now_ts=now_ref)
            finally:
                conn.close()

    def check_due_now(self, now_ts: float = None) -> list:
        """Atomically mark due ACTIVE reminders as TRIGGERED and fire registered callbacks."""
        now_ref = float(now_ts) if now_ts is not None else time.time()
        now_iso = datetime.fromtimestamp(now_ref, tz=VN_TZ).isoformat(timespec="seconds")
        due_items = []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM Reminders WHERE status = 'ACTIVE' AND trigger_at <= ? ORDER BY trigger_at ASC",
                    (now_ref,),
                ).fetchall()
                if rows:
                    ids = [int(r["id"]) for r in rows]
                    conn.executemany(
                        "UPDATE Reminders SET status = 'TRIGGERED', triggered_at = ? WHERE id = ?",
                        [(now_iso, i) for i in ids],
                    )
                    conn.commit()
                    for r in rows:
                        item = self._row_to_dict(r, now_ts=now_ref)
                        item["status"] = "TRIGGERED"
                        item["triggered_at"] = now_iso
                        item["remaining_sec"] = 0.0
                        due_items.append(item)
            finally:
                conn.close()
            callbacks = list(self._on_due_callbacks)

        for item in due_items:
            for cb in callbacks:
                try:
                    cb(item)
                except Exception:
                    pass
        return due_items

    def start_background(self, poll_interval_s: float = 1.0, on_due=None):
        if on_due is not None:
            self.register_due_callback(on_due)
        if self._watcher_thread and self._watcher_thread.is_alive():
            return
        self._stop_event.clear()

        def _loop():
            while not self._stop_event.wait(max(0.25, float(poll_interval_s))):
                try:
                    self.check_due_now()
                except Exception:
                    pass

        self._watcher_thread = threading.Thread(
            target=_loop, daemon=True, name="lumi-reminder-watcher"
        )
        self._watcher_thread.start()

    def stop_background(self):
        self._stop_event.set()

    # ------------------------------------------------------------------
    # Natural Language Intent Detection & Parsing (VI & EN)
    # ------------------------------------------------------------------

    @classmethod
    def _extract_duration_seconds(cls, lower_no: str) -> tuple:
        """Extract relative duration (seconds, matched_span_text) from Vietnamese/English text."""
        total = 0.0
        matched_spans = []
        unit_patterns = [
            (r"(\d+(?:[.,]\d+)?)\s*(?:tieng|gio|hours?|hrs?|h)\b", 3600.0),
            (r"(\d+(?:[.,]\d+)?)\s*(?:phut|minutes?|mins?|m)\b", 60.0),
            (r"(\d+(?:[.,]\d+)?)\s*(?:giay|seconds?|secs?|s)\b", 1.0),
        ]
        # Avoid matching clock times like "14h30" or "7h sang" as durations
        cleaned = re.sub(r"\b\d{1,2}\s*[:h]\s*\d{2}\b", " ", lower_no)
        cleaned = re.sub(r"\bluc\s+\d{1,2}\s*(?:gio|h)\b", " ", cleaned)
        cleaned = re.sub(r"\b\d{1,2}\s*(?:gio|h)\s*(?:sang|trua|chieu|toi|dem)\b", " ", cleaned)
        cleaned = re.sub(r"\b(?:at|for)\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\b", " ", cleaned)

        for pat, mult in unit_patterns:
            for m in re.finditer(pat, cleaned):
                try:
                    val = float(m.group(1).replace(",", "."))
                except ValueError:
                    continue
                if val > 0:
                    total += val * mult
                    matched_spans.append(m.group(0))
        return total, matched_spans

    @classmethod
    def _extract_clock_time(cls, lower_no: str, now_dt: datetime) -> tuple:
        """Extract an absolute clock time (target_dt, is_tomorrow, matched_str) if present."""
        # Pattern 1: HH:MM or HHhMM (optionally am/pm or sang/chieu/toi)
        m_hm = re.search(
            r"\b(?:luc|vao\s+luc|at|for)?\s*(\d{1,2})\s*(?::|h|gio)\s*(\d{1,2})?\s*(am|pm|sang|trua|chieu|toi|dem)?\b",
            lower_no,
        )
        if not m_hm:
            return None, False, ""

        raw_match = m_hm.group(0).strip()
        # Require either explicit clock cue (luc/at/: /h /am/pm/sang/chieu/toi) so "5 phut" isn't confused
        has_clock_cue = (
            ":" in raw_match
            or bool(m_hm.group(3))
            or bool(re.search(r"\b(?:luc|at)\b", raw_match))
            or bool(re.search(r"\d{1,2}\s*(?:h|gio)\s*\d{1,2}\b", raw_match))
        )
        if not has_clock_cue:
            return None, False, ""

        hour = int(m_hm.group(1))
        minute = int(m_hm.group(2)) if m_hm.group(2) is not None else 0
        period = (m_hm.group(3) or "").strip()

        if period in ("pm", "chieu", "toi"):
            if 1 <= hour <= 11:
                hour += 12
        elif period in ("am", "sang", "dem"):
            if hour == 12:
                hour = 0
        elif period == "trua":
            if 1 <= hour <= 3:
                hour += 12

        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None, False, ""

        target = now_dt.replace(hour=hour, minute=minute, second=0, microsecond=0)
        is_tomorrow = False
        if target <= now_dt:
            target += timedelta(days=1)
            is_tomorrow = True
        return target, is_tomorrow, raw_match

    @classmethod
    def _clean_task_label(cls, raw_text: str) -> str:
        """Extract the human-readable reminder task description from a voice command."""
        txt = str(raw_text or "").strip(" .,!?")
        # Remove leading command prefixes (Vietnamese & English, accented or unaccented)
        prefixes = [
            r"^(?:lumi\s+oi[, ]*|hey\s+lumi[, ]*|ban\s+lumi[, ]*)",
            r"^(?:hay\s+|giup\s+(?:toi|minh|em)\s+|lam\s+on\s+)?(?:dat|hen|bat|tao)\s+(?:gio|hen\s+gio|bao\s+thuc|nhac\s+nho|dem\s+nguoc|dong\s+ho\s+dem\s+nguoc)\b",
            r"^(?:hay\s+)?(?:dem\s+nguoc|bam\s+gio|hen\s+gio|bao\s+thuc)\b",
            r"^(?:hay\s+)?(?:nhac|nhắc)\s+(?:nho|nhở\s+)?(?:toi|tôi|minh|mình|em|giup\s+toi|giúp\s+tôi|giup\s+minh|giúp\s+mình)?\b",
            r"^(?:please\s+)?(?:set|start|create)\s+(?:a\s+)?(?:timer|countdown|alarm|reminder)\s*(?:for|of|in|at)?\b",
            r"^(?:please\s+)?remind\s+me\b",
            r"^(?:timer|countdown|alarm)\s*(?:for)?\b",
        ]
        cleaned = txt
        for pat in prefixes:
            cleaned = re.sub(pat, "", cleaned, flags=re.IGNORECASE).strip(" ,:-")

        # Remove time expressions (duration and clock times)
        time_removals = [
            r"\b(?:sau|trong|khoang|nua|nữa|in|for|after)\s+\d+(?:[.,]\d+)?\s*(?:tiếng|tieng|giờ|gio|phút|phut|giây|giay|hours?|hrs?|minutes?|mins?|seconds?|secs?|h|m|s)\b(?:\s*(?:nữa|nua))?",
            r"\b\d+(?:[.,]\d+)?\s*(?:tiếng|tieng|giờ|gio|phút|phut|giây|giay|hours?|hrs?|minutes?|mins?|seconds?|secs?|h|m|s)\s*(?:nữa|nua)?\b",
            r"\b(?:vào\s+lúc|vao\s+luc|lúc|luc|at)\s+\d{1,2}\s*(?::|h|giờ|gio)\s*\d{0,2}\s*(?:am|pm|sáng|sang|trưa|trua|chiều|chieu|tối|toi|đêm|dem)?\b",
            r"\b\d{1,2}\s*(?::|h)\s*\d{2}\s*(?:am|pm|sáng|sang|trưa|trua|chiều|chieu|tối|toi|đêm|dem)?\b",
            r"\b(?:nhắc|nhac)\s+(?:tôi|toi|mình|minh|em)\b",
        ]
        for pat in time_removals:
            cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)

        cleaned = re.sub(r"^\s*(?:để|de|là|la|rằng|rang|về|ve|to|that|for)\s+", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+(?:nhé|nhe|nha|nhé bạn|nhe ban|giúp mình|giup minh|giúp tôi|giup toi|đi|di|với|voi)\s*$", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,:.-!?")
        return cleaned[:140]

    @classmethod
    def is_reminder_command(cls, user_text: str) -> bool:
        """Fast, strict check whether user_text is a timer/reminder/alarm command."""
        if not user_text or not isinstance(user_text, str):
            return False
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)

        if any(ex in lower_no for ex in cls._NON_REMINDER_PHRASES):
            return False
        if re.search(r"\bnhac\s+lai\b", lower_no):
            return False
        if re.search(r"\bnhạc\b", lower) and not any(k in lower_no for k in ("hen gio", "dem nguoc", "bao thuc", "nhac nho")):
            return False

        return cls.parse_command(user_text) is not None

    @classmethod
    def parse_command(cls, user_text: str, now_dt: datetime = None) -> dict:
        """Parse a Vietnamese or English reminder/timer/alarm utterance into structured intent."""
        if not user_text or not isinstance(user_text, str):
            return None
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)
        if any(ex in lower_no for ex in cls._NON_REMINDER_PHRASES):
            return None
        if re.search(r"\bnhac\s+lai\b", lower_no):
            return None

        now_ref = now_dt or datetime.now(VN_TZ)

        # 1. CANCEL
        cancel_triggers = (
            "huy hen gio", "huy bao thuc", "huy nhac nho", "huy dem nguoc",
            "xoa hen gio", "xoa bao thuc", "xoa nhac nho",
            "tat hen gio", "tat bao thuc", "tat dem nguoc", "dung dem nguoc",
            "huy tat ca hen gio", "xoa tat ca nhac nho", "xoa het hen gio",
            "cancel timer", "cancel all timer", "cancel reminder", "cancel all reminder",
            "delete reminder", "clear timer", "clear reminder", "stop timer", "stop alarm",
        )
        if any(t in lower_no for t in cancel_triggers):
            cancel_all = any(w in lower_no for w in ("tat ca", "het", "toan bo", "all"))
            m_id = re.search(r"(?:so|id|#)\s*(\d+)", lower_no)
            rid = int(m_id.group(1)) if m_id else None
            kw = re.sub(
                r"^(?:hay\s+)?(?:huy|xoa|tat|dung|cancel|delete|clear|stop)\s+(?:tat\s+ca\s+|het\s+|all\s+)?(?:hen\s+gio|bao\s+thuc|nhac\s+nho|dem\s+nguoc|timers?|reminders?|alarms?)\s*",
                "",
                lower_no,
            ).strip(" .,!?")
            if kw in ("di", "nhe", "nha", "giup toi", "giup minh", "nay", "do", "vua roi"):
                kw = ""
            return {"action": "cancel", "cancel_all": cancel_all, "id": rid, "keyword": kw}

        # 1b. SNOOZE / DELAY ACTIVE REMINDER
        snooze_triggers = (
            "hoan hen gio", "hoan nhac nho", "hoan bao thuc", "lui hen gio", "lui nhac nho",
            "doi hen gio", "cong them vao hen gio", "snooze", "delay reminder", "delay timer",
        )
        if any(t in lower_no for t in snooze_triggers):
            dur_s, _ = cls._extract_duration_seconds(lower_no)
            extra_s = dur_s if dur_s and dur_s >= cls.MIN_DURATION_SEC else 300.0
            m_id = re.search(r"(?:so|id|#)\s*(\d+)", lower_no)
            rid = int(m_id.group(1)) if m_id else None
            return {"action": "snooze", "extra_sec": extra_s, "id": rid}

        # 2. LIST / CHECK STATUS
        list_triggers = (
            "xem hen gio", "danh sach hen gio", "co hen gio nao", "hen gio nao khong",
            "xem nhac nho", "danh sach nhac nho", "co nhac nho nao", "nhac nho nao khong",
            "xem bao thuc", "danh sach bao thuc", "hen gio con bao lau", "con bao nhieu phut nua",
            "con bao nhieu giay nua", "kiem tra hen gio",
            "list timer", "list reminder", "my timer", "my reminder",
            "active timer", "active reminder", "check timer", "show timer", "show reminder",
        )
        if any(t in lower_no for t in list_triggers):
            return {"action": "list"}

        # 3. CREATE TIMER / COUNTDOWN / REMINDER
        timer_triggers = (
            "hen gio", "dem nguoc", "bam gio", "dat bao thuc", "bao thuc",
            "set a timer", "set timer", "start a timer", "start timer",
            "countdown", "set an alarm", "set alarm",
        )
        remind_triggers = (
            "nhac toi", "nhac minh", "nhac em", "nhac nho", "dat nhac", "tao nhac",
            "remind me", "set a reminder", "set reminder", "create a reminder",
        )
        has_timer_kw = any(t in lower_no for t in timer_triggers) or bool(re.match(r"^timer\s+\d", lower_no))
        has_remind_kw = any(t in lower_no for t in remind_triggers)

        if not (has_timer_kw or has_remind_kw):
            return None

        kind = "timer" if (has_timer_kw and not has_remind_kw) else "reminder"
        dur_sec, _spans = cls._extract_duration_seconds(lower_no)
        clock_dt, is_tomorrow, _clock_str = cls._extract_clock_time(lower_no, now_ref)

        if dur_sec > 0:
            trigger_dt = now_ref + timedelta(seconds=dur_sec)
            label = cls._clean_task_label(user_text)
            return {
                "action": "create",
                "kind": kind,
                "mode": "relative",
                "duration_sec": dur_sec,
                "trigger_at": trigger_dt.timestamp(),
                "trigger_dt": trigger_dt,
                "is_tomorrow": trigger_dt.date() != now_ref.date(),
                "label": label,
            }

        if clock_dt is not None:
            label = cls._clean_task_label(user_text)
            return {
                "action": "create",
                "kind": kind,
                "mode": "clock",
                "duration_sec": (clock_dt - now_ref).total_seconds(),
                "trigger_at": clock_dt.timestamp(),
                "trigger_dt": clock_dt,
                "is_tomorrow": is_tomorrow,
                "label": label,
            }

        return {"action": "create_missing_time", "kind": kind}

    def execute_voice_command(self, user_text: str, target_lang: str = "vi", session_id: str = "default_session", now_dt: datetime = None) -> dict:
        """Execute a natural-language timer/reminder voice command and return an AIAgentEngine response dict."""
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        now_ref = now_dt or datetime.now(VN_TZ)
        parsed = self.parse_command(user_text, now_dt=now_ref)
        if not parsed:
            return None

        act = parsed["action"]

        if act == "create_missing_time":
            reply = (
                "Please specify a duration or time, for example: 'set a timer for 5 minutes' or 'remind me at 21:30 to sleep'."
                if lang == "en" else
                "Bạn muốn hẹn sau bao lâu hoặc vào mấy giờ ạ? Ví dụ: 'hẹn giờ 5 phút' hoặc 'nhắc tôi lúc 21:30 đi ngủ'."
            )
            return {
                "text": reply,
                "expression": "CONFUSED",
                "intent": "reminder_missing_time",
                "source": "reminder_timer_engine",
                "action": {"type": "REMINDER_CLARIFY", "tool": "reminder_timer", "status": "MISSING_TIME"},
            }

        if act == "create":
            try:
                item = self.create_reminder(
                    label=parsed.get("label") or "",
                    trigger_at=parsed["trigger_at"],
                    kind=parsed.get("kind", "reminder"),
                    duration_sec=parsed.get("duration_sec"),
                    session_id=session_id,
                    lang=lang,
                    now_ts=now_ref.timestamp(),
                )
            except ValueError as exc:
                return {
                    "text": str(exc),
                    "expression": "CONFUSED",
                    "intent": "reminder_invalid",
                    "source": "reminder_timer_engine",
                    "action": {"type": "REMINDER_ERROR", "tool": "reminder_timer", "status": "INVALID", "error": str(exc)},
                }

            trig_dt = datetime.fromtimestamp(item["trigger_at"], tz=VN_TZ)
            hhmm = trig_dt.strftime("%H:%M") if trig_dt.second == 0 else trig_dt.strftime("%H:%M:%S")
            dur_str = format_duration_human(item["duration_sec"], lang=lang)
            if lang == "en":
                if parsed["mode"] == "clock":
                    day_tag = " tomorrow" if parsed.get("is_tomorrow") else " today"
                    reply = f"Done! I set a reminder for '{item['label']}' at {hhmm}{day_tag} (in {dur_str})."
                else:
                    reply = f"Timer set for {dur_str} ('{item['label']}'). I will alert you at {hhmm}."
            else:
                if parsed["mode"] == "clock":
                    day_tag = " ngày mai" if parsed.get("is_tomorrow") else " hôm nay"
                    reply = f"Đã đặt nhắc nhở '{item['label']}' vào lúc {hhmm}{day_tag} (còn {dur_str} nữa). Đến giờ mình sẽ báo ngay!"
                else:
                    reply = f"Đã đặt hẹn giờ {dur_str} cho '{item['label']}'. Đến đúng {hhmm} mình sẽ nhắc bạn ngay nhé!"
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "reminder_created",
                "source": "reminder_timer_engine",
                "action": {
                    "type": "REMINDER_CREATED",
                    "tool": "reminder_timer",
                    "status": "ACTIVE",
                    "reminder": item,
                },
            }

        if act == "list":
            items = self.list_reminders(status="ACTIVE", now_ts=now_ref.timestamp())
            if not items:
                reply = (
                    "You currently have no active timers or reminders."
                    if lang == "en" else
                    "Hiện tại bạn chưa có hẹn giờ hay nhắc nhở nào đang chạy."
                )
            else:
                if lang == "en":
                    lines = [f"{it['label']} (in {it['remaining_human']}, at {it['trigger_time_str'][:5]})" for it in items[:5]]
                    reply = f"You have {len(items)} active reminder(s): " + "; ".join(lines) + "."
                else:
                    lines = [f"{it['label']} (còn {it['remaining_human']}, lúc {it['trigger_time_str'][:5]})" for it in items[:5]]
                    reply = f"Hiện có {len(items)} hẹn giờ đang hoạt động: " + "; ".join(lines) + "."
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "reminder_list",
                "source": "reminder_timer_engine",
                "action": {
                    "type": "REMINDER_LIST",
                    "tool": "reminder_timer",
                    "status": "SUCCESS",
                    "reminders": items,
                    "count": len(items),
                },
            }

        if act == "cancel":
            res = self.cancel_reminder(
                reminder_id=parsed.get("id"),
                keyword=parsed.get("keyword") or None,
                cancel_all=bool(parsed.get("cancel_all")),
            )
            cnt = res.get("cancelled_count", 0)
            if cnt == 0:
                reply = (
                    "There are no active timers or reminders to cancel."
                    if lang == "en" else
                    "Hiện không có hẹn giờ hay nhắc nhở nào đang chạy để hủy."
                )
            elif res.get("mode") == "all":
                reply = (
                    f"Cancelled all {cnt} active timers and reminders."
                    if lang == "en" else
                    f"Đã hủy toàn bộ {cnt} hẹn giờ và nhắc nhở đang chạy."
                )
            else:
                lbls = ", ".join(res.get("cancelled_labels") or [])
                reply = (
                    f"Cancelled reminder: {lbls or ('#' + str(res['cancelled_ids'][0]))}."
                    if lang == "en" else
                    f"Đã hủy hẹn giờ '{lbls}' thành công." if lbls else f"Đã hủy hẹn giờ #{res['cancelled_ids'][0]} thành công."
                )
            return {
                "text": reply,
                "expression": "HAPPY",
                "intent": "reminder_cancelled",
                "source": "reminder_timer_engine",
                "action": {
                    "type": "REMINDER_CANCELLED",
                    "tool": "reminder_timer",
                    "status": "SUCCESS",
                    **res,
                },
            }

        if act == "snooze":
            extra_s = float(parsed.get("extra_sec") or 300.0)
            try:
                item = self.snooze_reminder(
                    extra_seconds=extra_s,
                    reminder_id=parsed.get("id"),
                    now_ts=now_ref.timestamp(),
                )
            except ValueError as exc:
                return {
                    "text": str(exc),
                    "expression": "CONFUSED",
                    "intent": "reminder_invalid",
                    "source": "reminder_timer_engine",
                    "action": {"type": "REMINDER_ERROR", "tool": "reminder_timer", "status": "INVALID", "error": str(exc)},
                }
            if not item:
                reply = (
                    "There is no active reminder or timer to snooze right now."
                    if lang == "en" else
                    "Hiện không có hẹn giờ hay nhắc nhở nào đang chạy để hoãn thêm."
                )
                return {
                    "text": reply,
                    "expression": "CONFUSED",
                    "intent": "reminder_snooze_empty",
                    "source": "reminder_timer_engine",
                    "action": {"type": "REMINDER_SNOOZED", "tool": "reminder_timer", "status": "NONE"},
                }
            add_h = format_duration_human(extra_s, lang=lang)
            hhmm = item["trigger_time_str"][:5]
            reply = (
                f"Snoozed '{item['label']}' by {add_h}. New trigger time: {hhmm}."
                if lang == "en" else
                f"Đã hoãn '{item['label']}' thêm {add_h}. Giờ báo mới là {hhmm} bạn nhé!"
            )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "reminder_snoozed",
                "source": "reminder_timer_engine",
                "action": {
                    "type": "REMINDER_SNOOZED",
                    "tool": "reminder_timer",
                    "status": "ACTIVE",
                    "reminder": item,
                    "extra_sec": extra_s,
                },
            }

        return None


_DEFAULT_REMINDER_MANAGER = None
_DEFAULT_REMINDER_LOCK = threading.Lock()


def get_reminder_manager(db_path: str = None) -> ReminderTimerManager:
    global _DEFAULT_REMINDER_MANAGER
    if db_path is not None:
        return ReminderTimerManager(db_path=db_path)
    with _DEFAULT_REMINDER_LOCK:
        if _DEFAULT_REMINDER_MANAGER is None:
            _DEFAULT_REMINDER_MANAGER = ReminderTimerManager()
        return _DEFAULT_REMINDER_MANAGER
