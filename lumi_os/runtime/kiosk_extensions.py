#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Isolated Runtime Extensions for Approved Prompt B Features (Offline Status, Feedback, Handoff)."""
import glob
import os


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

