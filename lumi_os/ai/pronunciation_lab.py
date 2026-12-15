#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/pronunciation_lab.py
LUMI THESIS CORE v12.0 — Academic 5-Language Pronunciation Lab & Longitudinal Analytics:
  * Exact Word Error Rate (WER) & Character Error Rate (CER) via Levenshtein DP
  * Word-Level Alignment Operations (OK / SUB / DEL / INS)
  * Speech Rate (WPM / CPM) & 5-Language Phonetic Articulation Feedback
  * Persistent Learner Progress Tracking in SQLite WAL
"""
from __future__ import annotations

import contextlib
import math
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents
from lumi_os.paths import REPO_ROOT

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_PRON_DB = os.path.join(REPO_ROOT, "data", "robot_local_store.db")


def _now_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


@contextlib.contextmanager
def _open_pron_db(db_path: str, init_wal: bool = False):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        try:
            if init_wal:
                conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
        except Exception:
            pass
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _clean_units(text: str, lang: str) -> Tuple[List[str], str]:
    """Extract normalized word/character units depending on script family."""
    raw = str(text or "").strip().lower()
    raw = re.sub(r"[^\w\s\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7a3]", " ", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    compact = raw.replace(" ", "")
    if lang in ("zh", "ja"):
        # Character-level units are standard for Chinese & Japanese
        return list(compact), compact
    return ([w for w in raw.split(" ") if w] if raw else []), compact


def levenshtein_align(ref: List[str], hyp: List[str]) -> Tuple[int, List[Dict[str, str]]]:
    """Dynamic programming Levenshtein distance with full operation backtrace (OK/SUB/DEL/INS)."""
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,        # deletion
                dp[i][j - 1] + 1,        # insertion
                dp[i - 1][j - 1] + cost, # match or substitution
            )

    ops: List[Dict[str, str]] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            ops.append({"op": "OK", "ref": ref[i - 1], "hyp": hyp[j - 1]})
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append({"op": "SUB", "ref": ref[i - 1], "hyp": hyp[j - 1]})
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append({"op": "DEL", "ref": ref[i - 1], "hyp": ""})
            i -= 1
        else:
            ops.append({"op": "INS", "ref": "", "hyp": hyp[j - 1]})
            j -= 1
    ops.reverse()
    return dp[n][m], ops


def _diagnose_phonetic_tips(lang: str, alignment: List[Dict[str, str]], wer: float) -> List[str]:
    tips: List[str] = []
    subs = [a for a in alignment if a["op"] == "SUB"]
    dels = [a for a in alignment if a["op"] == "DEL"]

    if wer <= 0.05:
        tips.append("Độ chính xác âm vị rất xuất sắc! Bạn duy trì tốt nhịp điệu và độ rõ từng âm tiết.")
        return tips

    if dels:
        missed = ", ".join(a["ref"] for a in dels[:4])
        tips.append(f"Bị nuốt/thiếu âm tiết ở các từ: {missed}. Hãy đọc chậm và bật rõ âm cuối.")

    if lang == "en":
        for s in subs:
            if "th" in s["ref"]:
                tips.append(f"Từ '{s['ref']}': đặt nhẹ đầu lưỡi giữa hai hàm răng để bật âm xát răng /θ/ hoặc /ð/.")
                break
        if any(s["ref"].endswith(("s", "z", "t", "d", "k", "ed")) for s in subs):
            tips.append("Chú ý phụ âm cuối (ending sounds /s/, /t/, /d/, /k/) để câu tiếng Anh chuẩn tự nhiên.")
    elif lang == "vi":
        for s in subs:
            if strip_accents(s["ref"]) == strip_accents(s["hyp"]):
                tips.append(f"Từ '{s['ref']}' (đọc thành '{s['hyp']}'): đúng vần nhưng lệch thanh điệu — giữ cao độ ổn định.")
                break
            if (s["ref"].startswith("l") and s["hyp"].startswith("n")) or (s["ref"].startswith("n") and s["hyp"].startswith("l")):
                tips.append(f"Phân biệt phụ âm đầu L / N ở từ '{s['ref']}': âm L uốn nhẹ đầu lưỡi chạm lợi trên.")
                break
    elif lang == "zh":
        tips.append("Kiểm soát 4 thanh điệu (đặc biệt thanh 2 lên cao và thanh 4 dứt khoát) cùng cặp âm uốn lưỡi zh/ch/sh.")
    elif lang == "ja":
        tips.append("Chú ý độ dài đều từng phách (mora), giữ đúng trường âm (ー) và âm ngắt (っ).")
    elif lang == "ko":
        tips.append("Chú ý phụ âm cuối Patchim (받침) và quy tắc nối âm (연음) giữa hai âm tiết liền kề.")

    if not tips:
        tips.append("Thử giảm tốc độ đọc xuống ~0.9x và tập trung phát âm rõ từng từ được đánh dấu sai.")
    return tips[:3]


class PronunciationLabEngine:
    """Academic WER/CER/IPA Pronunciation Evaluator + SQLite WAL Longitudinal Analytics."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_PRON_DB
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_pron_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_pronunciation_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        lang TEXT NOT NULL,
                        target_text TEXT NOT NULL,
                        spoken_text TEXT NOT NULL,
                        overall_score REAL NOT NULL,
                        wer REAL NOT NULL,
                        cer REAL NOT NULL,
                        fluency_wpm REAL,
                        sub_count INTEGER NOT NULL DEFAULT 0,
                        del_count INTEGER NOT NULL DEFAULT 0,
                        ins_count INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()

    def evaluate(
        self,
        target_text: str,
        spoken_text: str,
        lang: str = "en",
        duration_ms: Optional[float] = None,
        record: bool = True,
    ) -> Dict[str, Any]:
        lc = (lang or "en").strip().lower()[:2]
        if lc not in ("vi", "en", "zh", "ko", "ja"):
            lc = "en"

        ref_units, ref_compact = _clean_units(target_text, lc)
        hyp_units, hyp_compact = _clean_units(spoken_text, lc)

        if not ref_units:
            return {
                "success": False,
                "error": "Thiếu câu mẫu để chấm điểm phát âm.",
            }

        w_dist, alignment = levenshtein_align(ref_units, hyp_units)
        c_dist, _ = levenshtein_align(list(ref_compact), list(hyp_compact))

        wer = round(min(1.0, w_dist / max(1, len(ref_units))), 4)
        cer = round(min(1.0, c_dist / max(1, len(ref_compact))), 4)

        sub_cnt = sum(1 for a in alignment if a["op"] == "SUB")
        del_cnt = sum(1 for a in alignment if a["op"] == "DEL")
        ins_cnt = sum(1 for a in alignment if a["op"] == "INS")
        ok_cnt = sum(1 for a in alignment if a["op"] == "OK")

        # Weighted academic accuracy score (0..100)
        word_acc = max(0.0, 1.0 - wer)
        char_acc = max(0.0, 1.0 - cer)
        overall_score = round((0.65 * word_acc + 0.35 * char_acc) * 100.0, 1)

        fluency_wpm: Optional[float] = None
        if duration_ms is not None and math.isfinite(float(duration_ms)) and float(duration_ms) >= 300.0:
            minutes = float(duration_ms) / 60000.0
            fluency_wpm = round(len(hyp_units) / max(0.005, minutes), 1)

        grade = (
            "A+ (Xuất sắc)" if overall_score >= 92 else
            "A (Tốt)" if overall_score >= 82 else
            "B (Khá)" if overall_score >= 68 else
            "C (Cần luyện thêm)"
        )
        tips = _diagnose_phonetic_tips(lc, alignment, wer)
        now = _now_iso()

        if record:
            with self._lock:
                with _open_pron_db(self.db_path) as conn:
                    conn.execute(
                        """
                        INSERT INTO lumi_pronunciation_history
                            (lang, target_text, spoken_text, overall_score, wer, cer, fluency_wpm, sub_count, del_count, ins_count, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            lc,
                            str(target_text).strip()[:400],
                            str(spoken_text).strip()[:400],
                            overall_score,
                            wer,
                            cer,
                            fluency_wpm,
                            sub_cnt,
                            del_cnt,
                            ins_cnt,
                            now,
                        ),
                    )
                    conn.commit()

        return {
            "success": True,
            "lang": lc,
            "target_text": str(target_text).strip(),
            "spoken_text": str(spoken_text).strip(),
            "overall_score": overall_score,
            "accuracy_score": overall_score,
            "grade": grade,
            "wer": wer,
            "wer_pct": round(wer * 100.0, 1),
            "cer": cer,
            "cer_pct": round(cer * 100.0, 1),
            "fluency_wpm": fluency_wpm,
            "counts": {
                "ok": ok_cnt,
                "substitutions": sub_cnt,
                "deletions": del_cnt,
                "insertions": ins_cnt,
                "reference_units": len(ref_units),
            },
            "alignment": alignment,
            "phonetic_tips": tips,
            "evaluated_at": now,
        }

    def get_analytics(self, limit: int = 20) -> Dict[str, Any]:
        with self._lock:
            with _open_pron_db(self.db_path) as conn:
                rows = conn.execute(
                    "SELECT * FROM lumi_pronunciation_history ORDER BY id DESC LIMIT ?",
                    (max(1, min(100, int(limit))),),
                ).fetchall()
                agg_rows = conn.execute(
                    """
                    SELECT lang, COUNT(*) AS sessions,
                           ROUND(AVG(overall_score), 1) AS avg_score,
                           ROUND(AVG(wer) * 100.0, 1) AS avg_wer_pct,
                           ROUND(AVG(cer) * 100.0, 1) AS avg_cer_pct,
                           MAX(overall_score) AS best_score
                    FROM lumi_pronunciation_history
                    GROUP BY lang
                    ORDER BY sessions DESC
                    """
                ).fetchall()
                total_row = conn.execute(
                    "SELECT COUNT(*) AS cnt, ROUND(AVG(overall_score), 1) AS avg_all FROM lumi_pronunciation_history"
                ).fetchone()

        return {
            "total_sessions": int(total_row["cnt"] or 0),
            "overall_avg_score": float(total_row["avg_all"] or 0.0),
            "by_language": [dict(r) for r in agg_rows],
            "recent": [dict(r) for r in rows],
        }


_PRON_LOCK = threading.Lock()
_PRON_SINGLETON: Optional[PronunciationLabEngine] = None


def get_pronunciation_lab(db_path: Optional[str] = None) -> PronunciationLabEngine:
    global _PRON_SINGLETON
    if db_path:
        return PronunciationLabEngine(db_path=db_path)
    with _PRON_LOCK:
        if _PRON_SINGLETON is None:
            _PRON_SINGLETON = PronunciationLabEngine()
        return _PRON_SINGLETON
