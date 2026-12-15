#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backward-compatibility entrypoint forwarding to lumi_os.server.app (v10.0)."""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from lumi_os.server.app import *  # noqa: F401,F403,E402
from lumi_os.server.speech import (  # noqa: F401,E402
    _cache_audio,
    _clean_stt_music_hallucinations,
    _enhance_tts_clarity_mp3,
    _find_tts_ffmpeg,
    _get_tts_worker,
    _is_probable_music_wav,
    _isolate_voice_wav_for_stt,
    _normalize_tts_pitch_key,
    _normalize_tts_rate_key,
    _post_whisper_multipart,
    _synthesize_audio_internal,
)
from lumi_os.server.sim3d_bridge import (  # noqa: F401,E402
    _build_enriched_nav_destinations,
    _norm_vn_ascii,
    _ws_pack_masked_text,
)

if __name__ == "__main__":
    run_server()
