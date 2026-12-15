#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/runtime/flight_recorder.py
LUMI THESIS CORE v13.0 — Tamper-Evident SHA-256 Hash-Chained Robot Flight Recorder:
  * Immutable black-box audit trail persisted in SQLite WAL (ISO 13482 / safety logging pattern)
  * Every entry links cryptographically via SHA-256(prev_hash | seq | ts | category | event_type | actor | severity | payload)
  * Full cryptographic chain verification (pinpoints exact tampered sequence number)
  * Automatic secret scrubbing + JSON & CSV audit bundle export
"""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from lumi_os.paths import REPO_ROOT
from lumi_os.runtime.security import scrub_secrets

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_FLIGHT_DB = os.path.join(REPO_ROOT, "data", "robot_local_store.db")
GENESIS_HASH = "GENESIS_LUMI_FLIGHT_RECORDER_V13"


def _now_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


@contextlib.contextmanager
def _open_flight_db(db_path: str, init_wal: bool = False):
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


def _compute_entry_hash(
    prev_hash: str,
    seq: int,
    ts: str,
    category: str,
    event_type: str,
    actor: str,
    severity: str,
    payload_json: str,
) -> str:
    material = f"{prev_hash}|{seq}|{ts}|{category}|{event_type}|{actor}|{severity}|{payload_json}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class RobotFlightRecorder:
    """Thread-safe SHA-256 hash-chained safety & operational black-box recorder."""

    VOICE_VERIFY_RE = re.compile(
        r"(?:kiểm tra|kiem tra|xác minh|xac minh|verify|check)\s+(?:toàn vẹn\s+|toan ven\s+)?(?:hộp đen|hop den|flight recorder|black[\s-]*box)",
        re.IGNORECASE,
    )

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_FLIGHT_DB
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        with self._lock:
            with _open_flight_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_flight_log (
                        seq INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts TEXT NOT NULL,
                        category TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        actor TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        prev_hash TEXT NOT NULL,
                        entry_hash TEXT NOT NULL
                    )
                    """
                )
                conn.commit()

    def record(
        self,
        category: str,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
        *,
        actor: str = "lumi_os",
        severity: str = "INFO",
    ) -> Dict[str, Any]:
        cat = str(category or "system")[:32].strip()
        evt = str(event_type or "EVENT")[:48].strip().upper()
        act = str(actor or "lumi_os")[:48].strip()
        sev = str(severity or "INFO").upper()
        if sev not in ("INFO", "WARN", "CRITICAL", "SECURITY"):
            sev = "INFO"

        raw_json = json.dumps(payload or {}, ensure_ascii=False, sort_keys=True, default=str)
        safe_json = scrub_secrets(raw_json)[:2000]
        ts = _now_iso()

        with self._lock:
            with _open_flight_db(self.db_path) as conn:
                last = conn.execute(
                    "SELECT seq, entry_hash FROM lumi_flight_log ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                prev_hash = str(last["entry_hash"]) if last else GENESIS_HASH
                next_seq = (int(last["seq"]) + 1) if last else 1
                entry_hash = _compute_entry_hash(prev_hash, next_seq, ts, cat, evt, act, sev, safe_json)
                conn.execute(
                    """
                    INSERT INTO lumi_flight_log (seq, ts, category, event_type, actor, severity, payload_json, prev_hash, entry_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (next_seq, ts, cat, evt, act, sev, safe_json, prev_hash, entry_hash),
                )
                conn.commit()
                return {
                    "seq": next_seq,
                    "ts": ts,
                    "category": cat,
                    "event_type": evt,
                    "actor": act,
                    "severity": sev,
                    "payload": json.loads(safe_json) if safe_json.startswith("{") else safe_json,
                    "prev_hash": prev_hash,
                    "entry_hash": entry_hash,
                }

    def list_recent(self, limit: int = 30, category: Optional[str] = None) -> List[Dict[str, Any]]:
        lim = max(1, min(200, int(limit or 30)))
        with self._lock:
            with _open_flight_db(self.db_path) as conn:
                if category:
                    rows = conn.execute(
                        "SELECT * FROM lumi_flight_log WHERE category = ? ORDER BY seq DESC LIMIT ?",
                        (str(category).strip(), lim),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM lumi_flight_log ORDER BY seq DESC LIMIT ?",
                        (lim,),
                    ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            try:
                pl = json.loads(r["payload_json"])
            except Exception:
                pl = r["payload_json"]
            out.append({
                "seq": int(r["seq"]),
                "ts": r["ts"],
                "category": r["category"],
                "event_type": r["event_type"],
                "actor": r["actor"],
                "severity": r["severity"],
                "payload": pl,
                "prev_hash": r["prev_hash"],
                "entry_hash": r["entry_hash"],
            })
        return out

    def verify_chain(self) -> Dict[str, Any]:
        """Cryptographically verify the entire SHA-256 chain from genesis to head."""
        with self._lock:
            with _open_flight_db(self.db_path) as conn:
                rows = conn.execute("SELECT * FROM lumi_flight_log ORDER BY seq ASC").fetchall()

        expected_prev = GENESIS_HASH
        verified = 0
        head_hash = GENESIS_HASH
        for r in rows:
            seq = int(r["seq"])
            if str(r["prev_hash"]) != expected_prev:
                return {
                    "valid": False,
                    "total_records": len(rows),
                    "verified_count": verified,
                    "first_broken_seq": seq,
                    "head_hash": head_hash,
                    "reason": f"Đứt gãy liên kết prev_hash tại bản ghi #{seq}",
                }
            recomputed = _compute_entry_hash(
                str(r["prev_hash"]),
                seq,
                str(r["ts"]),
                str(r["category"]),
                str(r["event_type"]),
                str(r["actor"]),
                str(r["severity"]),
                str(r["payload_json"]),
            )
            if recomputed != str(r["entry_hash"]):
                return {
                    "valid": False,
                    "total_records": len(rows),
                    "verified_count": verified,
                    "first_broken_seq": seq,
                    "head_hash": head_hash,
                    "reason": f"Phát hiện chỉnh sửa nội dung (SHA-256 mismatch) tại bản ghi #{seq}",
                }
            expected_prev = recomputed
            head_hash = recomputed
            verified += 1

        return {
            "valid": True,
            "total_records": len(rows),
            "verified_count": verified,
            "first_broken_seq": None,
            "head_hash": head_hash,
            "reason": "Chuỗi băm SHA-256 toàn vẹn 100%, không phát hiện can thiệp trái phép.",
        }

    def export_csv(self, limit: int = 500) -> str:
        items = list(reversed(self.list_recent(limit=limit)))
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["seq", "ts", "category", "event_type", "actor", "severity", "entry_hash", "prev_hash", "payload"])
        for it in items:
            w.writerow([
                it["seq"], it["ts"], it["category"], it["event_type"],
                it["actor"], it["severity"], it["entry_hash"], it["prev_hash"],
                json.dumps(it["payload"], ensure_ascii=False),
            ])
        return buf.getvalue()

    def try_handle_voice(self, user_text: str) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        if not self.VOICE_VERIFY_RE.search(raw):
            return None
        ver = self.verify_chain()
        if ver["valid"]:
            txt = (
                f"Hộp đen Robot LUMI toàn vẹn 100%! Đã xác minh mật mã SHA-256 thành công "
                f"{ver['verified_count']}/{ver['total_records']} bản ghi (Head Hash: {ver['head_hash'][:16]}...)."
            )
            expr = "PRAISING"
        else:
            txt = (
                f"CẢNH BÁO AN TOÀN: Hộp đen Robot phát hiện sai lệch toàn vẹn tại bản ghi #{ver['first_broken_seq']} "
                f"({ver['reason']})."
            )
            expr = "ALERT"
        return {
            "intent": "flight_recorder_verified",
            "source": "robot_flight_recorder",
            "expression": expr,
            "text": txt,
            "action": {"type": "FLIGHT_RECORDER_VERIFY", "verification": ver, "source": "robot_flight_recorder"},
        }


_FLIGHT_LOCK = threading.Lock()
_FLIGHT_SINGLETON: Optional[RobotFlightRecorder] = None


def get_flight_recorder(db_path: Optional[str] = None) -> RobotFlightRecorder:
    global _FLIGHT_SINGLETON
    if db_path:
        return RobotFlightRecorder(db_path=db_path)
    with _FLIGHT_LOCK:
        if _FLIGHT_SINGLETON is None:
            _FLIGHT_SINGLETON = RobotFlightRecorder()
        return _FLIGHT_SINGLETON
