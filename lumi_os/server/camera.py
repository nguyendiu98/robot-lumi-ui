#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hardware Camera Manager (OpenCV CAP_DSHOW / V4L2) for Robot LUMI OS v10.0."""
import os
import threading
import time


class HardwareCameraManager:
    _cap = None
    _lock = threading.Lock()
    _last_frame = None
    _last_time = 0.0
    _fail_cooldown_until = 0.0
    _fail_count = 0
    _last_error = ""

    @classmethod
    def get_frame(cls):
        with cls._lock:
            now = time.time()
            if cls._last_frame and (now - cls._last_time) < 0.04:
                return cls._last_frame
            if cls._cap is None and now < cls._fail_cooldown_until:
                return cls._last_frame
            try:
                import cv2
                if cls._cap is None or not cls._cap.isOpened():
                    if os.name == 'nt' and hasattr(cv2, 'CAP_DSHOW'):
                        cls._cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    else:
                        cls._cap = cv2.VideoCapture(0)
                if cls._cap and cls._cap.isOpened():
                    ret, frame = cls._cap.read()
                    if ret and frame is not None:
                        ok_enc, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                        if ok_enc and buf is not None:
                            cls._last_frame = buf.tobytes()
                            cls._last_time = now
                            cls._fail_count = 0
                            cls._last_error = ""
                            return cls._last_frame
                # Failed to open or read frame -> back off so HTTP workers do not stall
                cls._fail_count += 1
                cls._fail_cooldown_until = now + min(30.0, 5.0 * cls._fail_count)
                if cls._cap is not None:
                    try:
                        cls._cap.release()
                    except Exception:
                        pass
                    cls._cap = None
            except Exception as exc:
                cls._fail_count += 1
                cls._last_error = str(exc)[:180]
                cls._fail_cooldown_until = now + min(30.0, 5.0 * cls._fail_count)
                cls._cap = None
            return cls._last_frame

    @classmethod
    def get_status(cls) -> dict:
        with cls._lock:
            now = time.time()
            return {
                "opened": bool(cls._cap is not None and cls._cap.isOpened()),
                "has_frame": cls._last_frame is not None,
                "last_frame_age_sec": round(now - cls._last_time, 2) if cls._last_time > 0 else None,
                "fail_count": cls._fail_count,
                "cooldown_remaining_sec": round(max(0.0, cls._fail_cooldown_until - now), 1),
                "last_error": cls._last_error,
            }

    @classmethod
    def release(cls):
        with cls._lock:
            if cls._cap:
                try:
                    cls._cap.release()
                except Exception:
                    pass
                cls._cap = None
            cls._last_frame = None
            cls._fail_cooldown_until = 0.0
            cls._fail_count = 0
