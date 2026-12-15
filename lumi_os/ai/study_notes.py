#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/study_notes.py
Personal Spaced-Repetition Flashcard Engine (Leitner Boxes 1-5) for Robot LUMI OS v10.0.

Capabilities:
- SQLite WAL-backed personal flashcards created by voice or REST API.
- True Leitner Spaced-Repetition scheduling (Box 1: 0d, Box 2: 1d, Box 3: 3d, Box 4: 7d, Box 5: 14d).
- Stateful multi-turn voice review flow:
  1. "tạo thẻ học: Algorithm = Thuật toán" / "create flashcard: 안녕하세요 = Xin chào"
  2. "ôn thẻ học của tôi" / "review my flashcards" -> asks Front side of due card
  3. "lật thẻ" / "xem đáp án" -> reveals Back side
  4. "nhớ rồi" -> promotes Leitner box (+1) & logs study activity | "chưa nhớ" -> resets to Box 1
  5. "xem danh sách thẻ học" / "xóa thẻ học số 1"
- Secret/PII guard + bounded session review cache (TTL 30m, max 256 sessions).
"""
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


class PersonalFlashcardStore:
    """Thread-safe SQLite-backed Leitner Spaced-Repetition Personal Flashcards."""

    LEITNER_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 14}
    SESSION_TTL_SEC = 1800.0
    MAX_SESSIONS = 256

    _SENSITIVE_PATTERNS = (
        re.compile(r"\b(?:mat khau|password|passwd|api[\s_-]*key|secret[\s_-]*key|so\s+the)\b", re.I),
        re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{12,}|AIza[0-9A-Za-z_\-]{20,}|ghp_[A-Za-z0-9]{20,})\b"),
    )

    def __init__(self, db_path: str = None):
        self._lock = threading.RLock()
        if db_path:
            self.db_path = db_path
        else:
            from lumi_os.paths import DB_PATH
            self.db_path = DB_PATH
        self._active_reviews = {}  # session_id -> {card_id, revealed, updated_at}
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
                    CREATE TABLE IF NOT EXISTS PersonalFlashcards (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        deck TEXT NOT NULL DEFAULT 'general',
                        front TEXT NOT NULL,
                        back TEXT NOT NULL,
                        box_level INTEGER NOT NULL DEFAULT 1,
                        review_count INTEGER NOT NULL DEFAULT 0,
                        correct_count INTEGER NOT NULL DEFAULT 0,
                        next_review_at REAL NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_flashcards_due ON PersonalFlashcards(next_review_at, box_level)"
                )
                conn.commit()
            finally:
                conn.close()

    def _evict_stale_reviews(self, now_ts: float = None):
        now = float(now_ts) if now_ts is not None else time.time()
        expired = [
            sid for sid, st in self._active_reviews.items()
            if (now - float(st.get("updated_at", now))) > self.SESSION_TTL_SEC
        ]
        for sid in expired:
            self._active_reviews.pop(sid, None)
        while len(self._active_reviews) > self.MAX_SESSIONS:
            oldest = min(self._active_reviews.keys(), key=lambda k: float(self._active_reviews[k].get("updated_at", 0.0)))
            self._active_reviews.pop(oldest, None)

    @staticmethod
    def _row_to_dict(row, now_ts: float = None) -> dict:
        if row is None:
            return {}
        now_ref = float(now_ts) if now_ts is not None else time.time()
        nxt = float(row["next_review_at"] or 0.0)
        return {
            "id": int(row["id"]),
            "deck": row["deck"],
            "front": row["front"],
            "back": row["back"],
            "box_level": int(row["box_level"]),
            "review_count": int(row["review_count"]),
            "correct_count": int(row["correct_count"]),
            "next_review_at": nxt,
            "is_due": nxt <= now_ref,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def create_card(self, front: str, back: str, deck: str = "general", now_ts: float = None) -> dict:
        f_raw = str(front or "").strip()
        b_raw = str(back or "").strip()
        if len(f_raw) < 1 or len(b_raw) < 1:
            raise ValueError("Mặt trước và mặt sau của thẻ học không được để trống.")
        combined = f"{f_raw} {b_raw}"
        combined_no = strip_accents(combined.lower())
        if any(p.search(combined) or p.search(combined_no) for p in self._SENSITIVE_PATTERNS):
            raise ValueError("Không lưu mật khẩu, API key hay thông tin nhạy cảm vào thẻ học.")
        clean_f = scrub_secrets(f_raw)[:200]
        clean_b = scrub_secrets(b_raw)[:300]
        clean_deck = re.sub(r"[^a-z0-9_\-]", "_", strip_accents(str(deck or "general").lower())).strip("_")[:40] or "general"
        now_ref = float(now_ts) if now_ts is not None else time.time()
        iso = datetime.fromtimestamp(now_ref, tz=VN_TZ).isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO PersonalFlashcards (deck, front, back, box_level, review_count, correct_count, next_review_at, created_at, updated_at)
                    VALUES (?, ?, ?, 1, 0, 0, ?, ?, ?)
                    """,
                    (clean_deck, clean_f, clean_b, now_ref, iso, iso),
                )
                cid = cur.lastrowid
                conn.commit()
                row = conn.execute("SELECT * FROM PersonalFlashcards WHERE id = ?", (cid,)).fetchone()
                return self._row_to_dict(row, now_ts=now_ref)
            finally:
                conn.close()

    def list_cards(self, deck: str = None, due_only: bool = False, limit: int = 50, now_ts: float = None) -> list:
        try:
            lim = max(1, min(int(limit or 50), 200))
        except (TypeError, ValueError):
            lim = 50
        now_ref = float(now_ts) if now_ts is not None else time.time()
        with self._lock:
            conn = self._connect()
            try:
                clauses = []
                params = []
                if deck:
                    clauses.append("deck = ?")
                    params.append(str(deck).strip().lower())
                if due_only:
                    clauses.append("next_review_at <= ?")
                    params.append(now_ref)
                where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
                rows = conn.execute(
                    f"SELECT * FROM PersonalFlashcards {where_sql} ORDER BY box_level ASC, next_review_at ASC, id ASC LIMIT ?",
                    (*params, lim),
                ).fetchall()
                return [self._row_to_dict(r, now_ts=now_ref) for r in rows]
            finally:
                conn.close()

    def get_card(self, card_id: int, now_ts: float = None) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM PersonalFlashcards WHERE id = ?", (int(card_id),)).fetchone()
                return self._row_to_dict(row, now_ts=now_ts) if row else None
            finally:
                conn.close()

    def record_review(self, card_id: int, remembered: bool, now_ts: float = None) -> dict:
        now_ref = float(now_ts) if now_ts is not None else time.time()
        iso = datetime.fromtimestamp(now_ref, tz=VN_TZ).isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM PersonalFlashcards WHERE id = ?", (int(card_id),)).fetchone()
                if not row:
                    return None
                cur_box = int(row["box_level"] or 1)
                new_box = min(5, cur_box + 1) if remembered else 1
                wait_days = self.LEITNER_DAYS.get(new_box, 1)
                next_due = now_ref + wait_days * 86400.0
                new_rev = int(row["review_count"] or 0) + 1
                new_ok = int(row["correct_count"] or 0) + (1 if remembered else 0)
                conn.execute(
                    """
                    UPDATE PersonalFlashcards
                    SET box_level = ?, review_count = ?, correct_count = ?, next_review_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_box, new_rev, new_ok, next_due, iso, int(card_id)),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM PersonalFlashcards WHERE id = ?", (int(card_id),)).fetchone()
                return self._row_to_dict(updated, now_ts=now_ref)
            finally:
                conn.close()

    def delete_card(self, card_id: int = None, clear_all: bool = False) -> int:
        with self._lock:
            conn = self._connect()
            try:
                if clear_all:
                    cur = conn.execute("DELETE FROM PersonalFlashcards")
                elif card_id is not None:
                    cur = conn.execute("DELETE FROM PersonalFlashcards WHERE id = ?", (int(card_id),))
                else:
                    return 0
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()

    def get_summary(self, now_ts: float = None) -> dict:
        now_ref = float(now_ts) if now_ts is not None else time.time()
        with self._lock:
            conn = self._connect()
            try:
                total = conn.execute("SELECT COUNT(*) FROM PersonalFlashcards").fetchone()[0]
                due = conn.execute("SELECT COUNT(*) FROM PersonalFlashcards WHERE next_review_at <= ?", (now_ref,)).fetchone()[0]
                mastered = conn.execute("SELECT COUNT(*) FROM PersonalFlashcards WHERE box_level >= 4").fetchone()[0]
                return {"total": int(total), "due": int(due), "mastered": int(mastered)}
            finally:
                conn.close()

    def has_active_review(self, session_id: str) -> bool:
        with self._lock:
            self._evict_stale_reviews()
            return str(session_id or "default_session") in self._active_reviews

    # ------------------------------------------------------------------
    # Natural VI/EN Voice Routing
    # ------------------------------------------------------------------

    def is_flashcard_command(self, user_text: str, session_id: str = "default_session") -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        low = strip_accents(user_text.lower().strip())

        if any(k in low for k in (
            "tao the hoc", "them the hoc", "luu the hoc", "tao flashcard", "them flashcard",
            "on the hoc", "kiem tra the hoc", "xem danh sach the hoc", "danh sach the hoc",
            "xoa the hoc", "co bao nhieu the hoc",
            "create flashcard", "add flashcard", "review my flashcard", "list my flashcard", "delete flashcard",
        )):
            return True

        if self.has_active_review(session_id):
            if any(k in low for k in (
                "lat the", "xem dap an", "hien dap an", "flip card", "show answer",
                "nho roi", "da nho", "thuoc roi", "remembered", "got it",
                "chua nho", "quen roi", "chua thuoc", "forgot", "again",
                "dung on the", "thoat on the", "stop review",
            )):
                return True
        return False

    def execute_voice_command(
        self,
        user_text: str,
        target_lang: str = "vi",
        session_id: str = "default_session",
        study_tracker=None,
        now_ts: float = None,
    ) -> dict:
        if not self.is_flashcard_command(user_text, session_id=session_id):
            return None
        sid = str(session_id or "default_session")[:64]
        lang = (str(target_lang or "vi").strip().lower()[:2]) or "vi"
        raw = str(user_text or "").strip()
        low = strip_accents(raw.lower())
        now_ref = float(now_ts) if now_ts is not None else time.time()

        # 1. CREATE CARD ("tạo thẻ học: Front = Back" or "thêm flashcard Front - Back")
        if any(k in low for k in ("tao the hoc", "them the hoc", "luu the hoc", "tao flashcard", "them flashcard", "create flashcard", "add flashcard")):
            body = raw.split(":", 1)[1].strip() if ":" in raw else re.sub(
                r"^(?:tạo|tao|thêm|them|lưu|luu|create|add)\s+(?:thẻ\s+học|the\s+hoc|flashcard)\s*",
                "", raw, flags=re.IGNORECASE
            ).strip()
            parts = re.split(r"\s*(?:=|->|=>| nghĩa là | nghia la | means )\s*", body, maxsplit=1, flags=re.IGNORECASE)
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                txt = (
                    "Please format as: 'create flashcard: Term = Meaning'."
                    if lang == "en"
                    else "Bạn hãy dùng cú pháp 'tạo thẻ học: Mặt trước = Mặt sau' nhé! Ví dụ: 'tạo thẻ học: Algorithm = Thuật toán'."
                )
                return {"text": txt, "expression": "CONFUSED", "intent": "flashcard_format_help", "source": "personal_flashcard_store"}
            try:
                card = self.create_card(parts[0].strip(), parts[1].strip(), now_ts=now_ref)
            except ValueError as ve:
                return {"text": str(ve), "expression": "CONFUSED", "intent": "flashcard_rejected", "source": "personal_flashcard_store"}
            txt = (
                f"Created flashcard #{card['id']}: \"{card['front']}\" -> \"{card['back']}\" (Leitner Box 1)."
                if lang == "en"
                else f"Đã tạo thẻ học số {card['id']}: \"{card['front']}\" = \"{card['back']}\" (Hộp Leitner 1). Khi nào muốn ôn hãy nói 'ôn thẻ học của tôi' nhé!"
            )
            return {
                "text": txt, "expression": "HAPPY", "intent": "flashcard_created",
                "source": "personal_flashcard_store",
                "action": {"type": "FLASHCARD_CARD", "tool": "personal_flashcards", "card": card},
            }

        # 2. DELETE CARD
        if any(k in low for k in ("xoa the hoc", "delete flashcard")):
            m_id = re.search(r"(\d+)", low)
            if m_id:
                cid = int(m_id.group(1))
                cnt = self.delete_card(card_id=cid)
                txt = f"Đã xóa thẻ học số {cid}." if cnt else f"Không tìm thấy thẻ học số {cid}."
                return {"text": txt, "expression": "SPEAKING", "intent": "flashcard_deleted", "source": "personal_flashcard_store", "action": {"deleted_count": cnt}}

        # 3. LIST CARDS
        if any(k in low for k in ("xem danh sach the hoc", "danh sach the hoc", "co bao nhieu the hoc", "list my flashcard")):
            cards = self.list_cards(limit=10, now_ts=now_ref)
            summ = self.get_summary(now_ts=now_ref)
            if not cards:
                txt = "Bạn chưa tạo thẻ học cá nhân nào. Hãy nói 'tạo thẻ học: Từ vựng = Ý nghĩa' để bắt đầu nhé!"
            else:
                preview = "; ".join(f"#{c['id']} {c['front']} (Hộp {c['box_level']})" for c in cards[:6])
                txt = f"Bạn đang có {summ['total']} thẻ học cá nhân ({summ['due']} thẻ đến hạn ôn, {summ['mastered']} thẻ đã vững): {preview}."
            return {
                "text": txt, "expression": "SPEAKING", "intent": "flashcard_list",
                "source": "personal_flashcard_store",
                "action": {"type": "FLASHCARD_LIST", "tool": "personal_flashcards", "summary": summ, "cards": cards},
            }

        # 4. ACTIVE REVIEW COMMANDS (STOP / FLIP / REMEMBERED / FORGOT)
        if self.has_active_review(sid):
            with self._lock:
                st = self._active_reviews.get(sid)
            if any(k in low for k in ("dung on the", "thoat on the", "stop review")):
                with self._lock:
                    self._active_reviews.pop(sid, None)
                return {"text": "Đã dừng phiên ôn thẻ học cá nhân. Hẹn gặp lại ở lượt ôn kế tiếp nhé!", "expression": "HAPPY", "intent": "flashcard_review_stopped", "source": "personal_flashcard_store"}

            if st and any(k in low for k in ("lat the", "xem dap an", "hien dap an", "flip card", "show answer")):
                card = self.get_card(st["card_id"], now_ts=now_ref)
                if card:
                    with self._lock:
                        st["revealed"] = True
                        st["updated_at"] = now_ref
                    txt = f"Đáp án mặt sau của thẻ #{card['id']} (\"{card['front']}\"): \"{card['back']}\". Bạn đã 'nhớ rồi' hay 'chưa nhớ'?"
                    return {
                        "text": txt, "expression": "SPEAKING", "intent": "flashcard_flipped",
                        "source": "personal_flashcard_store",
                        "action": {"type": "FLASHCARD_FLIP", "tool": "personal_flashcards", "card": card},
                    }

            if st and any(k in low for k in ("nho roi", "da nho", "thuoc roi", "remembered", "got it", "chua nho", "quen roi", "chua thuoc", "forgot", "again")):
                remembered = any(k in low for k in ("nho roi", "da nho", "thuoc roi", "remembered", "got it"))
                updated = self.record_review(st["card_id"], remembered=remembered, now_ts=now_ref)
                with self._lock:
                    self._active_reviews.pop(sid, None)
                if study_tracker is not None and updated:
                    try:
                        study_tracker.log_activity("flashcard", topic=updated["front"][:60], minutes=2.0, score=1 if remembered else 0)
                    except Exception:
                        pass
                if updated:
                    wait_d = self.LEITNER_DAYS.get(updated["box_level"], 0)
                    if remembered:
                        txt = f"Xuất sắc! Thẻ \"{updated['front']}\" đã lên Hộp Leitner {updated['box_level']} (hẹn ôn lại sau {wait_d} ngày)."
                    else:
                        txt = f"Không sao nhé! Mình giữ thẻ \"{updated['front']}\" (đáp án: {updated['back']}) ở Hộp Leitner 1 để nhắc bạn ôn lại sớm!"
                    return {
                        "text": txt, "expression": "PRAISING" if remembered else "HAPPY",
                        "intent": "flashcard_reviewed",
                        "source": "personal_flashcard_store",
                        "action": {"type": "FLASHCARD_REVIEWED", "tool": "personal_flashcards", "remembered": remembered, "card": updated},
                    }

        # 5. START REVIEW ("ôn thẻ học của tôi")
        due_cards = self.list_cards(due_only=True, limit=1, now_ts=now_ref)
        if not due_cards:
            due_cards = self.list_cards(due_only=False, limit=1, now_ts=now_ref)
        if not due_cards:
            return {
                "text": "Bạn chưa có thẻ học nào để ôn. Hãy tạo thẻ đầu tiên bằng câu 'tạo thẻ học: Mặt trước = Mặt sau' nhé!",
                "expression": "HAPPY",
                "intent": "flashcard_empty",
                "source": "personal_flashcard_store",
            }
        card = due_cards[0]
        with self._lock:
            self._evict_stale_reviews(now_ref)
            self._active_reviews[sid] = {"card_id": card["id"], "revealed": False, "updated_at": now_ref}
        txt = (
            f"Bắt đầu ôn thẻ học cá nhân #{card['id']} (Hộp Leitner {card['box_level']}): "
            f"Mặt trước là \"{card['front']}\". Bạn hãy nghĩ câu trả lời rồi nói 'lật thẻ' để xem đáp án nhé!"
        )
        return {
            "text": txt, "expression": "HAPPY", "intent": "flashcard_review_started",
            "source": "personal_flashcard_store",
            "action": {"type": "FLASHCARD_REVIEW_PROMPT", "tool": "personal_flashcards", "card": card},
        }


_DEFAULT_FLASHCARD_STORE = None
_FC_LOCK = threading.Lock()


def get_flashcard_store(db_path: str = None) -> PersonalFlashcardStore:
    global _DEFAULT_FLASHCARD_STORE
    if db_path:
        return PersonalFlashcardStore(db_path=db_path)
    with _FC_LOCK:
        if _DEFAULT_FLASHCARD_STORE is None:
            _DEFAULT_FLASHCARD_STORE = PersonalFlashcardStore()
        return _DEFAULT_FLASHCARD_STORE
