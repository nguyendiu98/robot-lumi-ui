#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/workspace_tasks.py
Smart Voice Task / Todo List Manager & Study Streak Tracker for Robot LUMI OS v10.0.

Capabilities:
1. SmartTaskListManager:
   - SQLite WAL-backed task / study-todo / shopping list manager surviving restarts.
   - Natural Vietnamese & English voice commands (add, list, complete by ID/keyword,
     delete by ID/keyword, clear completed/all).
   - Automatic priority detection (HIGH / NORMAL) and category classification
     (study / shopping / work / general).
   - Secret scrubber & strict non-hijack guards (never intercepts reminders/timers/memory).
2. StudyStreakTracker:
   - SQLite WAL-backed daily focus minutes, quiz scores, polyglot drills, and
     consecutive day study streak calculation (GMT+7).
   - Voice query support in Vietnamese & English.
"""
import math
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents

try:
    from lumi_os.runtime.security import scrub_secrets
except ImportError:
    def scrub_secrets(text, extra_secrets=None):
        return str(text or "")


VN_TZ = timezone(timedelta(hours=7))


class SmartTaskListManager:
    """Thread-safe SQLite-backed Smart Voice Task / Todo List Manager."""

    _NON_TASK_GUARDS = (
        "hen gio",
        "dem nguoc",
        "bao thuc",
        "nhac toi",
        "nhac minh",
        "remind me",
        "set timer",
        "ghi nho ten",
        "nho giup toi rang",
        "nho rang toi",
        "mo nhac",
        "bat nhac",
        "phat nhac",
        "tien len",
        "lui lai",
        "quay trai",
        "quay phai",
    )

    _SENSITIVE_PATTERNS = (
        re.compile(r"\b(?:mat khau|password|passwd|api[\s_-]*key|secret[\s_-]*key|pin\s+code|so\s+the)\b", re.I),
        re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{12,}|AIza[0-9A-Za-z_\-]{20,}|ghp_[A-Za-z0-9]{20,})\b"),
    )

    def __init__(self, db_path: str = None):
        self._lock = threading.RLock()
        if db_path:
            self.db_path = db_path
        else:
            from lumi_os.paths import DB_PATH
            self.db_path = DB_PATH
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
                    CREATE TABLE IF NOT EXISTS SmartTasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL DEFAULT 'default_session',
                        title TEXT NOT NULL,
                        category TEXT NOT NULL DEFAULT 'general',
                        priority TEXT NOT NULL DEFAULT 'NORMAL',
                        status TEXT NOT NULL DEFAULT 'OPEN',
                        created_at TEXT NOT NULL,
                        completed_at TEXT
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_smart_tasks_status ON SmartTasks(status, id)"
                )
                conn.commit()
            finally:
                conn.close()

    @classmethod
    def _infer_category_and_priority(cls, title: str, explicit_cat: str = None, explicit_prio: str = None) -> tuple:
        low = strip_accents(str(title or "").lower())
        cat = str(explicit_cat or "").strip().lower()
        if cat not in ("study", "shopping", "work", "general"):
            if any(k in low for k in ("hoc", "bai tap", "on thi", "bao cao", "luan van", "do an", "ros", "python", "toan", "study", "homework", "exam", "report")):
                cat = "study"
            elif any(k in low for k in ("mua ", "di cho", "sieu thi", "buy ", "grocery", "shopping")):
                cat = "shopping"
            elif any(k in low for k in ("hop ", "email", "gui ", "meeting", "deploy", "code", "fix", "work")):
                cat = "work"
            else:
                cat = "general"

        prio = str(explicit_prio or "").strip().upper()
        if prio not in ("HIGH", "NORMAL", "LOW"):
            if any(k in low for k in ("gap", "khan", "quan trong", "urgent", "asap", "deadline", "uu tien")):
                prio = "HIGH"
            else:
                prio = "NORMAL"
        return cat, prio

    @classmethod
    def _row_to_dict(cls, row) -> dict:
        if row is None:
            return {}
        return {
            "id": int(row["id"]),
            "session_id": row["session_id"],
            "title": row["title"],
            "category": row["category"],
            "priority": row["priority"],
            "status": row["status"],
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
        }

    def add_task(
        self,
        title: str,
        category: str = None,
        priority: str = None,
        session_id: str = "default_session",
        now_dt: datetime = None,
    ) -> dict:
        raw_title = str(title or "").strip().strip(":-–—\"' ")
        if not raw_title or len(raw_title) < 2:
            raise ValueError("Nội dung việc cần làm không được để trống.")
        low_no = strip_accents(raw_title.lower())
        if any(p.search(low_no) or p.search(raw_title) for p in self._SENSITIVE_PATTERNS):
            raise ValueError("Không lưu thông tin nhạy cảm (mật khẩu/API key/số thẻ) vào danh sách việc cần làm.")
        clean_title = scrub_secrets(raw_title)[:180]
        cat, prio = self._infer_category_and_priority(clean_title, category, priority)
        dt = now_dt or datetime.now(VN_TZ)
        created_iso = dt.isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO SmartTasks (session_id, title, category, priority, status, created_at)
                    VALUES (?, ?, ?, ?, 'OPEN', ?)
                    """,
                    (str(session_id or "default_session")[:64], clean_title, cat, prio, created_iso),
                )
                tid = cur.lastrowid
                conn.commit()
                row = conn.execute("SELECT * FROM SmartTasks WHERE id = ?", (tid,)).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def list_tasks(self, status: str = "OPEN", limit: int = 50) -> list:
        try:
            lim = max(1, min(int(limit or 50), 200))
        except (TypeError, ValueError):
            lim = 50
        st = str(status or "OPEN").strip().upper()
        with self._lock:
            conn = self._connect()
            try:
                if st == "ALL":
                    rows = conn.execute(
                        "SELECT * FROM SmartTasks WHERE status != 'DELETED' ORDER BY CASE status WHEN 'OPEN' THEN 0 ELSE 1 END, CASE priority WHEN 'HIGH' THEN 0 ELSE 1 END, id ASC LIMIT ?",
                        (lim,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM SmartTasks WHERE status = ? ORDER BY CASE priority WHEN 'HIGH' THEN 0 ELSE 1 END, id ASC LIMIT ?",
                        (st, lim),
                    ).fetchall()
                return [self._row_to_dict(r) for r in rows]
            finally:
                conn.close()

    def complete_task(self, task_id: int = None, keyword: str = None, now_dt: datetime = None) -> dict:
        dt = now_dt or datetime.now(VN_TZ)
        done_iso = dt.isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                if task_id is not None:
                    row = conn.execute(
                        "SELECT * FROM SmartTasks WHERE id = ? AND status = 'OPEN'",
                        (int(task_id),),
                    ).fetchone()
                    if not row:
                        return {"completed_count": 0, "task": None}
                    conn.execute(
                        "UPDATE SmartTasks SET status = 'DONE', completed_at = ? WHERE id = ?",
                        (done_iso, int(task_id)),
                    )
                    conn.commit()
                    updated = conn.execute("SELECT * FROM SmartTasks WHERE id = ?", (int(task_id),)).fetchone()
                    return {"completed_count": 1, "task": self._row_to_dict(updated)}

                open_rows = conn.execute(
                    "SELECT * FROM SmartTasks WHERE status = 'OPEN' ORDER BY id ASC"
                ).fetchall()
                if not open_rows:
                    return {"completed_count": 0, "task": None}

                target = None
                if keyword:
                    kw_no = strip_accents(str(keyword).lower().strip())
                    for r in open_rows:
                        if kw_no and kw_no in strip_accents(str(r["title"] or "").lower()):
                            target = r
                            break
                if target is None and not keyword:
                    target = open_rows[0]
                if target is None:
                    return {"completed_count": 0, "task": None}

                conn.execute(
                    "UPDATE SmartTasks SET status = 'DONE', completed_at = ? WHERE id = ?",
                    (done_iso, int(target["id"])),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM SmartTasks WHERE id = ?", (int(target["id"]),)).fetchone()
                return {"completed_count": 1, "task": self._row_to_dict(updated)}
            finally:
                conn.close()

    def delete_task(
        self,
        task_id: int = None,
        keyword: str = None,
        clear_done: bool = False,
        clear_all: bool = False,
    ) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                if clear_all:
                    cur = conn.execute("UPDATE SmartTasks SET status = 'DELETED' WHERE status IN ('OPEN', 'DONE')")
                    conn.commit()
                    return {"deleted_count": cur.rowcount, "mode": "all"}
                if clear_done:
                    cur = conn.execute("UPDATE SmartTasks SET status = 'DELETED' WHERE status = 'DONE'")
                    conn.commit()
                    return {"deleted_count": cur.rowcount, "mode": "done"}
                if task_id is not None:
                    cur = conn.execute(
                        "UPDATE SmartTasks SET status = 'DELETED' WHERE id = ? AND status != 'DELETED'",
                        (int(task_id),),
                    )
                    conn.commit()
                    return {"deleted_count": cur.rowcount, "mode": "id", "task_id": int(task_id)}
                if keyword:
                    kw_no = strip_accents(str(keyword).lower().strip())
                    rows = conn.execute(
                        "SELECT id, title FROM SmartTasks WHERE status IN ('OPEN', 'DONE') ORDER BY id DESC"
                    ).fetchall()
                    matched = [int(r["id"]) for r in rows if kw_no and kw_no in strip_accents(str(r["title"] or "").lower())]
                    if matched:
                        conn.executemany(
                            "UPDATE SmartTasks SET status = 'DELETED' WHERE id = ?",
                            [(i,) for i in matched],
                        )
                        conn.commit()
                        return {"deleted_count": len(matched), "mode": "keyword", "deleted_ids": matched}
                return {"deleted_count": 0, "mode": "none"}
            finally:
                conn.close()

    def get_summary_counts(self, now_dt: datetime = None) -> dict:
        dt = now_dt or datetime.now(VN_TZ)
        today_prefix = dt.strftime("%Y-%m-%d")
        with self._lock:
            conn = self._connect()
            try:
                open_cnt = conn.execute("SELECT COUNT(*) FROM SmartTasks WHERE status = 'OPEN'").fetchone()[0]
                high_cnt = conn.execute("SELECT COUNT(*) FROM SmartTasks WHERE status = 'OPEN' AND priority = 'HIGH'").fetchone()[0]
                done_cnt = conn.execute("SELECT COUNT(*) FROM SmartTasks WHERE status = 'DONE'").fetchone()[0]
                done_today = conn.execute(
                    "SELECT COUNT(*) FROM SmartTasks WHERE status = 'DONE' AND completed_at LIKE ?",
                    (f"{today_prefix}%",),
                ).fetchone()[0]
                return {
                    "open": int(open_cnt),
                    "high_priority_open": int(high_cnt),
                    "done": int(done_cnt),
                    "done_today": int(done_today),
                }
            finally:
                conn.close()

    # ------------------------------------------------------------------
    # Natural VI/EN Voice Routing
    # ------------------------------------------------------------------

    @classmethod
    def is_task_command(cls, user_text: str) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        low = strip_accents(user_text.lower().strip())
        if any(g in low for g in cls._NON_TASK_GUARDS):
            return False

        add_re = (
            r"(?:them|tao|ghi(?:\s+vao)?|luu(?:\s+vao)?)\s+"
            r"(?:viec\s+can\s+lam|cong\s+viec|nhiem\s+vu|danh\s+sach\s+(?:viec\s+can\s+lam|todo|mua\s+sam)|todo|task)\b"
            r"|\b(?:add|create|new)\s+(?:a\s+)?(?:task|todo|to-do)\b"
        )
        list_re = (
            r"(?:xem|doc|liet\s+ke|cho\s+(?:toi|minh)\s+xem|toi\s+co|minh\s+co|hom\s+nay\s+(?:toi|minh)\s+co)\s+"
            r"(?:danh\s+sach\s+)?(?:viec\s+can\s+lam|cong\s+viec\s+can\s+lam|todo|task|viec\s+gi\s+can\s+lam)\b"
            r"|^(?:danh\s+sach\s+viec\s+can\s+lam|viec\s+can\s+lam|my\s+(?:tasks|todo\s+list)|show\s+(?:my\s+)?(?:tasks|todos)|list\s+tasks)\??$"
        )
        done_re = (
            r"(?:danh\s+dau\s+(?:da\s+)?xong|hoan\s+thanh|xong\s+roi|tick\s+xong)\s+(?:viec|cong\s+viec|nhiem\s+vu|task|todo)\b"
            r"|\b(?:complete|finish|mark\s+done|check\s+off)\s+(?:task|todo)\b"
        )
        del_re = (
            r"(?:xoa|huy)\s+(?:het\s+|toan\s+bo\s+|cac\s+)?(?:viec\s+(?:can\s+lam|da\s+xong|so\s+\d+|\d+)|danh\s+sach\s+(?:viec\s+can\s+lam|todo)|task\s+\d+|todo)\b"
            r"|\b(?:delete|remove|clear)\s+(?:completed\s+|all\s+)?(?:task|tasks|todo|todos)\b"
        )
        return any(re.search(pat, low) for pat in (add_re, list_re, done_re, del_re))

    def execute_voice_command(
        self,
        user_text: str,
        target_lang: str = "vi",
        session_id: str = "default_session",
        study_tracker=None,
    ) -> dict:
        if not self.is_task_command(user_text):
            return None
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        raw = str(user_text or "").strip()
        low = strip_accents(raw.lower())

        # 1. DELETE / CLEAR
        if re.search(r"(?:xoa|huy|delete|remove|clear)", low) and re.search(r"(?:viec|task|todo|danh\s+sach)", low):
            if any(k in low for k in ("xoa het", "xoa toan bo", "clear all", "delete all")):
                res = self.delete_task(clear_all=True)
                cnt = res["deleted_count"]
                txt = (
                    f"Cleared all {cnt} task(s) from your list."
                    if lang == "en"
                    else f"Đã xóa toàn bộ {cnt} mục khỏi danh sách việc cần làm của bạn."
                )
                return {
                    "text": txt, "expression": "SPEAKING", "intent": "task_cleared",
                    "source": "smart_task_manager",
                    "action": {"type": "TASK_LIST", "tool": "smart_tasks", "deleted_count": cnt},
                }
            if any(k in low for k in ("da xong", "hoan thanh", "completed", "done")):
                res = self.delete_task(clear_done=True)
                cnt = res["deleted_count"]
                txt = (
                    f"Removed {cnt} completed task(s)."
                    if lang == "en"
                    else f"Đã dọn sạch {cnt} công việc đã hoàn thành khỏi danh sách."
                )
                return {
                    "text": txt, "expression": "HAPPY", "intent": "task_cleared_done",
                    "source": "smart_task_manager",
                    "action": {"type": "TASK_LIST", "tool": "smart_tasks", "deleted_count": cnt},
                }
            m_id = re.search(r"(?:viec|task|todo|so|#)\s*(\d+)", low)
            if m_id:
                tid = int(m_id.group(1))
                res = self.delete_task(task_id=tid)
                if res["deleted_count"]:
                    txt = f"Deleted task #{tid}." if lang == "en" else f"Đã xóa việc số {tid} khỏi danh sách của bạn."
                else:
                    txt = f"Task #{tid} was not found." if lang == "en" else f"Mình không tìm thấy việc số {tid} trong danh sách hiện tại."
                return {
                    "text": txt, "expression": "SPEAKING", "intent": "task_deleted",
                    "source": "smart_task_manager",
                    "action": {"type": "TASK_LIST", "tool": "smart_tasks", **res},
                }

        # 2. COMPLETE TASK
        if re.search(r"(?:danh\s+dau\s+(?:da\s+)?xong|hoan\s+thanh|xong\s+roi|tick\s+xong|complete|finish|mark\s+done|check\s+off)", low):
            m_id = re.search(r"(?:viec|task|todo|so|#)\s*(\d+)", low)
            kw = None
            tid = int(m_id.group(1)) if m_id else None
            if tid is None:
                m_kw = re.search(
                    r"(?:xong|hoan\s+thanh|complete|finish|done)\s+(?:viec|cong\s+viec|nhiem\s+vu|task|todo)?\s*[:\-]?\s*(.+)$",
                    low,
                )
                if m_kw:
                    cand = m_kw.group(1).strip(" .!?")
                    if cand and cand not in ("roi", "nhe", "di", "giup minh", "giup toi"):
                        kw = cand
            res = self.complete_task(task_id=tid, keyword=kw)
            if res["completed_count"] and res["task"]:
                t = res["task"]
                if study_tracker is not None:
                    try:
                        study_tracker.log_activity("task_done", topic=t["title"][:80], minutes=10.0 if t["category"] == "study" else 0.0)
                    except Exception:
                        pass
                txt = (
                    f"Awesome! Marked task #{t['id']} ('{t['title']}') as done."
                    if lang == "en"
                    else f"Tuyệt vời! Đã đánh dấu hoàn thành việc số {t['id']}: \"{t['title']}\"."
                )
                return {
                    "text": txt, "expression": "PRAISING", "intent": "task_completed",
                    "source": "smart_task_manager",
                    "action": {"type": "TASK_LIST", "tool": "smart_tasks", "task": t},
                }
            txt = (
                "No matching open task found to mark as done."
                if lang == "en"
                else "Mình chưa tìm thấy việc đang mở nào khớp yêu cầu để đánh dấu hoàn thành."
            )
            return {
                "text": txt, "expression": "CONFUSED", "intent": "task_not_found",
                "source": "smart_task_manager",
                "action": {"type": "TASK_LIST", "tool": "smart_tasks"},
            }

        # 3. ADD TASK (accent-aware prefix extraction)
        m_add_lo = re.search(
            r"(?:them|tao|ghi(?:\s+vao)?|luu(?:\s+vao)?)\s+"
            r"(?:danh\s+sach\s+)?(?:viec\s+can\s+lam|cong\s+viec|nhiem\s+vu|mua\s+sam|todo|task)\b",
            low,
        )
        m_add_en = re.search(r"\b(?:add|create|new)\s+(?:a\s+)?(?:task|todo|to-do)\b", low)
        if m_add_lo or m_add_en:
            # Extract original accented title slice after colon or after matched phrase
            explicit_prio = "HIGH" if any(k in low for k in ("gap", "khan", "urgent", "quan trong")) else None
            if ":" in raw:
                title_cand = raw.split(":", 1)[1].strip(" .!?:\"'")
            else:
                # Token-aligned slice from raw text preserving Vietnamese accents
                m_ref = m_add_lo or m_add_en
                prefix_words = len(low[:m_ref.end()].split())
                raw_words = raw.split()
                title_cand = " ".join(raw_words[prefix_words:]).strip(" .!?:\"'")
                title_cand = re.sub(r"^(?:gấp|gap|khẩn|khan)\s*[:\-]?\s*", "", title_cand, flags=re.IGNORECASE).strip()
            # Strip trailing Vietnamese polite filler if present
            title_cand = re.sub(r"\s+(?:giúp\s+(?:tôi|mình)|giup\s+(?:toi|minh)|nhé|nhe|nha|đi|di)$", "", title_cand, flags=re.IGNORECASE).strip()
            if title_cand:
                try:
                    task = self.add_task(title_cand, priority=explicit_prio, session_id=session_id)
                except ValueError as ve:
                    return {
                        "text": str(ve), "expression": "CONFUSED", "intent": "task_rejected",
                        "source": "smart_task_manager",
                        "action": {"type": "TASK_LIST", "tool": "smart_tasks", "error": str(ve)},
                    }
                prio_tag = " [Ưu tiên cao]" if task["priority"] == "HIGH" else ""
                txt = (
                    f"Added task #{task['id']}: \"{task['title']}\" ({task['category']}, {task['priority']})."
                    if lang == "en"
                    else f"Đã thêm việc số {task['id']}{prio_tag}: \"{task['title']}\" vào danh sách việc cần làm của bạn!"
                )
                return {
                    "text": txt, "expression": "HAPPY", "intent": "task_added",
                    "source": "smart_task_manager",
                    "action": {"type": "TASK_LIST", "tool": "smart_tasks", "task": task},
                }

        # 4. LIST TASKS
        open_tasks = self.list_tasks(status="OPEN", limit=15)
        counts = self.get_summary_counts()
        if not open_tasks:
            txt = (
                f"Your task list is completely clear! You completed {counts['done_today']} task(s) today."
                if lang == "en"
                else f"Danh sách việc cần làm hiện đang trống! Hôm nay bạn đã hoàn thành {counts['done_today']} công việc."
            )
        else:
            lines = []
            for t in open_tasks[:8]:
                p_mark = " (Gấp)" if t["priority"] == "HIGH" else ""
                lines.append(f"#{t['id']}: {t['title']}{p_mark}")
            joined = "; ".join(lines)
            if lang == "en":
                txt = f"You have {len(open_tasks)} open task(s): {joined}."
            else:
                txt = f"Bạn đang có {len(open_tasks)} việc cần làm: {joined}. Nói 'đánh dấu xong việc <số>' khi hoàn thành nhé!"
        return {
            "text": txt, "expression": "SPEAKING", "intent": "task_list",
            "source": "smart_task_manager",
            "action": {"type": "TASK_LIST", "tool": "smart_tasks", "tasks": open_tasks, "counts": counts},
        }


class StudyStreakTracker:
    """SQLite WAL-backed Focus Minutes, Quiz Activity & Consecutive Study Day Streak Tracker."""

    def __init__(self, db_path: str = None):
        self._lock = threading.RLock()
        if db_path:
            self.db_path = db_path
        else:
            from lumi_os.paths import DB_PATH
            self.db_path = DB_PATH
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
                    CREATE TABLE IF NOT EXISTS StudyActivityLog (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        activity_type TEXT NOT NULL,
                        topic TEXT NOT NULL DEFAULT '',
                        minutes REAL NOT NULL DEFAULT 0,
                        score INTEGER NOT NULL DEFAULT 0,
                        created_date TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_study_log_date ON StudyActivityLog(created_date)"
                )
                conn.commit()
            finally:
                conn.close()

    def log_activity(
        self,
        activity_type: str,
        topic: str = "",
        minutes: float = 0.0,
        score: int = 0,
        now_dt: datetime = None,
    ) -> dict:
        dt = now_dt or datetime.now(VN_TZ)
        date_str = dt.strftime("%Y-%m-%d")
        iso_str = dt.isoformat(timespec="seconds")
        mins = float(minutes or 0.0)
        if not math.isfinite(mins) or mins < 0:
            mins = 0.0
        mins = min(mins, 480.0)
        sc = int(score) if isinstance(score, int) and not isinstance(score, bool) else 0
        act = str(activity_type or "study")[:40]
        clean_topic = scrub_secrets(str(topic or ""))[:120]

        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO StudyActivityLog (activity_type, topic, minutes, score, created_date, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (act, clean_topic, round(mins, 2), sc, date_str, iso_str),
                )
                conn.commit()
                return {
                    "id": int(cur.lastrowid),
                    "activity_type": act,
                    "topic": clean_topic,
                    "minutes": round(mins, 2),
                    "score": sc,
                    "created_date": date_str,
                    "created_at": iso_str,
                }
            finally:
                conn.close()

    def get_stats(self, now_dt: datetime = None) -> dict:
        dt = now_dt or datetime.now(VN_TZ)
        today_str = dt.strftime("%Y-%m-%d")
        with self._lock:
            conn = self._connect()
            try:
                row_today = conn.execute(
                    "SELECT COUNT(*) AS cnt, COALESCE(SUM(minutes), 0) AS mins FROM StudyActivityLog WHERE created_date = ?",
                    (today_str,),
                ).fetchone()
                row_total = conn.execute(
                    "SELECT COUNT(*) AS cnt, COALESCE(SUM(minutes), 0) AS mins FROM StudyActivityLog"
                ).fetchone()
                day_rows = conn.execute(
                    "SELECT DISTINCT created_date FROM StudyActivityLog ORDER BY created_date DESC LIMIT 90"
                ).fetchall()
                by_type_rows = conn.execute(
                    "SELECT activity_type, COUNT(*) AS cnt, COALESCE(SUM(minutes), 0) AS mins FROM StudyActivityLog WHERE created_date = ? GROUP BY activity_type",
                    (today_str,),
                ).fetchall()
            finally:
                conn.close()

        active_dates = {str(r["created_date"]) for r in day_rows}
        streak = 0
        cursor = dt.date()
        if cursor.strftime("%Y-%m-%d") not in active_dates:
            # Allow yesterday to preserve ongoing streak before today's first session
            cursor = cursor - timedelta(days=1)
        while cursor.strftime("%Y-%m-%d") in active_dates:
            streak += 1
            cursor = cursor - timedelta(days=1)

        breakdown = {
            str(r["activity_type"]): {"sessions": int(r["cnt"]), "minutes": round(float(r["mins"]), 1)}
            for r in by_type_rows
        }
        return {
            "date": today_str,
            "today_sessions": int(row_today["cnt"] or 0),
            "today_minutes": round(float(row_today["mins"] or 0.0), 1),
            "total_sessions": int(row_total["cnt"] or 0),
            "total_minutes": round(float(row_total["mins"] or 0.0), 1),
            "streak_days": streak,
            "breakdown_today": breakdown,
        }

    @classmethod
    def is_study_stats_query(cls, user_text: str) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        low = strip_accents(user_text.lower().strip())
        triggers = (
            "thong ke hoc tap",
            "chuoi ngay hoc",
            "hom nay minh da hoc duoc bao lau",
            "hom nay toi da hoc duoc bao lau",
            "hom nay hoc duoc bao lau",
            "hom nay hoc duoc may phut",
            "tien do hoc tap",
            "my study stats",
            "study streak",
            "how long did i study",
        )
        return any(t in low for t in triggers)

    def handle_voice_query(
        self,
        user_text: str,
        target_lang: str = "vi",
        task_manager: SmartTaskListManager = None,
        now_dt: datetime = None,
    ) -> dict:
        if not self.is_study_stats_query(user_text):
            return None
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        st = self.get_stats(now_dt=now_dt)
        task_counts = task_manager.get_summary_counts(now_dt=now_dt) if task_manager is not None else {"done_today": 0, "open": 0}

        if lang == "en":
            txt = (
                f"Today's study summary: {st['today_minutes']} focused minutes across {st['today_sessions']} session(s), "
                f"{task_counts['done_today']} task(s) completed today ({task_counts['open']} remaining), "
                f"and an active study streak of {st['streak_days']} consecutive day(s)!"
            )
        else:
            txt = (
                f"Thống kê học tập hôm nay của bạn: {st['today_minutes']} phút tập trung qua {st['today_sessions']} phiên học, "
                f"đã hoàn thành {task_counts['done_today']} công việc (còn {task_counts['open']} việc đang mở), "
                f"và chuỗi học tập liên tiếp hiện là {st['streak_days']} ngày!"
            )
        return {
            "text": txt,
            "expression": "PRAISING" if st["today_minutes"] > 0 or st["streak_days"] > 0 else "HAPPY",
            "intent": "study_stats_summary",
            "source": "study_streak_tracker",
            "action": {"type": "STUDY_STATS_CARD", "tool": "study_streak", "stats": st, "tasks": task_counts},
        }


_DEFAULT_TASK_MANAGER = None
_DEFAULT_STUDY_TRACKER = None
_SINGLETON_LOCK = threading.Lock()


def get_task_manager(db_path: str = None) -> SmartTaskListManager:
    global _DEFAULT_TASK_MANAGER
    if db_path:
        return SmartTaskListManager(db_path=db_path)
    with _SINGLETON_LOCK:
        if _DEFAULT_TASK_MANAGER is None:
            _DEFAULT_TASK_MANAGER = SmartTaskListManager()
        return _DEFAULT_TASK_MANAGER


def get_study_tracker(db_path: str = None) -> StudyStreakTracker:
    global _DEFAULT_STUDY_TRACKER
    if db_path:
        return StudyStreakTracker(db_path=db_path)
    with _SINGLETON_LOCK:
        if _DEFAULT_STUDY_TRACKER is None:
            _DEFAULT_STUDY_TRACKER = StudyStreakTracker()
        return _DEFAULT_STUDY_TRACKER
