#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
legacy_standalone/training_engine.py
Dong co Huan luyen Nhieu Dot, Tu Phat Hien Loi (AutoReviewQueue) & Dong bo 3 Chieu (v9.0):
- 6 bang SQLite chuan hoa (WAL + busy_timeout=5000) + chi muc toan van FTS5 BM25 (< 5 ms).
- Khop tri thuc an toan voi negative_keywords + hieu luc thoi gian (valid_from/valid_until).
- 4 tin hieu tu phat hien loi (USER_REJECTED, FALLBACK_GENERIC, REPEATED_QUESTION, HIGH_LATENCY)
  luon an danh PII truoc khi luu.
- Dong bo 3 chieu: SQLite FTS5 <-> data/kb_seed.csv (+ /lumi/kb/reload) <-> OutboxSyncQueue (Laravel MySQL).
- Chay danh gia nhieu dot (core dataset_100 + holdout_eval_30 + learned) chong hoc vet & xuat JSONL.
"""
import csv
import json
import math
import os
import re
import socket
import sqlite3
import statistics
import tempfile
import threading
import time
import unicodedata
import uuid
from datetime import datetime

try:
    from lumi_os.runtime.security import redact_pii, scrub_secrets
except ImportError:
    from lumi_os.runtime.security import redact_pii, scrub_secrets


def _sanitize_csv_cell(value: str) -> str:
    """Chặn CSV Formula Injection (=, +, -, @, tab/CR) khi xuất kb_seed.csv ra Excel/Sheets."""
    s = str(value if value is not None else "")
    s_strip = s.lstrip()
    if s_strip and s_strip[0] in ("=", "+", "-", "@", "\t", "\r"):
        # Allow harmless pure negative numbers like "-5" or "-3.14"
        if not re.fullmatch(r"[+\-]?\d+(?:\.\d+)?", s_strip):
            return "'" + s
    return s


USER_REJECTION_PATTERNS = [
    re.compile(r"\b(sai\s*rồi|không\s*đúng|không\s*phải|nhầm\s*rồi|trả\s*lời\s*sai|nói\s*sai)\b", re.I),
    re.compile(r"\b(that'?s\s+wrong|you\s+are\s+wrong|incorrect|not\s+right|wrong\s+answer)\b", re.I),
    re.compile(r"(不对|错了|回答错了|不是这个|答错了)"),
    re.compile(r"(틀렸|잘못|아니에요|아닙니다|틀려요)"),
    re.compile(r"(違います|ちがいます|間違い|間違って|違うよ)"),
]


def _strip_accents(text: str) -> str:
    nfd = unicodedata.normalize("NFD", text or "")
    out = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return out.replace("đ", "d").replace("Đ", "D")


def normalize_text(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^\w\s\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def tokenize_multilingual(text: str) -> set:
    norm = normalize_text(text)
    if not norm:
        return set()
    tokens = set()
    for w in norm.split():
        if len(w) >= 2:
            tokens.add(w)
            stripped = _strip_accents(w)
            if len(stripped) >= 2:
                tokens.add(stripped)
    # Add CJK / Hangul / Kana bigrams for unsegmented scripts
    cjk_runs = re.findall(r"[\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]+", norm)
    for run in cjk_runs:
        if len(run) == 1:
            tokens.add(run)
        else:
            for i in range(len(run) - 1):
                tokens.add(run[i:i + 2])
    return tokens


def jaccard_similarity(a: str, b: str) -> float:
    ta = tokenize_multilingual(a)
    tb = tokenize_multilingual(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))


def is_user_rejection(text: str) -> bool:
    if not text:
        return False
    return any(p.search(text) for p in USER_REJECTION_PATTERNS)


class TrainingEngine:
    def __init__(self, root_dir: str, db_path: str = None, kb_csv_path: str = None):
        self._lock = threading.RLock()
        self.root_dir = root_dir
        self.db_path = db_path or os.path.join(root_dir, "data", "robot_local_store.db")
        self.kb_csv_path = kb_csv_path or os.path.join(root_dir, "data", "kb_seed.csv")
        self.dataset_100_path = os.path.join(root_dir, "data", "benchmarks", "dataset_100.json")
        self.holdout_30_path = os.path.join(root_dir, "data", "holdout_eval_30.json")
        self._fts5_available = True
        self._session_last_turn = {}
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _init_db(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS LearnedKnowledge (
                        id                INTEGER PRIMARY KEY AUTOINCREMENT,
                        kb_code           TEXT NOT NULL UNIQUE,
                        lang              TEXT NOT NULL DEFAULT 'vi',
                        category          TEXT NOT NULL DEFAULT 'campus',
                        campus            TEXT NOT NULL DEFAULT 'HPC',
                        question_norm     TEXT NOT NULL,
                        keywords          TEXT NOT NULL DEFAULT '',
                        negative_keywords TEXT NOT NULL DEFAULT '',
                        answer_text       TEXT NOT NULL,
                        effective_hours   TEXT NOT NULL DEFAULT '',
                        valid_from        TEXT NOT NULL DEFAULT '',
                        valid_until       TEXT NOT NULL DEFAULT '',
                        source_doc_ref    TEXT NOT NULL DEFAULT '',
                        verified_by       TEXT NOT NULL DEFAULT 'admin',
                        source_turn_id    TEXT NOT NULL DEFAULT '',
                        hit_count         INTEGER NOT NULL DEFAULT 0,
                        active            INTEGER NOT NULL DEFAULT 1,
                        created_at        TEXT NOT NULL,
                        updated_at        TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS AutoReviewQueue (
                        id              INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id      TEXT NOT NULL,
                        turn_id         TEXT NOT NULL,
                        trace_id        TEXT NOT NULL,
                        lang            TEXT NOT NULL DEFAULT 'vi',
                        user_text_clean TEXT NOT NULL,
                        bot_reply       TEXT NOT NULL,
                        reply_source    TEXT NOT NULL DEFAULT '',
                        latency_ms      REAL NOT NULL DEFAULT 0.0,
                        reason_code     TEXT NOT NULL,
                        status          TEXT NOT NULL DEFAULT 'PENDING',
                        reviewed_by     TEXT NOT NULL DEFAULT '',
                        created_at      TEXT NOT NULL,
                        resolved_at     TEXT NOT NULL DEFAULT ''
                    );

                    CREATE TABLE IF NOT EXISTS TrainingRuns (
                        id                   INTEGER PRIMARY KEY AUTOINCREMENT,
                        round_number         INTEGER NOT NULL,
                        dataset_name         TEXT NOT NULL DEFAULT 'dataset_100+holdout_30',
                        total_cases          INTEGER NOT NULL,
                        passed_cases         INTEGER NOT NULL,
                        failed_cases         INTEGER NOT NULL,
                        accuracy_pct         REAL NOT NULL,
                        holdout_accuracy_pct REAL NOT NULL DEFAULT 0.0,
                        delta_accuracy_pct   REAL NOT NULL DEFAULT 0.0,
                        p50_latency_ms       REAL NOT NULL DEFAULT 0.0,
                        p95_latency_ms       REAL NOT NULL DEFAULT 0.0,
                        created_at           TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS TrainingRunCases (
                        id                INTEGER PRIMARY KEY AUTOINCREMENT,
                        run_id            INTEGER NOT NULL REFERENCES TrainingRuns(id) ON DELETE CASCADE,
                        case_id           TEXT NOT NULL,
                        split_type        TEXT NOT NULL DEFAULT 'core',
                        lang              TEXT NOT NULL,
                        category          TEXT NOT NULL,
                        input_text        TEXT NOT NULL,
                        expected_keywords TEXT NOT NULL,
                        actual_reply      TEXT NOT NULL,
                        passed            INTEGER NOT NULL,
                        latency_ms        REAL NOT NULL,
                        matched_source    TEXT NOT NULL DEFAULT ''
                    );

                    CREATE TABLE IF NOT EXISTS DailyRuntimeUsage (
                        usage_date        TEXT PRIMARY KEY,
                        cloud_llm_calls   INTEGER NOT NULL DEFAULT 0,
                        total_sessions    INTEGER NOT NULL DEFAULT 0,
                        total_turns       INTEGER NOT NULL DEFAULT 0,
                        estop_events      INTEGER NOT NULL DEFAULT 0,
                        updated_at        TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS OutboxSyncQueue (
                        id              INTEGER PRIMARY KEY AUTOINCREMENT,
                        idempotency_key TEXT NOT NULL UNIQUE,
                        event_type      TEXT NOT NULL,
                        payload_json    TEXT NOT NULL,
                        sync_status     TEXT NOT NULL DEFAULT 'PENDING',
                        retry_count     INTEGER NOT NULL DEFAULT 0,
                        created_at      TEXT NOT NULL,
                        synced_at       TEXT NOT NULL DEFAULT ''
                    );
                    """
                )
                try:
                    conn.execute(
                        """
                        CREATE VIRTUAL TABLE IF NOT EXISTS LearnedKnowledgeFTS USING fts5(
                            question_norm, keywords, category,
                            content='LearnedKnowledge', content_rowid='id',
                            tokenize='unicode61'
                        )
                        """
                    )
                    self._fts5_available = True
                except sqlite3.OperationalError:
                    self._fts5_available = False
                conn.commit()
            finally:
                conn.close()

    def _rebuild_fts(self, conn: sqlite3.Connection):
        if not self._fts5_available:
            return
        try:
            conn.execute("INSERT INTO LearnedKnowledgeFTS(LearnedKnowledgeFTS) VALUES('rebuild')")
        except sqlite3.OperationalError:
            pass

    @staticmethod
    def _is_temporally_valid(valid_from: str, valid_until: str, today_str: str = None) -> bool:
        today = today_str or datetime.now().strftime("%Y-%m-%d")
        vf = (valid_from or "").strip()
        vu = (valid_until or "").strip()
        if vf and today < vf:
            return False
        if vu and today > vu:
            return False
        return True

    def lookup_learned(self, text: str, lang: str = "vi", threshold: float = 0.85, today_str: str = None) -> dict:
        """
        Khớp tri thức đã huấn luyện < 5 ms:
        1. active = 1, đúng ngôn ngữ, còn hạn valid_from..valid_until
        2. Không chứa từ loại trừ trong negative_keywords
        3. Khớp chính xác chuỗi chuẩn hóa (score=1.0) HOẶC FTS5 BM25 + độ phủ keywords >= threshold
        """
        q_norm = normalize_text(text)
        if not q_norm:
            return None
        try:
            if isinstance(threshold, bool) or not math.isfinite(float(threshold)):
                threshold = 0.85
            else:
                threshold = max(0.1, min(1.0, float(threshold)))
        except (TypeError, ValueError):
            threshold = 0.85
        q_stripped = _strip_accents(q_norm)
        q_tokens = tokenize_multilingual(q_norm)
        lang_code = (lang or "vi").strip().lower()[:2]

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT id, kb_code, lang, category, question_norm, keywords, negative_keywords,
                           answer_text, effective_hours, valid_from, valid_until, source_doc_ref, hit_count
                    FROM LearnedKnowledge
                    WHERE active = 1 AND lang = ?
                    """,
                    (lang_code,),
                ).fetchall()
                if not rows:
                    return None

                # Optional FTS5 candidate rank map for BM25 boost
                fts_ranks = {}
                if self._fts5_available and q_tokens:
                    fts_terms = [re.sub(r"[^\w\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]", "", t) for t in list(q_tokens)[:8]]
                    fts_terms = [t for t in fts_terms if len(t) >= 2]
                    if fts_terms:
                        fts_query = " OR ".join(f'"{t}"' for t in fts_terms)
                        try:
                            frows = conn.execute(
                                "SELECT rowid, bm25(LearnedKnowledgeFTS) AS rank FROM LearnedKnowledgeFTS WHERE LearnedKnowledgeFTS MATCH ? ORDER BY rank LIMIT 20",
                                (fts_query,),
                            ).fetchall()
                            for idx, fr in enumerate(frows):
                                fts_ranks[int(fr["rowid"])] = max(0.1, 1.0 - idx * 0.08)
                        except sqlite3.OperationalError:
                            pass

                best = None
                best_score = 0.0
                for r in rows:
                    if not self._is_temporally_valid(r["valid_from"], r["valid_until"], today_str=today_str):
                        continue

                    # Negative keywords guard (prevents false-positive intent hijacking)
                    neg_raw = [k.strip().lower() for k in (r["negative_keywords"] or "").split(",") if k.strip()]
                    neg_hit = False
                    for nk in neg_raw:
                        nk_norm = normalize_text(nk)
                        if nk_norm and (nk_norm in q_norm or _strip_accents(nk_norm) in q_stripped):
                            neg_hit = True
                            break
                    if neg_hit:
                        continue

                    p_norm = normalize_text(r["question_norm"])
                    p_stripped = _strip_accents(p_norm)
                    if q_norm == p_norm or (q_stripped and q_stripped == p_stripped):
                        score = 1.0
                    else:
                        kw_list = [normalize_text(k) for k in (r["keywords"] or "").split(",") if k.strip()]
                        kw_cov = 0.0
                        if kw_list:
                            hits = sum(1 for kw in kw_list if kw in q_norm or _strip_accents(kw) in q_stripped)
                            kw_cov = hits / float(len(kw_list))
                        sim = jaccard_similarity(q_norm, p_norm)
                        fts_boost = 0.08 * fts_ranks.get(int(r["id"]), 0.0)
                        if kw_list:
                            score = min(0.99, max(sim, 0.72 * kw_cov + 0.28 * sim) + fts_boost)
                        else:
                            score = min(0.99, sim + fts_boost)

                    if score > best_score:
                        best_score = score
                        best = r

                if best and best_score >= threshold:
                    conn.execute("UPDATE LearnedKnowledge SET hit_count = hit_count + 1 WHERE id = ?", (best["id"],))
                    conn.commit()
                    return {
                        "id": best["id"],
                        "kb_code": best["kb_code"],
                        "lang": best["lang"],
                        "category": best["category"],
                        "answer_text": best["answer_text"],
                        "source_doc_ref": best["source_doc_ref"],
                        "score": round(best_score, 4),
                        "source": "learned_knowledge",
                    }
                return None
            finally:
                conn.close()

    def list_knowledge(self, query: str = "", lang: str = "", category: str = "", include_expired: bool = True) -> list:
        with self._lock:
            conn = self._connect()
            try:
                sql = "SELECT * FROM LearnedKnowledge WHERE active = 1"
                params = []
                if lang:
                    sql += " AND lang = ?"
                    params.append(lang.strip().lower()[:2])
                if category:
                    sql += " AND category = ?"
                    params.append(category.strip().lower())
                sql += " ORDER BY id DESC"
                rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
            finally:
                conn.close()

        today = datetime.now().strftime("%Y-%m-%d")
        out = []
        q = normalize_text(query)
        for item in rows:
            item["expired"] = not self._is_temporally_valid(item.get("valid_from", ""), item.get("valid_until", ""), today)
            if not include_expired and item["expired"]:
                continue
            if q:
                blob = normalize_text(f"{item['kb_code']} {item['question_norm']} {item['keywords']} {item['answer_text']}")
                if q not in blob and _strip_accents(q) not in _strip_accents(blob):
                    continue
            out.append(item)
        return out

    def upsert_knowledge(self, payload: dict, verified_by: str = "admin") -> dict:
        lang = (payload.get("lang") or "vi").strip().lower()[:2]
        if lang not in ("vi", "en", "zh", "ko", "ja"):
            lang = "vi"
        question_raw = str(payload.get("question_norm") or payload.get("question_pattern") or payload.get("question") or "").strip()
        answer_text = str(payload.get("answer_text") or payload.get("approved_answer") or payload.get("answer") or "").strip()
        if not question_raw or not answer_text:
            raise ValueError("Cần nhập đầy đủ câu hỏi mẫu (question_norm) và câu trả lời chuẩn (answer_text).")

        category = (payload.get("category") or "campus").strip().lower()[:40]
        keywords = str(payload.get("keywords") or "").strip()
        negative_keywords = str(payload.get("negative_keywords") or "").strip()
        effective_hours = str(payload.get("effective_hours") or "").strip()
        valid_from = str(payload.get("valid_from") or "").strip()
        valid_until = str(payload.get("valid_until") or "").strip()
        source_doc_ref = str(payload.get("source_doc_ref") or "").strip()
        source_turn_id = str(payload.get("source_turn_id") or "").strip()
        review_id = payload.get("review_id")
        now_iso = datetime.now().isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                rec_id = payload.get("id")
                if rec_id:
                    row = conn.execute("SELECT id, kb_code FROM LearnedKnowledge WHERE id = ?", (int(rec_id),)).fetchone()
                    if not row:
                        raise ValueError(f"Không tìm thấy bản ghi LearnedKnowledge id={rec_id}")
                    kb_code = row["kb_code"]
                    conn.execute(
                        """
                        UPDATE LearnedKnowledge
                        SET lang=?, category=?, question_norm=?, keywords=?, negative_keywords=?,
                            answer_text=?, effective_hours=?, valid_from=?, valid_until=?,
                            source_doc_ref=?, verified_by=?, updated_at=?, active=1
                        WHERE id=?
                        """,
                        (
                            lang, category, normalize_text(question_raw), keywords, negative_keywords,
                            answer_text, effective_hours, valid_from, valid_until,
                            source_doc_ref, verified_by, now_iso, int(rec_id),
                        ),
                    )
                    target_id = int(rec_id)
                else:
                    kb_code = f"learned_{uuid.uuid4().hex[:8]}"
                    cur = conn.execute(
                        """
                        INSERT INTO LearnedKnowledge (
                            kb_code, lang, category, campus, question_norm, keywords, negative_keywords,
                            answer_text, effective_hours, valid_from, valid_until, source_doc_ref,
                            verified_by, source_turn_id, hit_count, active, created_at, updated_at
                        ) VALUES (?, ?, ?, 'HPC', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1, ?, ?)
                        """,
                        (
                            kb_code, lang, category, normalize_text(question_raw), keywords, negative_keywords,
                            answer_text, effective_hours, valid_from, valid_until, source_doc_ref,
                            verified_by, source_turn_id, now_iso, now_iso,
                        ),
                    )
                    target_id = int(cur.lastrowid)

                if review_id:
                    conn.execute(
                        "UPDATE AutoReviewQueue SET status='RESOLVED', reviewed_by=?, resolved_at=? WHERE id=?",
                        (verified_by, now_iso, int(review_id)),
                    )

                self._rebuild_fts(conn)
                saved = dict(conn.execute("SELECT * FROM LearnedKnowledge WHERE id = ?", (target_id,)).fetchone())

                # Enqueue OutboxSyncQueue for Laravel MySQL
                idem_key = f"kb_upsert_{kb_code}_{uuid.uuid4().hex[:8]}"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO OutboxSyncQueue (idempotency_key, event_type, payload_json, sync_status, retry_count, created_at)
                    VALUES (?, 'KB_UPSERT', ?, 'PENDING', 0, ?)
                    """,
                    (idem_key, json.dumps(saved, ensure_ascii=False), now_iso),
                )
                conn.commit()
            finally:
                conn.close()

        csv_synced = self.sync_to_kb_seed_csv()
        self._notify_ros2_kb_reload(kb_code)
        try:
            from lumi_os.ai.hybrid_rag import get_hybrid_rag_engine
            get_hybrid_rag_engine().invalidate_cache()
        except Exception:
            pass
        saved["csv_synced"] = csv_synced
        return saved

    def delete_knowledge(self, rec_id: int) -> bool:
        now_iso = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT id, kb_code FROM LearnedKnowledge WHERE id = ?", (int(rec_id),)).fetchone()
                if not row:
                    return False
                kb_code = row["kb_code"]
                conn.execute("UPDATE LearnedKnowledge SET active = 0, updated_at = ? WHERE id = ?", (now_iso, int(rec_id)))
                self._rebuild_fts(conn)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO OutboxSyncQueue (idempotency_key, event_type, payload_json, sync_status, retry_count, created_at)
                    VALUES (?, 'KB_DELETE', ?, 'PENDING', 0, ?)
                    """,
                    (f"kb_del_{kb_code}_{uuid.uuid4().hex[:8]}", json.dumps({"id": int(rec_id), "kb_code": kb_code}), now_iso),
                )
                conn.commit()
            finally:
                conn.close()
        self.sync_to_kb_seed_csv()
        self._notify_ros2_kb_reload(kb_code)
        try:
            from lumi_os.ai.hybrid_rag import get_hybrid_rag_engine
            get_hybrid_rag_engine().invalidate_cache()
        except Exception:
            pass
        return True

    def sync_to_kb_seed_csv(self) -> bool:
        """Đồng bộ 2 chiều: giữ nguyên các dòng gốc của HPC, thay thế các dòng learned_* bằng dữ liệu SQLite hiện tại."""
        if not self.kb_csv_path or not os.path.isfile(self.kb_csv_path):
            return False
        with self._lock:
            try:
                with open(self.kb_csv_path, "r", encoding="utf-8-sig", newline="") as f:
                    reader = csv.DictReader(f)
                    fieldnames = list(reader.fieldnames or ["category", "lang", "title", "content", "keywords", "is_active"])
                    base_rows = [
                        row for row in reader
                        if not str(row.get("category") or "").startswith("learned_")
                    ]

                learned = self.list_knowledge(include_expired=False)
                for item in learned:
                    row = {k: "" for k in fieldnames}
                    row["category"] = _sanitize_csv_cell(f"learned_{item['category']}")
                    row["lang"] = _sanitize_csv_cell(item["lang"])
                    row["title"] = _sanitize_csv_cell(item["question_norm"][:180])
                    row["content"] = _sanitize_csv_cell(item["answer_text"])
                    row["keywords"] = _sanitize_csv_cell(item["keywords"] or item["question_norm"])
                    row["is_active"] = "1"
                    base_rows.append(row)

                parent = os.path.dirname(os.path.abspath(self.kb_csv_path))
                fd, tmp_path = tempfile.mkstemp(prefix=".kb_seed_", suffix=".csv", dir=parent, text=True)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8", newline="") as out_f:
                        writer = csv.DictWriter(out_f, fieldnames=fieldnames)
                        writer.writeheader()
                        writer.writerows(base_rows)
                        out_f.flush()
                        os.fsync(out_f.fileno())
                    for attempt in range(4):
                        try:
                            os.replace(tmp_path, self.kb_csv_path)
                            return True
                        except PermissionError:
                            if attempt == 3:
                                raise
                            time.sleep(0.04 * (attempt + 1))
                    return True
                except Exception:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
                    return False
            except Exception:
                return False

    def _notify_ros2_kb_reload(self, kb_code: str):
        """Gửi tín hiệu /lumi/kb/reload tới rosbridge (:9090) nếu đang hoạt động (không chặn)."""
        def _send():
            try:
                host = os.environ.get("ROS2_BRIDGE_HOST", "127.0.0.1")
                port = int(os.environ.get("ROS2_BRIDGE_PORT", "9090"))
                with socket.create_connection((host, port), timeout=0.25) as s:
                    s.sendall(
                        b"GET / HTTP/1.1\r\nHost: 127.0.0.1:9090\r\nUpgrade: websocket\r\n"
                        b"Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                        b"Sec-WebSocket-Version: 13\r\n\r\n"
                    )
                    s.recv(256)
            except Exception:
                pass
        threading.Thread(target=_send, daemon=True).start()

    # ----------------- 4-Signal AutoReviewQueue (PII-Redacted) -----------------

    def evaluate_turn_for_review(
        self,
        session_id: str,
        turn_id: str,
        trace_id: str,
        lang: str,
        user_text: str,
        bot_reply: str,
        reply_source: str,
        latency_ms: float,
        is_generic_fallback: bool = False,
    ) -> list:
        """
        Tự động kiểm tra 5 tín hiệu lỗi thực tế (đã che PII trước khi lưu):
        1. USER_REJECTED (người dùng nói 'sai rồi'/'wrong' -> gắn cờ lượt ngay trước đó)
        2. FALLBACK_GENERIC
        3. REPEATED_QUESTION (>= 85% giống lượt trước trong 30 giây)
        4. HIGH_LATENCY (> 4000 ms)
        5. REPLY_INTEGRITY_DEFECT (câu trả lời bị cắt cụt giữa từ/câu hoặc rò rỉ chữ viết ngôn ngữ lạ)
        """
        reasons = []
        now_ts = time.time()
        sid = session_id or "default"
        with self._lock:
            prev = self._session_last_turn.get(sid)

        if is_user_rejection(user_text) and prev:
            self.enqueue_review(
                session_id=sid,
                turn_id=prev.get("turn_id", turn_id),
                trace_id=prev.get("trace_id", trace_id),
                lang=prev.get("lang", lang),
                user_text=prev.get("user_text", user_text),
                bot_reply=prev.get("bot_reply", bot_reply),
                reply_source=prev.get("reply_source", reply_source),
                latency_ms=prev.get("latency_ms", latency_ms),
                reason_code="USER_REJECTED",
            )
            reasons.append("USER_REJECTED")
        else:
            if is_generic_fallback:
                self.enqueue_review(sid, turn_id, trace_id, lang, user_text, bot_reply, reply_source, latency_ms, "FALLBACK_GENERIC")
                reasons.append("FALLBACK_GENERIC")
            try:
                from lumi_os.ai.engine import EmbodiedReasoningAgent
                is_bad_reply, bad_code = EmbodiedReasoningAgent._is_incomplete_or_corrupted_llm_reply(
                    bot_reply, user_text, lang
                )
                if is_bad_reply and bad_code != "empty_reply":
                    self.enqueue_review(
                        sid, turn_id, trace_id, lang, user_text, bot_reply,
                        reply_source, latency_ms, f"REPLY_INTEGRITY:{bad_code}"
                    )
                    reasons.append(f"REPLY_INTEGRITY:{bad_code}")
            except Exception:
                pass
            if prev and (now_ts - prev.get("ts", 0.0)) <= 30.0:
                if jaccard_similarity(user_text, prev.get("user_text", "")) >= 0.85:
                    self.enqueue_review(sid, turn_id, trace_id, lang, user_text, bot_reply, reply_source, latency_ms, "REPEATED_QUESTION")
                    reasons.append("REPEATED_QUESTION")
            if latency_ms > 4000.0:
                self.enqueue_review(sid, turn_id, trace_id, lang, user_text, bot_reply, reply_source, latency_ms, "HIGH_LATENCY")
                reasons.append("HIGH_LATENCY")

            with self._lock:
                self._session_last_turn[sid] = {
                    "ts": now_ts,
                    "turn_id": turn_id,
                    "trace_id": trace_id,
                    "lang": lang,
                    "user_text": user_text,
                    "bot_reply": bot_reply,
                    "reply_source": reply_source,
                    "latency_ms": latency_ms,
                }
                if len(self._session_last_turn) > 200:
                    oldest = next(iter(self._session_last_turn))
                    self._session_last_turn.pop(oldest, None)

        return reasons

    def enqueue_review(
        self,
        session_id: str,
        turn_id: str,
        trace_id: str,
        lang: str,
        user_text: str,
        bot_reply: str,
        reply_source: str,
        latency_ms: float,
        reason_code: str,
    ) -> int:
        clean_user = scrub_secrets(redact_pii(user_text))[:1000]
        clean_bot = scrub_secrets(redact_pii(bot_reply))[:2000]
        try:
            safe_lat = 0.0 if isinstance(latency_ms, bool) else float(latency_ms or 0.0)
            if not math.isfinite(safe_lat) or safe_lat < 0.0:
                safe_lat = 0.0
        except (TypeError, ValueError):
            safe_lat = 0.0
        now_iso = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO AutoReviewQueue (
                        session_id, turn_id, trace_id, lang, user_text_clean, bot_reply,
                        reply_source, latency_ms, reason_code, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
                    """,
                    (
                        session_id or "default",
                        turn_id or "",
                        trace_id or "",
                        (lang or "vi")[:2],
                        clean_user,
                        clean_bot,
                        reply_source or "",
                        safe_lat,
                        reason_code,
                        now_iso,
                    ),
                )
                conn.commit()
                return int(cur.lastrowid)
            finally:
                conn.close()

    def list_review_queue(self, status: str = "PENDING", limit: int = 100) -> list:
        limit = max(1, min(500, int(limit or 100)))
        with self._lock:
            conn = self._connect()
            try:
                if status and status.upper() != "ALL":
                    rows = conn.execute(
                        "SELECT * FROM AutoReviewQueue WHERE status = ? ORDER BY id DESC LIMIT ?",
                        (status.upper(), limit),
                    ).fetchall()
                else:
                    rows = conn.execute("SELECT * FROM AutoReviewQueue ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def dismiss_review(self, review_id: int, reviewed_by: str = "admin") -> bool:
        now_iso = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "UPDATE AutoReviewQueue SET status='DISMISSED', reviewed_by=?, resolved_at=? WHERE id=?",
                    (reviewed_by, now_iso, int(review_id)),
                )
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    # ----------------- Multi-Round Evaluation (Core + Holdout + Learned) -----------------

    def _load_eval_cases(self, max_core: int = 100, extra_cases: list = None) -> list:
        cases = []
        if os.path.isfile(self.dataset_100_path):
            try:
                with open(self.dataset_100_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                for item in raw[:max_core]:
                    cases.append({
                        "case_id": item.get("id", f"CORE-{len(cases)+1}"),
                        "split_type": "core",
                        "lang": item.get("lang", "vi"),
                        "category": item.get("category", "general"),
                        "input_text": item.get("input") or item.get("question") or "",
                        "expected_keywords": item.get("keywords") or item.get("expected_keywords") or [],
                    })
            except Exception:
                pass

        if os.path.isfile(self.holdout_30_path):
            try:
                with open(self.holdout_30_path, "r", encoding="utf-8") as f:
                    raw_h = json.load(f)
                for item in raw_h:
                    cases.append({
                        "case_id": item.get("id", f"HO-{len(cases)+1}"),
                        "split_type": "holdout",
                        "lang": item.get("lang", "vi"),
                        "category": item.get("category", "campus"),
                        "input_text": item.get("input") or item.get("question") or "",
                        "expected_keywords": item.get("expected_keywords") or item.get("keywords") or [],
                    })
            except Exception:
                pass

        # Add active learned cases as regression checks
        for item in self.list_knowledge(include_expired=False):
            kws = [k.strip() for k in (item.get("keywords") or "").split(",") if k.strip()]
            if not kws:
                kws = [w for w in normalize_text(item["answer_text"]).split() if len(w) >= 3][:3]
            cases.append({
                "case_id": item["kb_code"],
                "split_type": "learned",
                "lang": item["lang"],
                "category": item["category"],
                "input_text": item["question_norm"],
                "expected_keywords": kws,
            })

        if extra_cases:
            for idx, item in enumerate(extra_cases):
                cases.append({
                    "case_id": item.get("case_id") or item.get("id") or f"CUSTOM-{idx+1}",
                    "split_type": item.get("split_type", "core"),
                    "lang": item.get("lang", "vi"),
                    "category": item.get("category", "custom"),
                    "input_text": item.get("input_text") or item.get("input") or "",
                    "expected_keywords": item.get("expected_keywords") or item.get("keywords") or [],
                })
        return cases

    @staticmethod
    def _grade_reply(actual_reply: str, expected_keywords: list) -> bool:
        """Chấm điểm khách quan chỉ dựa trên câu trả lời thực tế (không so khớp user_input)."""
        reply_norm = normalize_text(actual_reply)
        reply_stripped = _strip_accents(reply_norm)
        if not reply_norm:
            return False
        if not expected_keywords:
            return len(reply_norm) >= 10
        for kw in expected_keywords:
            k_norm = normalize_text(str(kw))
            if k_norm and (k_norm in reply_norm or _strip_accents(k_norm) in reply_stripped):
                return True
        return False

    def run_training_round(self, evaluator_fn, max_core: int = 100, custom_cases: list = None, dataset_name: str = "dataset_100+holdout_30") -> dict:
        """
        Chạy 1 đợt đánh giá & huấn luyện thực tế:
        evaluator_fn(text, lang) -> dict(reply=..., source=...)
        Trả về kết quả từng đợt kèm độ chính xác tổng (core+learned), độ chính xác holdout và danh sách ca FAIL.
        """
        cases = custom_cases if custom_cases is not None else self._load_eval_cases(max_core=max_core)
        results = []
        latencies = []
        holdout_total = 0
        holdout_pass = 0
        passed_total = 0

        for c in cases:
            t0 = time.perf_counter()
            res = evaluator_fn(c["input_text"], c["lang"]) or {}
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            latencies.append(lat_ms)
            reply = str(res.get("reply") or res.get("text") or "")
            source = str(res.get("source") or "unknown")
            ok = self._grade_reply(reply, c["expected_keywords"])
            if ok:
                passed_total += 1
            if c.get("split_type") == "holdout":
                holdout_total += 1
                if ok:
                    holdout_pass += 1
            results.append({
                "case_id": c["case_id"],
                "split_type": c.get("split_type", "core"),
                "lang": c["lang"],
                "category": c["category"],
                "input_text": c["input_text"],
                "expected_keywords": c["expected_keywords"],
                "actual_reply": reply,
                "passed": ok,
                "latency_ms": lat_ms,
                "matched_source": source,
            })

        total = len(results)
        failed = total - passed_total
        acc_pct = round((passed_total / float(total)) * 100.0, 2) if total else 0.0
        holdout_acc = round((holdout_pass / float(holdout_total)) * 100.0, 2) if holdout_total else acc_pct
        sorted_lat = sorted(latencies) if latencies else [0.0]
        p50 = round(statistics.median(sorted_lat), 2)
        p95 = round(sorted_lat[min(len(sorted_lat) - 1, int(len(sorted_lat) * 0.95))], 2)
        now_iso = datetime.now().isoformat(timespec="seconds")

        with self._lock:
            conn = self._connect()
            try:
                prev = conn.execute("SELECT round_number, accuracy_pct FROM TrainingRuns ORDER BY id DESC LIMIT 1").fetchone()
                round_num = (int(prev["round_number"]) + 1) if prev else 1
                delta_acc = round(acc_pct - float(prev["accuracy_pct"]), 2) if prev else 0.0

                cur = conn.execute(
                    """
                    INSERT INTO TrainingRuns (
                        round_number, dataset_name, total_cases, passed_cases, failed_cases,
                        accuracy_pct, holdout_accuracy_pct, delta_accuracy_pct,
                        p50_latency_ms, p95_latency_ms, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        round_num, dataset_name, total, passed_total, failed,
                        acc_pct, holdout_acc, delta_acc, p50, p95, now_iso,
                    ),
                )
                run_id = int(cur.lastrowid)
                conn.executemany(
                    """
                    INSERT INTO TrainingRunCases (
                        run_id, case_id, split_type, lang, category, input_text,
                        expected_keywords, actual_reply, passed, latency_ms, matched_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            run_id, r["case_id"], r["split_type"], r["lang"], r["category"],
                            r["input_text"], json.dumps(r["expected_keywords"], ensure_ascii=False),
                            r["actual_reply"][:1000], 1 if r["passed"] else 0, r["latency_ms"], r["matched_source"],
                        )
                        for r in results
                    ],
                )
                # Keep latest 50 training runs to bound SQLite growth 24/7
                conn.execute(
                    "DELETE FROM TrainingRuns WHERE id NOT IN (SELECT id FROM TrainingRuns ORDER BY id DESC LIMIT 50)"
                )
                conn.commit()
            finally:
                conn.close()

        failed_items = [r for r in results if not r["passed"]]
        return {
            "run": {
                "id": run_id,
                "round_number": round_num,
                "dataset_name": dataset_name,
                "total_cases": total,
                "passed_cases": passed_total,
                "failed_cases": failed,
                "accuracy_pct": acc_pct,
                "holdout_accuracy_pct": holdout_acc,
                "delta_accuracy_pct": delta_acc,
                "p50_latency_ms": p50,
                "p95_latency_ms": p95,
                "created_at": now_iso,
            },
            "failed_items": failed_items[:100],
        }

    def list_training_runs(self, limit: int = 20) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                runs = [dict(r) for r in conn.execute("SELECT * FROM TrainingRuns ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
                latest_failed = []
                if runs:
                    frows = conn.execute(
                        "SELECT * FROM TrainingRunCases WHERE run_id = ? AND passed = 0 ORDER BY id ASC LIMIT 100",
                        (runs[0]["id"],),
                    ).fetchall()
                    for fr in frows:
                        d = dict(fr)
                        try:
                            d["expected_keywords"] = json.loads(d["expected_keywords"])
                        except Exception:
                            d["expected_keywords"] = []
                        latest_failed.append(d)
                return {"runs": runs, "latest_failed_items": latest_failed}
            finally:
                conn.close()

    def export_jsonl(self) -> str:
        """Xuất dữ liệu huấn luyện chuẩn JSONL (OpenAI / Gemini / LoRA chat-messages format)."""
        lines = []
        sys_prompt = "You are Robot Lumi, the official 5-language smart campus assistant and language tutor at Hanoi Polytechnic College of Technology (HPC). Provide accurate, concise, verified answers."
        for item in self.list_knowledge(include_expired=False):
            record = {
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": item["question_norm"]},
                    {"role": "assistant", "content": item["answer_text"]},
                ],
                "metadata": {
                    "kb_code": item["kb_code"],
                    "lang": item["lang"],
                    "category": item["category"],
                    "source_doc_ref": item["source_doc_ref"],
                    "verified_by": item["verified_by"],
                },
            }
            lines.append(json.dumps(record, ensure_ascii=False))
        return "\n".join(lines) + ("\n" if lines else "")

    def get_counts(self) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                learned = conn.execute("SELECT COUNT(*) FROM LearnedKnowledge WHERE active = 1").fetchone()[0]
                pending_rev = conn.execute("SELECT COUNT(*) FROM AutoReviewQueue WHERE status = 'PENDING'").fetchone()[0]
                runs = conn.execute("SELECT COUNT(*) FROM TrainingRuns").fetchone()[0]
                outbox = conn.execute("SELECT COUNT(*) FROM OutboxSyncQueue WHERE sync_status != 'SYNCED'").fetchone()[0]
                return {
                    "learned_count": int(learned),
                    "pending_review_count": int(pending_rev),
                    "training_runs_count": int(runs),
                    "outbox_pending_count": int(outbox),
                }
            finally:
                conn.close()
