#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/server/telemetry_sse.py
Real-Time Server-Sent Events (SSE) EventBus & Structured Activity Ring Buffer (v10.0).

Features:
- Thread-safe subscriber fan-out with bounded per-client queues (backpressure-safe).
- Structured activity ring buffer (`record_activity`, `get_recent_activity`) with
  automatic secret scrubbing so credentials never leak to the dashboard.
- Telemetry history buffer (last 60 samples of CPU/RAM/Latency) for live sparklines.
"""
import collections
import json
import math
import queue
import threading
import time
import uuid
from datetime import datetime

try:
    from lumi_os.runtime.security import scrub_secrets
except ImportError:
    def scrub_secrets(text, extra_secrets=None):
        return str(text or "")


def _sanitize_sse_value(val, _depth: int = 0):
    """Ensure SSE payloads are strictly finite JSON and secret-scrubbed."""
    if _depth > 10:
        return None
    if isinstance(val, bool) or val is None:
        return val
    if isinstance(val, float):
        return val if math.isfinite(val) else None
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        return scrub_secrets(val)
    if isinstance(val, dict):
        return {str(k): _sanitize_sse_value(v, _depth + 1) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [_sanitize_sse_value(x, _depth + 1) for x in val]
    return scrub_secrets(str(val))


def _safe_int_limit(val, default: int, lo: int, hi: int) -> int:
    if isinstance(val, bool) or val is None:
        return default
    try:
        n = int(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(n, hi))


class RealtimeTelemetryHub:
    """Thread-safe pub/sub event bus for SSE clients + telemetry/activity ring buffers."""

    MAX_SUBSCRIBERS = 64

    def __init__(
        self,
        max_activity: int = 200,
        max_sparkline: int = 60,
        max_client_queue: int = 64,
        max_subscribers: int = 64,
    ):
        self._lock = threading.RLock()
        self._subscribers = {}  # client_id -> queue.Queue (insertion-ordered)
        self._activity = collections.deque(maxlen=max_activity)
        self._sparkline = collections.deque(maxlen=max_sparkline)
        self._max_client_queue = max(8, int(max_client_queue or 64))
        self._max_subscribers = max(4, int(max_subscribers or self.MAX_SUBSCRIBERS))
        self._event_seq = 0
        self.record_activity(
            category="system",
            message="Khởi tạo lõi Robot LUMI OS v10.0 và kênh telemetry thời gian thực (SSE)",
            status="success",
            meta={"version": "10.0.0"},
            broadcast=False,
        )

    def subscribe(self) -> tuple:
        """Register a new SSE client and return (client_id, Queue), bounding total subscribers."""
        cid = uuid.uuid4().hex[:12]
        q = queue.Queue(maxsize=self._max_client_queue)
        with self._lock:
            while len(self._subscribers) >= self._max_subscribers:
                oldest_cid = next(iter(self._subscribers))
                self._subscribers.pop(oldest_cid, None)
            self._subscribers[cid] = q
        return cid, q

    def unsubscribe(self, client_id: str) -> None:
        with self._lock:
            self._subscribers.pop(client_id, None)

    def active_client_count(self) -> int:
        with self._lock:
            return len(self._subscribers)

    def publish(self, event_type: str, payload: dict) -> int:
        """Broadcast an SSE event to all active subscribers. Returns delivered count."""
        with self._lock:
            self._event_seq += 1
            seq = self._event_seq
            targets = list(self._subscribers.items())
        if not targets:
            return 0
        frame = {
            "id": seq,
            "event": str(event_type or "message"),
            "ts": round(time.time(), 3),
            "data": payload if isinstance(payload, dict) else {"value": payload},
        }
        delivered = 0
        for _cid, q in targets:
            try:
                q.put_nowait(frame)
                delivered += 1
            except queue.Full:
                # Drop oldest frame under slow-client backpressure
                try:
                    q.get_nowait()
                    q.put_nowait(frame)
                    delivered += 1
                except Exception:
                    pass
        return delivered

    def record_activity(
        self,
        category: str,
        message: str,
        status: str = "success",
        meta: dict = None,
        broadcast: bool = True,
    ) -> dict:
        """Append a sanitized event to the activity ring buffer and optionally broadcast via SSE."""
        clean_msg = scrub_secrets(str(message or "")).strip()[:320]
        clean_meta = _sanitize_sse_value(meta) if isinstance(meta, dict) else {}
        entry = {
            "id": f"act_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}",
            "ts": round(time.time(), 3),
            "time_str": datetime.now().strftime("%H:%M:%S"),
            "iso": datetime.now().isoformat(timespec="seconds"),
            "category": str(category or "system")[:40],
            "message": clean_msg,
            "status": str(status or "success")[:24],
            "meta": clean_meta,
        }
        with self._lock:
            self._activity.appendleft(entry)
        if broadcast:
            self.publish("activity", entry)
        return entry

    def get_recent_activity(self, limit: int = 50, category: str = None) -> list:
        lim = _safe_int_limit(limit, default=50, lo=1, hi=200)
        cat = (str(category or "")).strip().lower()
        with self._lock:
            items = list(self._activity)
        if cat:
            items = [it for it in items if str(it.get("category", "")).lower() == cat]
        return items[:lim]

    @staticmethod
    def _clean_metric(val):
        if isinstance(val, bool) or val is None:
            return None
        if isinstance(val, (int, float)):
            fv = float(val)
            return round(fv, 1) if math.isfinite(fv) else None
        return None

    def record_telemetry_sample(self, cpu_pct: float = None, ram_pct: float = None, latency_ms: float = None) -> dict:
        """Store a compact finite sample for live dashboard CPU/RAM/Latency sparklines."""
        sample = {
            "ts": round(time.time(), 2),
            "t": datetime.now().strftime("%H:%M:%S"),
            "cpu": self._clean_metric(cpu_pct),
            "ram": self._clean_metric(ram_pct),
            "latency_ms": self._clean_metric(latency_ms),
        }
        with self._lock:
            self._sparkline.append(sample)
        return sample

    def get_telemetry_history(self, limit: int = 40) -> list:
        lim = _safe_int_limit(limit, default=40, lo=1, hi=60)
        with self._lock:
            return list(self._sparkline)[-lim:]

    @staticmethod
    def format_sse(event_type: str, data: dict, event_id: int = None) -> bytes:
        """Serialize a payload to standard RFC 8895 Server-Sent Events wire format."""
        lines = []
        if event_id is not None:
            lines.append(f"id: {event_id}")
        if event_type:
            safe_ev = str(event_type).replace("\r", "").replace("\n", "")
            lines.append(f"event: {safe_ev}")
        safe_data = _sanitize_sse_value(data)
        encoded = json.dumps(safe_data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        lines.append(f"data: {encoded}")
        lines.append("")
        lines.append("")
        return "\n".join(lines).encode("utf-8")


TELEMETRY_HUB = RealtimeTelemetryHub()
