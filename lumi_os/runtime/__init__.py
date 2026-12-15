#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runtime subsystem for Robot LUMI OS v10.0."""
from lumi_os.runtime.security import (
    SecurityGuard,
    detect_prompt_injection,
    get_injection_block_reply,
    redact_pii,
    scrub_secrets,
    validate_env_value,
    validate_outbound_url,
)
from lumi_os.runtime.provider_vault import (
    ProviderVault,
    is_gemini_key,
    is_gemini_interactions_model,
    is_real_secret,
    normalize_openai_api_root,
)
from lumi_os.runtime.training import TrainingEngine
from lumi_os.runtime.supervisor import RuntimeSupervisor, DEFAULT_RUNTIME_TUNING, VALID_AI_PERSONA_STYLES
from lumi_os.runtime.outbox import OutboxSyncWorker
from lumi_os.runtime.tts_normalizer import (
    normalize_for_speech,
    normalize_pcm16_wav_bytes,
    segment_multilingual_speech,
    split_sentences_for_streaming,
    get_voice_style_preset,
)
from lumi_os.runtime.media import UNIVERSAL_AUDIO_RESOLVER, _clean_track_meta, _pick_best_audio_format
from lumi_os.runtime.flight_recorder import RobotFlightRecorder, get_flight_recorder
from lumi_os.runtime.auto_qa import run_auto_backend_qa

__all__ = [
    "SecurityGuard",
    "detect_prompt_injection",
    "get_injection_block_reply",
    "redact_pii",
    "scrub_secrets",
    "validate_env_value",
    "validate_outbound_url",
    "ProviderVault",
    "is_gemini_key",
    "is_gemini_interactions_model",
    "is_real_secret",
    "normalize_openai_api_root",
    "TrainingEngine",
    "RuntimeSupervisor",
    "DEFAULT_RUNTIME_TUNING",
    "VALID_AI_PERSONA_STYLES",
    "OutboxSyncWorker",
    "normalize_for_speech",
    "normalize_pcm16_wav_bytes",
    "segment_multilingual_speech",
    "split_sentences_for_streaming",
    "get_voice_style_preset",
    "UNIVERSAL_AUDIO_RESOLVER",
    "_clean_track_meta",
    "_pick_best_audio_format",
    "RobotFlightRecorder",
    "get_flight_recorder",
    "run_auto_backend_qa",
]
