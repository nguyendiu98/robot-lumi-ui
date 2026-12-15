#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
legacy_standalone/outbox_sync.py
Tien trinh dong bo nen co khoa luy dang (Idempotent Outbox Worker v9.0):
Day cac su kien tu bang OutboxSyncQueue (SQLite bien) len Laravel Admin MySQL
(/api/v1/sync) khi co mang noi bo, tranh Split-Brain DB.
"""
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import datetime

try:
    from lumi_os.runtime.security import scrub_secrets, validate_outbound_url
except ImportError:
    def scrub_secrets(text, extra_secrets=None):
        return str(text or "")

    def validate_outbound_url(url, allow_loopback=True):
        return (bool(url and str(url).startswith(("http://", "https://"))), "")


class OutboxSyncWorker:
    def __init__(self, db_path: str, interval_s: float = 30.0):
        self.db_path = db_path
        self.interval_s = interval_s
        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self.last_sync_at = ""
        self.last_error = ""

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def enqueue_event(self, idempotency_key: str, event_type: str, payload: dict) -> bool:
        if not self.db_path or not os.path.isfile(self.db_path):
            return False
        now_iso = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO OutboxSyncQueue (
                        idempotency_key, event_type, payload_json, sync_status, retry_count, created_at
                    ) VALUES (?, ?, ?, 'PENDING', 0, ?)
                    """,
                    (idempotency_key, event_type, json.dumps(payload, ensure_ascii=False), now_iso),
                )
                conn.commit()
                return True
            except Exception:
                return False
            finally:
                conn.close()

    def flush_once(self, sync_url: str = None, sync_token: str = None, max_batch: int = 20) -> dict:
        """Đẩy tối đa max_batch sự kiện PENDING/FAILED_RETRY sang máy chủ quản trị."""
        target_url = (sync_url or os.environ.get("LARAVEL_SYNC_URL") or "").strip()
        token = (sync_token or os.environ.get("LARAVEL_SYNC_TOKEN") or os.environ.get("ROBOT_ADMIN_TOKEN") or "").strip()
        if not self.db_path or not os.path.isfile(self.db_path):
            return {"attempted": 0, "synced": 0, "failed": 0, "skipped": "no_db"}
        if not target_url:
            return {"attempted": 0, "synced": 0, "failed": 0, "skipped": "no_sync_url"}

        ok_url, reason_url = validate_outbound_url(target_url, allow_loopback=True)
        if not ok_url:
            self.last_error = f"Blocked sync URL: {reason_url}"
            return {"attempted": 0, "synced": 0, "failed": 0, "skipped": "unsafe_url", "error": reason_url}

        batch_lim = max(1, min(int(max_batch or 20), 100))
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    """
                    SELECT id, idempotency_key, event_type, payload_json, retry_count
                    FROM OutboxSyncQueue
                    WHERE sync_status IN ('PENDING', 'FAILED_RETRY') AND retry_count < 10
                    ORDER BY id ASC LIMIT ?
                    """,
                    (batch_lim,),
                ).fetchall()
            except sqlite3.OperationalError:
                return {"attempted": 0, "synced": 0, "failed": 0, "skipped": "no_table"}
            finally:
                conn.close()

        synced = 0
        failed = 0
        dead_lettered = 0
        now_iso = datetime.now().isoformat(timespec="seconds")
        for r in rows:
            try:
                parsed_payload = json.loads(r["payload_json"])
            except Exception as exc:
                self.last_error = scrub_secrets(f"Corrupt outbox payload id={r['id']}: {exc}")[:260]
                with self._lock:
                    conn = self._connect()
                    try:
                        conn.execute(
                            "UPDATE OutboxSyncQueue SET sync_status='DEAD_LETTER', retry_count=10 WHERE id=?",
                            (r["id"],),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                dead_lettered += 1
                failed += 1
                continue

            body = json.dumps({
                "idempotency_key": r["idempotency_key"],
                "event_type": r["event_type"],
                "payload": parsed_payload,
            }, ensure_ascii=False).encode("utf-8")
            headers = {"Content-Type": "application/json", "X-Idempotency-Key": r["idempotency_key"]}
            if token:
                headers["X-Robot-Token"] = token
                headers["Authorization"] = f"Bearer {token}"
            req = urllib.request.Request(target_url, data=body, headers=headers, method="POST")
            ok = False
            try:
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    ok = 200 <= resp.status < 300
            except Exception as exc:
                self.last_error = scrub_secrets(str(exc))[:260]
                ok = False

            with self._lock:
                conn = self._connect()
                try:
                    if ok:
                        conn.execute(
                            "UPDATE OutboxSyncQueue SET sync_status='SYNCED', synced_at=? WHERE id=?",
                            (now_iso, r["id"]),
                        )
                        synced += 1
                        self.last_sync_at = now_iso
                    else:
                        next_retry = int(r["retry_count"] or 0) + 1
                        next_status = "DEAD_LETTER" if next_retry >= 10 else "FAILED_RETRY"
                        conn.execute(
                            "UPDATE OutboxSyncQueue SET sync_status=?, retry_count=? WHERE id=?",
                            (next_status, next_retry, r["id"]),
                        )
                        if next_status == "DEAD_LETTER":
                            dead_lettered += 1
                        failed += 1
                    conn.commit()
                finally:
                    conn.close()

        return {"attempted": len(rows), "synced": synced, "failed": failed, "dead_lettered": dead_lettered}

    def get_queue_stats(self) -> dict:
        """Return counts per outbox sync_status for diagnostics & monitoring."""
        stats = {"PENDING": 0, "FAILED_RETRY": 0, "SYNCED": 0, "DEAD_LETTER": 0, "last_sync_at": self.last_sync_at, "last_error": self.last_error}
        if not self.db_path or not os.path.isfile(self.db_path):
            return stats
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT sync_status, COUNT(*) AS cnt FROM OutboxSyncQueue GROUP BY sync_status"
                ).fetchall()
                for r in rows:
                    stats[str(r["sync_status"] or "UNKNOWN")] = int(r["cnt"] or 0)
            except sqlite3.OperationalError:
                pass
            finally:
                conn.close()
        return stats

    def start_background(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()

        def _loop():
            while not self._stop_event.wait(self.interval_s):
                try:
                    self.flush_once()
                except Exception:
                    pass

        self._thread = threading.Thread(target=_loop, daemon=True, name="lumi-outbox-sync")
        self._thread.start()

    def stop(self):
        self._stop_event.set()
