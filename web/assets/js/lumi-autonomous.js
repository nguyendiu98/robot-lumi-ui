/**
 * web/assets/js/lumi-autonomous.js
 * 100% Zero-Touch 24/7 Autonomous Voice Runtime (LUMI-MASTER-SPEC-2026-V9.0).
 *
 * State Machine:
 *   BOOTING -> LISTENING -> DEBOUNCING (650ms) -> PROCESSING -> SPEAKING -> COOLDOWN (450ms) -> LISTENING
 *   + PAUSED_MANUAL, DEGRADED_TEXT_ONLY, ESTOP_LOCKED
 *
 * Capabilities:
 * - Zero-click boot straight into LISTENING
 * - Dual-STT: Web Speech API primary + Web Audio Energy-VAD MediaRecorder -> /api/stt fallback
 * - 650 ms Utterance Debounce + AbortController + (session_id, turn_id) Guard
 * - 1800 ms Filler WAV (/api/audio_fixed/filler_{lang}.wav) with fade-out
 * - 2-Layer Echo-Guard (450 ms cooldown + >= 70% token overlap within 4000 ms)
 * - 45s TTS safety timeout + 5s Watchdog infinite mic recovery (250ms->600ms->1.5s->3s)
 * - Dual-Voice Code-Switching & Sentence-Chunked Gapless Audio Queue + immediate URL.revokeObjectURL
 * - Optional Wake-Word + Follow-Up Window (default 25s)
 * - Periodic /api/autonomous/heartbeat telemetry
 * - UMD export for direct Node.js unit testing
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiAutonomousModule = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const DEFAULT_TUNING = {
    debounce_ms: 650,
    echo_cooldown_ms: 450,
    echo_text_overlap_threshold: 0.70,
    echo_text_window_ms: 4000,
    filler_delay_ms: 1800,
    tts_timeout_ms: 45000,
    watchdog_interval_ms: 5000,
    privacy_reset_sec: 180,
    wake_word_enabled: false,
    wake_words: ['lumi', 'ban lumi', 'bạn lumi', 'hey lumi', 'lumi oi', 'lumi ơi', 'e lumi', 'ê lumi', 'lumi a', 'lumi à'],
    follow_up_window_sec: 25,
    earcon_enabled: true,
    vad_rms_threshold: 0.018,
    vad_silence_ms: 900,
    music_guard_enabled: true,
    require_wake_word_during_music: true,
    mic_auto_gain_control: false,
    mic_device_id: '',
    tts_speaking_rate: 1.0,
    tts_volume_pct: 95,
    vocal_clarity_boost: true,
    unclear_confidence_threshold: 0.42,
    unclear_prompt_cooldown_ms: 8000,
    dual_voice_enabled: true
  };

  const VIRTUAL_LOOPBACK_RE = /stereo\s*mix|what\s*u\s*hear|wave\s*out|loopback|cable\s*output|voicemeeter|vb-audio|monitor\s*of|virtual\s*audio/i;

  const MUSIC_HALLUCINATION_RE = /^\s*(?:[\u266a\u266b\u266c\u2669\s.,!?~*-]+|\[(?:am nhac|âm nhạc|music|nhac nen|nhạc nền|applause|tieng vo tay|tiếng vỗ tay|silence|laughter|blank_audio)\]|\((?:am nhac|âm nhạc|music|nhac nen|nhạc nền|tiếng nhạc|tieng nhac)\)|(?:hãy\s+)?(?:đăng\s*ký|subscribe|like\s*(?:và|and)\s*subscribe)(?:\s+(?:cho\s+)?(?:kênh|channel).*)?[.\s!]*|cảm\s*ơn\s*(?:các\s*bạn\s*)?đã\s*(?:theo\s*dõi|xem\s*video|lắng\s*nghe)[.\s!]*|(?:thank\s+you|thanks?)\s+for\s+watching[.\s!]*|subtitles?\s+by\s+.*|amara\.org.*|(?:mbc|kbs|sbs)\s*뉴스.*|시청해\s*주셔서\s*감사합니다[.\s!]*|구독과\s*좋아요.*|ご視聴ありがとうございました[。\s!！]*|チャンネル登録.*|字幕由.*|请不吝点赞.*|感谢观看[。\s!！]*)\s*$/i;

  function isVirtualLoopbackDeviceLabel(label) {
    return VIRTUAL_LOOPBACK_RE.test(String(label || ''));
  }

  function isMusicHallucinationText(text) {
    const raw = String(text || '').trim();
    if (!raw) return true;
    const stripped = raw.replace(/[\u266a\u266b\u266c\u2669]/g, ' ').replace(/\s+/g, ' ').trim();
    if (!stripped) return true;
    return MUSIC_HALLUCINATION_RE.test(raw) || MUSIC_HALLUCINATION_RE.test(stripped);
  }

  /**
   * Pure 1024-pt FFT Spectral + Temporal Speech-vs-Laptop-Music Classifier (Unit-Testable).
   */
  function classifyAcousticFrame(freqBytes, rms, sampleRate, prevState, opts) {
    const cfg = opts || {};
    const st = prevState || {};
    const sr = Number(sampleRate || 48000);
    const vadThresh = Number(cfg.vadRmsThreshold || 0.018);
    const sysRms = Math.max(0, Number(cfg.sysRms || 0));
    const sysRefActive = Boolean(cfg.sysRefActive) && sysRms >= 0.012;

    let noiseFloor = typeof st.noiseFloor === 'number' ? st.noiseFloor : Math.max(0.004, vadThresh * 0.55);
    const prevActiveWin = Array.isArray(st.activeWindow) ? st.activeWindow.slice(-44) : [];
    const isAboveMin = rms >= Math.max(0.008, vadThresh * 0.65);
    prevActiveWin.push(isAboveMin ? 1 : 0);
    let steadyCount = 0;
    for (let i = 0; i < prevActiveWin.length; i++) steadyCount += prevActiveWin[i];
    const steadyRatio = prevActiveWin.length >= 10 ? (steadyCount / prevActiveWin.length) : 0;

    // Band energies: Bass (40-220Hz), Human Vocal Formants (300-3200Hz), Treble/Cymbals (4200-9000Hz)
    let bassSum = 0, bassCnt = 0;
    let vocalSum = 0, vocalCnt = 0;
    let trebleSum = 0, trebleCnt = 0;
    const bins = freqBytes ? freqBytes.length : 0;
    const binHz = bins > 0 ? (sr / 2) / bins : 0;
    for (let i = 1; i < bins; i++) {
      const hz = i * binHz;
      const mag = Number(freqBytes[i] || 0);
      if (hz >= 40 && hz <= 220) {
        bassSum += mag;
        bassCnt++;
      } else if (hz >= 300 && hz <= 3200) {
        vocalSum += mag;
        vocalCnt++;
      } else if (hz >= 4200 && hz <= 9000) {
        trebleSum += mag;
        trebleCnt++;
      }
    }
    const bassAvg = bassCnt ? (bassSum / bassCnt) : 0;
    const vocalAvg = vocalCnt ? (vocalSum / vocalCnt) : 0;
    const trebleAvg = trebleCnt ? (trebleSum / trebleCnt) : 0;
    const totalAvg = bassAvg + vocalAvg + trebleAvg + 1e-6;
    const vocalRatio = vocalAvg / totalAvg;
    const bassRatio = bassAvg / totalAvg;
    const trebleRatio = trebleAvg / totalAvg;
    const musicBandRatio = (bassAvg * 1.15 + trebleAvg * 0.85) / (vocalAvg + 1e-6);

    const snrRatio = rms / Math.max(0.004, noiseFloor);
    let sourceClass = 'SILENCE';

    if (rms < vadThresh && !sysRefActive) {
      sourceClass = 'SILENCE';
      noiseFloor = noiseFloor * 0.96 + rms * 0.04;
    } else if (sysRefActive) {
      // Direct Laptop System-Audio Reference is live: distinguish near-field external voice spike vs laptop playback bleed
      const clearExternalVoiceSpike =
        rms >= Math.max(vadThresh * 1.45, sysRms * 1.35) &&
        vocalRatio >= 0.56 &&
        bassRatio <= 0.30;
      sourceClass = clearExternalVoiceSpike ? 'HUMAN_VOICE' : 'LAPTOP_MUSIC';
      if (sourceClass === 'LAPTOP_MUSIC') {
        noiseFloor = noiseFloor * 0.94 + rms * 0.06;
      }
    } else if (
      (bins > 0 && ((bassRatio >= 0.42 && trebleRatio >= 0.18) || (musicBandRatio >= 2.20 && trebleRatio >= 0.14) || vocalRatio < 0.22)) ||
      (steadyRatio >= 0.85 && snrRatio < 2.15 && vocalRatio < 0.55)
    ) {
      sourceClass = 'LAPTOP_MUSIC';
      noiseFloor = noiseFloor * 0.94 + rms * 0.06;
    } else if (
      (bins === 0 && rms >= vadThresh) ||
      (vocalRatio >= 0.26 && trebleRatio < 0.24 && snrRatio >= 1.20)
    ) {
      sourceClass = 'HUMAN_VOICE';
    } else {
      sourceClass = 'AMBIENT_NOISE';
      noiseFloor = noiseFloor * 0.95 + rms * 0.05;
    }

    return {
      sourceClass: sourceClass,
      rms: rms,
      sysRms: sysRms,
      sysRefActive: sysRefActive,
      noiseFloor: Math.max(0.003, Math.min(0.18, noiseFloor)),
      activeWindow: prevActiveWin,
      vocalRatio: Number(vocalRatio.toFixed(3)),
      bassRatio: Number(bassRatio.toFixed(3)),
      trebleRatio: Number(trebleRatio.toFixed(3)),
      snrRatio: Number(snrRatio.toFixed(2)),
      steadyRatio: Number(steadyRatio.toFixed(2))
    };
  }

  const LOCALE_MAP = {
    vi: 'vi-VN',
    en: 'en-US',
    zh: 'zh-CN',
    ko: 'ko-KR',
    ja: 'ja-JP'
  };

  function normalizeTokens(str) {
    if (!str) return [];
    return String(str)
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^\p{L}\p{N}\s]/gu, ' ')
      .split(/\s+/)
      .filter(Boolean);
  }

  function computeTextOverlap(transcript, lastBotSpoken) {
    const a = normalizeTokens(transcript);
    const b = normalizeTokens(lastBotSpoken);
    if (!a.length || !b.length) return 0;
    const bSet = new Set(b);
    let hits = 0;
    for (let i = 0; i < a.length; i++) {
      if (bSet.has(a[i])) hits++;
    }
    return hits / a.length;
  }

  const DIRECT_MEDIA_CMD_RE = /\b(?:mo\s+(?:cho\s+(?:minh|toi|em)\s+)?(?:mot\s+|1\s+)?(?:bai|nhac|ca\s+khuc)\s+(?:khac|moi)|bat\s+(?:mot\s+|1\s+)?(?:bai|nhac|ca\s+khuc)\s+(?:khac|moi)|phat\s+(?:mot\s+|1\s+)?(?:bai|nhac|ca\s+khuc)\s+(?:khac|moi)|nghe\s+(?:mot\s+|1\s+)?(?:bai|nhac|ca\s+khuc)\s+(?:khac|moi)|cho\s+(?:minh\s+|toi\s+|em\s+)?(?:mot\s+|1\s+)?(?:bai|nhac)\s+(?:khac|moi)|doi\s+bai(?:\s+khac)?|chuyen\s+bai(?:\s+khac)?|qua\s+bai|sang\s+bai\s+khac|bai\s+khac(?:\s+di)?|bai\s+tiep\s+theo|bai\s+ke\s+tiep|bai\s+sau|bai\s+truoc|bo\s+qua\s+bai|doi\s+nhac|chuyen\s+nhac|nhac\s+khac|tat\s+nhac(?:\s+di)?|dung\s+nhac|ngung\s+nhac|tam\s+dung(?:\s+nhac)?|dung\s+phat|tiep\s+tuc\s+(?:phat|nhac|nghe)|phat\s+tiep|nghe\s+tiep|phat\s+lai|mo\s+lai\s+bai|nho\s+(?:nhac|tieng)|giam\s+am\s+luong|tang\s+am\s+luong|to\s+(?:nhac|tieng)|tat\s+tieng(?:\s+nhac)?|next\s+song|next\s+track|skip\s+(?:this\s+)?song|change\s+song|another\s+song|play\s+(?:another|next)|stop\s+music|turn\s+off\s+music|pause\s+music|resume\s+music|mute\s+music|volume\s+up|volume\s+down|previous\s+song)\b/i;

  const DIRECT_MEDIA_CJK_RE = /(?:换一首歌|换首歌|下一首|换音乐|停止音乐|关掉音乐|暂停音乐|继续播放|不要放歌|다른\s*노래|다음\s*곡|노래\s*바꿔|다른\s*곡|음악\s*꺼|음악\s*멈춰|노래\s*꺼|노래\s*멈춰|계속\s*재생|次の曲|別の曲|曲を変えて|ほかの曲|音楽を止め|音楽停止|音楽を消して|曲をとめて|曲を止めて|音楽を一時停止)/;

  function isDirectMediaControlCommand(text) {
    const raw = String(text || '').trim();
    if (!raw) return false;
    if (raw.length <= 36 && DIRECT_MEDIA_CJK_RE.test(raw)) {
      return true;
    }
    const norm = raw
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/đ/g, 'd')
      .replace(/[^\p{L}\p{N}\s]/gu, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    if (!norm) return false;
    const words = norm.split(' ');
    if (words.length > 10) return false;
    if (norm === 'next' || norm === 'skip' || norm === 'pause' || norm === 'resume' || norm === 'mute') return true;
    return DIRECT_MEDIA_CMD_RE.test(norm);
  }

  function stripWakeWord(text, wakeWords) {
    const raw = String(text || '').trim();
    if (!raw) return { matched: false, cleaned: '' };
    const fold = function (s) {
      return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/\s+/g, ' ').trim();
    };
    const norm = fold(raw);
    const list = (wakeWords || DEFAULT_TUNING.wake_words).slice().sort(function (a, b) {
      return String(b || '').length - String(a || '').length;
    });
    for (let i = 0; i < list.length; i++) {
      const w = fold(list[i]);
      if (!w) continue;
      if (norm === w) {
        return { matched: true, cleaned: '' };
      }
      if (norm.indexOf(w) !== -1) {
        const idx = raw.toLowerCase().indexOf(String(list[i] || '').toLowerCase());
        let cleaned = raw;
        if (idx !== -1) {
          cleaned = (raw.slice(0, idx) + ' ' + raw.slice(idx + list[i].length)).replace(/^[\s,.:;!?-]+/, '').trim();
        } else {
          // Diacritic-tolerant token stripping when raw has accents but wake word does not (#83)
          const rawTokens = raw.split(/\s+/);
          const wTokens = w.split(' ');
          for (let start = 0; start <= rawTokens.length - wTokens.length; start++) {
            const sliceFold = fold(rawTokens.slice(start, start + wTokens.length).join(' ')).replace(/[^\p{L}\p{N}\s]/gu, '').trim();
            if (sliceFold === w) {
              rawTokens.splice(start, wTokens.length);
              cleaned = rawTokens.join(' ').replace(/^[\s,.:;!?-]+/, '').trim();
              break;
            }
          }
        }
        return { matched: true, cleaned: cleaned };
      }
    }
    return { matched: false, cleaned: raw };
  }

  class AutonomousVoiceFSM {
    constructor(options) {
      const opts = options || {};
      this.tuning = Object.assign({}, DEFAULT_TUNING, opts.tuning || {});
      this.state = 'BOOTING';
      this.lang = opts.lang || 'vi';
      this.sessionId = opts.sessionId || ('sess_' + Date.now());
      this.activeTurnId = null;

      this.onStateChange = opts.onStateChange || function () {};
      this.onInterimTranscript = opts.onInterimTranscript || function () {};
      this.onFinalUtterance = opts.onFinalUtterance || function () {};
      this.onUnclearSpeech = opts.onUnclearSpeech || function () {};
      this.onAudioLevel = opts.onAudioLevel || function () {};
      this.onAcousticUpdate = opts.onAcousticUpdate || function () {};
      this.onAcousticBlock = opts.onAcousticBlock || function () {};
      this.onUserVoiceOverMusic = opts.onUserVoiceOverMusic || function () {};
      this.onVoiceError = opts.onVoiceError || function () {};
      this.onLog = opts.onLog || function () {};
      this._vadSttErrors = 0;

      this.recoveryCount = 0;
      this.sttBackendMode = 'NONE'; // WEB_SPEECH | VAD_SERVER | TEXT_ONLY
      this.lastBotSpokenText = '';
      this.lastSpeakEndMs = 0;
      this.followUpUntilMs = 0;
      this.startedAtMs = Date.now();
      this.micActive = false;
      this.activeMicLabel = '';
      this.activeMicIsLoopback = false;
      this.systemAudioLinked = false;
      this.internalMediaPlaying = false;
      this._lastVoiceDuckMs = 0;
      this.musicBlockedCount = 0;
      this.lastAcousticClass = 'SILENCE';

      this._debounceTimer = null;
      this._debounceBuffer = '';
      this._cooldownTimer = null;
      this._fillerTimer = null;
      this._ttsTimeoutTimer = null;
      this._watchdogTimer = null;
      this._heartbeatTimer = null;
      this._restartTimer = null;
      this._backoffStep = 0;
      this._backoffSchedule = [250, 600, 1500, 3000];

      this._recognition = null;
      this._activeController = null;
      this._activeAudio = null;
      this._fillerAudio = null;
      this._lastFillerPlayedMs = 0;
      this._mediaStream = null;
      this._sysAudioStream = null;
      this._sysAnalyser = null;
      this._audioCtx = null;
      this._playbackAudioCtx = null;
      this._playbackChain = null;
      this._analyser = null;
      this._acousticState = { noiseFloor: 0.01, activeWindow: [] };
      this._acousticHistory = []; // rolling 2.6s acoustic class samples
      this._lastAcousticUiPushMs = 0;
      this._meterRaf = null;
      this._vadRecorder = null;
      this._vadChunks = [];
      this._vadSpeaking = false;
      this._vadSilenceStart = 0;
      this._lastUnclearPromptMs = 0;
      this._queueAbort = false;
      this._destroyed = false;
      this._webSpeechNetworkErrors = 0;
    }

    setState(nextState, meta) {
      if (this.state === nextState) return;
      const prev = this.state;
      this.state = nextState;
      this.onStateChange(nextState, prev, meta || {});
    }

    applyTuning(patch) {
      if (!patch || typeof patch !== 'object') return;
      let wakeEnabled = this.tuning.wake_word_enabled;
      if (patch.startup_listen_mode !== undefined) {
        wakeEnabled = String(patch.startup_listen_mode).trim().toUpperCase() === 'WAKE_WORD';
      } else if (patch.wake_word_enabled !== undefined) {
        wakeEnabled = Boolean(patch.wake_word_enabled);
      }

      let wakeWords = this.tuning.wake_words;
      if (typeof patch.wake_words === 'string' && patch.wake_words.trim()) {
        wakeWords = patch.wake_words.split(',').map((s) => s.trim()).filter(Boolean);
      } else if (Array.isArray(patch.wake_words) && patch.wake_words.length) {
        wakeWords = patch.wake_words.slice();
      }

      let vadRms = this.tuning.vad_rms_threshold;
      if (patch.mic_rms_threshold_db !== undefined && !Number.isNaN(Number(patch.mic_rms_threshold_db))) {
        vadRms = Math.max(0.002, Math.min(0.25, Math.pow(10, Number(patch.mic_rms_threshold_db) / 20)));
      } else if (patch.vad_rms_threshold !== undefined) {
        vadRms = Number(patch.vad_rms_threshold);
      }

      let overlapThresh = this.tuning.echo_text_overlap_threshold;
      if (patch.echo_similarity_pct !== undefined && !Number.isNaN(Number(patch.echo_similarity_pct))) {
        overlapThresh = Math.max(0.4, Math.min(0.95, Number(patch.echo_similarity_pct) / 100));
      } else if (patch.echo_text_overlap_threshold !== undefined) {
        overlapThresh = Number(patch.echo_text_overlap_threshold);
      }

      const map = {
        debounce_ms: Number(patch.utterance_debounce_ms ?? patch.debounce_ms ?? this.tuning.debounce_ms),
        echo_cooldown_ms: Number(patch.echo_cooldown_ms ?? patch.echo_guard_cooldown_ms ?? this.tuning.echo_cooldown_ms),
        echo_text_overlap_threshold: overlapThresh,
        filler_delay_ms: Number(patch.filler_audio_delay_ms ?? patch.filler_delay_ms ?? this.tuning.filler_delay_ms),
        tts_timeout_ms: Number(patch.tts_safety_timeout_ms ?? patch.tts_timeout_ms ?? this.tuning.tts_timeout_ms),
        watchdog_interval_ms: Number(patch.watchdog_interval_ms ?? this.tuning.watchdog_interval_ms),
        privacy_reset_sec: Number(patch.privacy_reset_sec ?? this.tuning.privacy_reset_sec),
        wake_word_enabled: wakeEnabled,
        wake_words: wakeWords,
        follow_up_window_sec: Number(patch.followup_window_sec ?? patch.follow_up_window_sec ?? this.tuning.follow_up_window_sec),
        earcon_enabled: patch.earcon_enabled !== undefined ? Boolean(patch.earcon_enabled) : this.tuning.earcon_enabled,
        vad_rms_threshold: vadRms,
        music_guard_enabled: patch.music_guard_enabled !== undefined ? Boolean(patch.music_guard_enabled) : this.tuning.music_guard_enabled,
        require_wake_word_during_music: patch.require_wake_word_during_music !== undefined ? Boolean(patch.require_wake_word_during_music) : this.tuning.require_wake_word_during_music,
        mic_auto_gain_control: patch.mic_auto_gain_control !== undefined ? Boolean(patch.mic_auto_gain_control) : this.tuning.mic_auto_gain_control,
        mic_device_id: patch.mic_device_id !== undefined ? String(patch.mic_device_id || '') : this.tuning.mic_device_id,
        tts_speaking_rate: Number(patch.tts_speaking_rate ?? this.tuning.tts_speaking_rate),
        tts_volume_pct: Number(patch.tts_volume_pct ?? this.tuning.tts_volume_pct),
        vocal_clarity_boost: patch.vocal_clarity_boost !== undefined ? Boolean(patch.vocal_clarity_boost) : this.tuning.vocal_clarity_boost,
        dual_voice_enabled: patch.dual_voice_enabled !== undefined ? Boolean(patch.dual_voice_enabled) : this.tuning.dual_voice_enabled
      };
      this.tuning = Object.assign({}, this.tuning, map);
      this._syncPlaybackClarityGain();
    }

    setLanguage(lang) {
      const code = String(lang || 'vi').slice(0, 2).toLowerCase();
      if (LOCALE_MAP[code] && code !== this.lang) {
        this.lang = code;
        if (this._recognition) {
          this._recognition.lang = LOCALE_MAP[code];
          if (this.state === 'LISTENING') {
            this._restartRecognitionSoon(120);
          }
        }
      }
    }

    setSessionId(sid) {
      this.sessionId = sid || ('sess_' + Date.now());
    }

    setInternalMediaPlaying(playing) {
      this.internalMediaPlaying = Boolean(playing);
    }

    setEstopLocked(locked) {
      if (locked) {
        this.abortActiveTurn('estop');
        this.stopAudioPlayback();
        this._stopRecognition();
        this.playEarcon('estop');
        this.setState('ESTOP_LOCKED', { reason: 'estop' });
      } else if (this.state === 'ESTOP_LOCKED') {
        this.setState('LISTENING', { reason: 'estop_unlocked' });
        this._ensureListeningStarted();
      }
    }

    /* ========================================================================
       2-LAYER ECHO GUARD (PURE & UNIT-TESTABLE)
       ======================================================================== */
    isEchoBlocked(transcript, nowMs) {
      const now = nowMs !== undefined ? nowMs : Date.now();
      if (this.state === 'SPEAKING' || this.state === 'COOLDOWN') {
        return { blocked: true, reason: 'state_speaking_or_cooldown' };
      }
      const sinceEnd = now - this.lastSpeakEndMs;
      if (this.lastSpeakEndMs > 0 && sinceEnd < this.tuning.echo_cooldown_ms) {
        return { blocked: true, reason: 'cooldown_window' };
      }
      if (this.lastBotSpokenText && this.lastSpeakEndMs > 0 && sinceEnd <= this.tuning.echo_text_window_ms) {
        const overlap = computeTextOverlap(transcript, this.lastBotSpokenText);
        if (overlap >= this.tuning.echo_text_overlap_threshold) {
          return { blocked: true, reason: 'text_overlap', overlap: overlap };
        }
      }
      return { blocked: false, reason: null };
    }

    /* ========================================================================
       WAKE-WORD & FOLLOW-UP WINDOW CHECK (PURE & UNIT-TESTABLE)
       ======================================================================== */
    evaluateWakeWord(transcript, nowMs) {
      const now = nowMs !== undefined ? nowMs : Date.now();
      if (!this.tuning.wake_word_enabled) {
        return { accepted: true, text: String(transcript || '').trim(), wokeOnly: false };
      }
      const inFollowUp = now <= this.followUpUntilMs;
      const res = stripWakeWord(transcript, this.tuning.wake_words);
      if (res.matched) {
        this.followUpUntilMs = now + (this.tuning.follow_up_window_sec * 1000);
        if (!res.cleaned) {
          return { accepted: true, text: '', wokeOnly: true };
        }
        return { accepted: true, text: res.cleaned, wokeOnly: false };
      }
      if (inFollowUp) {
        this.followUpUntilMs = now + (this.tuning.follow_up_window_sec * 1000);
        return { accepted: true, text: String(transcript || '').trim(), wokeOnly: false };
      }
      return { accepted: false, text: '', wokeOnly: false };
    }

    /* ========================================================================
       ACOUSTIC MUSIC-GUARD GATE (LAPTOP MUSIC VS. EXTERNAL HUMAN VOICE)
       ======================================================================== */
    recordAcousticSample(sample, nowMs) {
      const now = nowMs !== undefined ? nowMs : Date.now();
      const cls = (sample && sample.sourceClass) || 'SILENCE';
      this.lastAcousticClass = cls;
      this._acousticHistory.push({
        ts: now,
        cls: cls,
        sysActive: Boolean(sample && sample.sysRefActive),
        rms: Number((sample && sample.rms) || 0),
        vocalRatio: Number((sample && sample.vocalRatio) || 0)
      });
      const cutoff = now - 2600;
      while (this._acousticHistory.length > 0 && this._acousticHistory[0].ts < cutoff) {
        this._acousticHistory.shift();
      }
      if (this._acousticHistory.length > 180) {
        this._acousticHistory.splice(0, this._acousticHistory.length - 180);
      }
    }

    getRecentAcousticSummary(nowMs) {
      const now = nowMs !== undefined ? nowMs : Date.now();
      const cutoff = now - 2600;
      let activeFrames = 0;
      let musicFrames = 0;
      let voiceFrames = 0;
      let sysActiveFrames = 0;
      for (let i = 0; i < this._acousticHistory.length; i++) {
        const it = this._acousticHistory[i];
        if (it.ts < cutoff) continue;
        if (it.sysActive) sysActiveFrames++;
        if (it.cls === 'SILENCE') continue;
        activeFrames++;
        if (it.cls === 'LAPTOP_MUSIC') musicFrames++;
        else if (it.cls === 'HUMAN_VOICE') voiceFrames++;
      }
      const musicRatio = activeFrames > 0 ? (musicFrames / activeFrames) : 0;
      const voiceRatio = activeFrames > 0 ? (voiceFrames / activeFrames) : 0;
      const sysPlaying = sysActiveFrames >= 3;
      return {
        activeFrames: activeFrames,
        musicRatio: musicRatio,
        voiceRatio: voiceRatio,
        sysPlaying: sysPlaying,
        musicDetected: sysPlaying || (activeFrames >= 6 && musicRatio >= 0.65)
      };
    }

    evaluateAcousticGate(transcript, confidence, nowMs) {
      const now = nowMs !== undefined ? nowMs : Date.now();
      const clean = String(transcript || '').trim();
      if (!clean || isMusicHallucinationText(clean)) {
        return { allowed: false, text: '', reason: 'music_hallucination' };
      }
      if (!this.tuning.music_guard_enabled) {
        return { allowed: true, text: clean, reason: 'music_guard_disabled' };
      }

      const summary = this.getRecentAcousticSummary(now);
      if (!summary.musicDetected) {
        return { allowed: true, text: clean, reason: 'external_speech_clean' };
      }

      // Laptop music or steady background media is detected!
      // 1) Explicit wake word ("Lumi", "Lumi ơi", "Hey Lumi") ALWAYS breaks through laptop music!
      const wk = stripWakeWord(clean, this.tuning.wake_words);
      if (wk.matched) {
        this.followUpUntilMs = now + (this.tuning.follow_up_window_sec * 1000);
        return {
          allowed: true,
          text: wk.cleaned || clean,
          reason: 'wake_word_over_music',
          wokeOnly: !wk.cleaned
        };
      }

      // 1b) Direct short media-control voice commands ("mở bài khác", "đổi bài", "tắt nhạc", "tạm dừng", "next song")
      // ALWAYS break through music playback so the user can switch/stop songs hands-free!
      const conf = typeof confidence === 'number' ? confidence : 1.0;
      if (isDirectMediaControlCommand(clean) && conf >= 0.30) {
        this.followUpUntilMs = now + (this.tuning.follow_up_window_sec * 1000);
        return {
          allowed: true,
          text: clean,
          reason: 'media_control_over_music'
        };
      }

      // 2) Inside active follow-up window right after saying "Lumi", accept external voice
      if (now <= this.followUpUntilMs && (summary.voiceRatio >= 0.25 || this.internalMediaPlaying) && conf >= 0.50) {
        return { allowed: true, text: clean, reason: 'followup_over_music' };
      }

      // 3) If strict wake-word-during-music protection is enabled, reject song lyrics / laptop audio!
      if (this.tuning.require_wake_word_during_music) {
        return { allowed: false, text: '', reason: 'laptop_music_requires_wake_word', summary: summary };
      }

      // 4) Otherwise allow only unmistakable near-field external voice spike without laptop system audio bleed
      if (!summary.sysPlaying && summary.voiceRatio >= 0.58 && conf >= 0.78) {
        return { allowed: true, text: clean, reason: 'near_field_voice_override' };
      }

      return { allowed: false, text: '', reason: 'laptop_music_blocked', summary: summary };
    }

    /* ========================================================================
       650ms UTTERANCE DEBOUNCE & TURN SUBMISSION
       ======================================================================== */
    handleTranscriptInput(text, isFinal, nowMs, confidence) {
      const clean = String(text || '').trim();
      if (!clean) return;
      if (this.state === 'ESTOP_LOCKED' || this.state === 'PAUSED_MANUAL') return;

      const echo = this.isEchoBlocked(clean, nowMs);
      if (echo.blocked) {
        this.onLog('echo_guard_blocked', echo);
        return;
      }

      if (!isFinal) {
        const gatePreview = this.evaluateAcousticGate(clean, confidence, nowMs);
        if (this.internalMediaPlaying && (gatePreview.allowed || isDirectMediaControlCommand(clean) || stripWakeWord(clean, this.tuning.wake_words).matched)) {
          this.onUserVoiceOverMusic({ kind: 'interim', text: clean });
        }
        if (!gatePreview.allowed) return;
        this.onInterimTranscript(clean);
        return;
      }

      const gate = this.evaluateAcousticGate(clean, confidence, nowMs);
      if (gate.allowed && this.internalMediaPlaying) {
        this.onUserVoiceOverMusic({ kind: 'final', text: gate.text || clean });
      }
      if (!gate.allowed) {
        this.musicBlockedCount += 1;
        this.onInterimTranscript('');
        this.onLog('acoustic_music_blocked', { reason: gate.reason, text: clean.slice(0, 60) });
        this.onAcousticBlock({
          reason: gate.reason,
          blockedCount: this.musicBlockedCount,
          sampleText: clean.slice(0, 60)
        });
        return;
      }
      if (gate.wokeOnly) {
        this.playEarcon('wake');
        this.onInterimTranscript('');
        return;
      }

      const acceptedText = gate.text || clean;
      this._debounceBuffer = this._debounceBuffer ? (this._debounceBuffer + ' ' + acceptedText).trim() : acceptedText;
      this.onInterimTranscript(this._debounceBuffer);
      if (this.state === 'LISTENING') {
        this.setState('DEBOUNCING');
      }

      if (this._debounceTimer) clearTimeout(this._debounceTimer);
      this._debounceTimer = setTimeout(() => {
        this._flushDebouncedUtterance();
      }, this.tuning.debounce_ms);
    }

    _flushDebouncedUtterance() {
      this._debounceTimer = null;
      const utterance = this._debounceBuffer.trim();
      this._debounceBuffer = '';
      if (!utterance) {
        if (this.state === 'DEBOUNCING') this.setState('LISTENING');
        return;
      }
      const wake = this.evaluateWakeWord(utterance);
      if (!wake.accepted) {
        this.onInterimTranscript('');
        if (this.state === 'DEBOUNCING') this.setState('LISTENING');
        return;
      }
      if (wake.wokeOnly) {
        this.playEarcon('wake');
        this.onInterimTranscript('');
        this.setState('LISTENING');
        return;
      }
      this.playEarcon('ack');
      this.beginProcessingTurn(wake.text);
    }

    beginProcessingTurn(text, opts) {
      const turnId = 'turn_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6);
      this.abortActiveTurn('superseded');
      this.activeTurnId = turnId;
      this.setState('PROCESSING', { turnId: turnId });

      const controller = typeof AbortController !== 'undefined' ? new AbortController() : { signal: {}, abort: function () {} };
      this._activeController = controller;

      // Smart Filler Gate: NEVER play repetitive fixed filler WAV for manual text input,
      // MP3/media commands, during active music playback, or within 45s of the last filler clip.
      if (this._fillerTimer) clearTimeout(this._fillerTimer);
      const turnSource = (opts && opts.source) || 'voice';
      const isManualText = turnSource === 'manual';
      const isMediaReq = isDirectMediaControlCommand(text)
        || /\b(mp3|mở\s+bài|bật\s+nhạc|phát\s+nhạc|mở\s+nhạc|đổi\s+bài|bài\s+khác|play\s+)\b/i.test(String(text || ''));
      const nowMs = Date.now();
      const fillerCooldownOk = (nowMs - (this._lastFillerPlayedMs || 0)) >= 45000;
      if (!isManualText && !isMediaReq && !this.internalMediaPlaying && fillerCooldownOk) {
        const smartDelay = Math.max(3200, Number(this.tuning.filler_delay_ms || 1800));
        this._fillerTimer = setTimeout(() => {
          if (this.activeTurnId === turnId && this.state === 'PROCESSING' && !this.internalMediaPlaying) {
            this._lastFillerPlayedMs = Date.now();
            this.playFillerClip(this.lang);
          }
        }, smartDelay);
      }

      this.onFinalUtterance({
        text: text,
        turnId: turnId,
        sessionId: this.sessionId,
        signal: controller.signal,
        source: (opts && opts.source) || 'voice'
      });
      return turnId;
    }

    isTurnCurrent(sessionId, turnId) {
      return !this._destroyed && sessionId === this.sessionId && turnId === this.activeTurnId;
    }

    abortActiveTurn(reason) {
      if (this._debounceTimer) {
        clearTimeout(this._debounceTimer);
        this._debounceTimer = null;
      }
      if (this._fillerTimer) {
        clearTimeout(this._fillerTimer);
        this._fillerTimer = null;
      }
      this._stopFillerWithFade();
      if (this._activeController) {
        try {
          this._activeController.abort(reason || 'cancelled');
        } catch (_e) {}
        this._activeController = null;
      }
      this.activeTurnId = null;
    }

    /* ========================================================================
       AUDIO PLAYBACK: STUDIO VOCAL CLARITY CHAIN, EARCONS, FILLER & GAP-FREE TTS
       ======================================================================== */
    _setMicTracksEnabled(enabled) {
      if (!this._mediaStream || typeof this._mediaStream.getAudioTracks !== 'function') return;
      try {
        const tracks = this._mediaStream.getAudioTracks();
        for (let i = 0; i < tracks.length; i++) {
          tracks[i].enabled = Boolean(enabled);
        }
      } catch (_e) {}
    }

    _ensurePlaybackAudioGraph() {
      if (typeof window === 'undefined') return null;
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return null;
      try {
        if (!this._playbackAudioCtx || this._playbackAudioCtx.state === 'closed') {
          this._playbackAudioCtx = new AudioCtx();
          this._playbackChain = null;
        }
        if (this._playbackAudioCtx.state === 'suspended' && typeof this._playbackAudioCtx.resume === 'function') {
          this._playbackAudioCtx.resume().catch(function () {});
        }
        if (!this._playbackChain) {
          const ctx = this._playbackAudioCtx;
          const highpass = ctx.createBiquadFilter();
          highpass.type = 'highpass';
          highpass.frequency.value = 85;
          highpass.Q.value = 0.7;

          const presence = ctx.createBiquadFilter();
          presence.type = 'peaking';
          presence.frequency.value = 2800;
          presence.Q.value = 1.1;
          presence.gain.value = this.tuning.vocal_clarity_boost !== false ? 3.5 : 0;

          const compressor = ctx.createDynamicsCompressor();
          compressor.threshold.value = -20;
          compressor.knee.value = 18;
          compressor.ratio.value = 3.2;
          compressor.attack.value = 0.005;
          compressor.release.value = 0.08;

          const masterGain = ctx.createGain();
          highpass.connect(presence);
          presence.connect(compressor);
          compressor.connect(masterGain);
          masterGain.connect(ctx.destination);

          this._playbackChain = { highpass, presence, compressor, masterGain };
          this._syncPlaybackClarityGain();
        }
        return this._playbackChain;
      } catch (_e) {
        return null;
      }
    }

    _syncPlaybackClarityGain() {
      if (!this._playbackChain) return;
      const boostOn = this.tuning.vocal_clarity_boost !== false;
      const volPct = Math.max(0, Math.min(100, Number(this.tuning.tts_volume_pct ?? 95)));
      try {
        this._playbackChain.presence.gain.value = boostOn ? 3.5 : 0;
        this._playbackChain.masterGain.gain.value = Math.max(0, Math.min(1.4, (volPct / 100) * (boostOn ? 1.22 : 1.0)));
      } catch (_e) {}
    }

    _attachClarityGraphToElement(audio, baseScale) {
      const volPct = Math.max(0, Math.min(100, Number(this.tuning.tts_volume_pct ?? 95)));
      const scale = baseScale !== undefined ? baseScale : 1.0;
      const chain = this._ensurePlaybackAudioGraph();
      if (chain && this._playbackAudioCtx && typeof this._playbackAudioCtx.createMediaElementSource === 'function') {
        try {
          this._syncPlaybackClarityGain();
          const srcNode = this._playbackAudioCtx.createMediaElementSource(audio);
          srcNode.connect(chain.highpass);
          audio.volume = Math.max(0, Math.min(1, scale));
          return srcNode;
        } catch (_e) {
          // Fallback to direct element volume below
        }
      }
      audio.volume = Math.max(0, Math.min(1, (volPct / 100) * scale));
      return null;
    }

    playEarcon(kind) {
      if (!this.tuning.earcon_enabled || typeof Audio === 'undefined') return;
      const earconMap = {
        boot: 'earcon_boot_ready.wav',
        wake: 'earcon_wake_ack.wav',
        ack: 'earcon_wake_ack.wav',
        barge_in: 'earcon_barge_in.wav',
        done: 'earcon_privacy_clear.wav',
        privacy: 'earcon_privacy_clear.wav',
        error: 'earcon_barge_in.wav',
        estop: 'earcon_estop_alert.wav'
      };
      const file = earconMap[kind];
      if (!file) return;
      try {
        const a = new Audio('/api/audio_fixed/' + file);
        a.volume = kind === 'estop' ? 0.72 : 0.32;
        const p = a.play();
        if (p && typeof p.catch === 'function') p.catch(function () {});
      } catch (_e) {}
    }

    playFillerClip(lang) {
      if (typeof Audio === 'undefined') return;
      const code = LOCALE_MAP[lang] ? lang : 'vi';
      try {
        this._stopFillerWithFade(true);
        const a = new Audio('/api/audio_fixed/filler_' + code + '.wav');
        this._attachClarityGraphToElement(a, 0.92);
        this._fillerAudio = a;
        const p = a.play();
        if (p && typeof p.catch === 'function') p.catch(function () {});
      } catch (_e) {}
    }

    _stopFillerWithFade(immediate) {
      const a = this._fillerAudio;
      this._fillerAudio = null;
      if (!a) return;
      try {
        if (immediate) {
          a.pause();
          a.currentTime = 0;
          return;
        }
        // 30ms fade-out ramp to prevent speaker click/pop
        a.volume = Math.min(a.volume || 0.8, 0.15);
        setTimeout(() => {
          try {
            a.pause();
            a.currentTime = 0;
          } catch (_e) {}
        }, 30);
      } catch (_e) {}
    }

    async playRepeatPrompt(lang, reason) {
      const now = Date.now();
      const cooldown = Number(this.tuning.unclear_prompt_cooldown_ms || 8000);
      if (reason !== 'manual_test' && (now - this._lastUnclearPromptMs) < cooldown) {
        return false;
      }
      if (reason !== 'manual_test' && this.tuning.music_guard_enabled) {
        const recent = this.getRecentAcousticSummary(now);
        if (recent.musicDetected || this.lastAcousticClass === 'LAPTOP_MUSIC') {
          this.onLog('repeat_suppressed_during_laptop_music', { reason: reason });
          return false;
        }
      }
      if (this.state === 'ESTOP_LOCKED' || this.state === 'PROCESSING' || this.state === 'SPEAKING' || this._destroyed) {
        if (reason !== 'manual_test') return false;
      }
      this._lastUnclearPromptMs = now;
      const code = LOCALE_MAP[lang] ? lang : (LOCALE_MAP[this.lang] ? this.lang : 'vi');
      this.onUnclearSpeech({ lang: code, reason: reason || 'low_confidence' });
      if (typeof Audio === 'undefined') return false;

      const fallbackTextMap = {
        vi: 'Xin lỗi, môi trường hơi ồn nên Lumi chưa nghe rõ. Bạn vui lòng nói lại gần hơn một chút nhé.',
        en: 'Sorry, the hall is a bit noisy. Could you please repeat your question clearly?',
        zh: '抱歉，周围环境有些嘈杂，请您再清楚地说一遍好吗？',
        ko: '죄송합니다. 주변이 다소 시끄러워 잘 듣지 못했습니다. 다시 한 번 말씀해 주시겠어요?',
        ja: '申し訳ありません。周囲が少し騒がしいため、もう一度はっきりお話しいただけますか？'
      };
      const promptText = fallbackTextMap[code] || fallbackTextMap.vi;

      this._queueAbort = false;
      this._stopFillerWithFade(true);
      this._stopRecognition();
      this._setMicTracksEnabled(false);
      this.setState('SPEAKING');

      try {
        const audio = new Audio('/api/audio_fixed/repeat_' + code + '.wav');
        this._attachClarityGraphToElement(audio, 1.0);
        this._activeAudio = audio;
        await new Promise((resolve) => {
          let done = false;
          const finish = () => {
            if (done) return;
            done = true;
            resolve();
          };
          audio.onended = finish;
          audio.onerror = finish;
          const p = audio.play();
          if (p && typeof p.catch === 'function') p.catch(finish);
        });
      } catch (_e) {
        if (!this._queueAbort) {
          await this._playBrowserSpeechFallback(promptText, code);
        }
      } finally {
        if (this._activeAudio) this._activeAudio = null;
      }

      if (this.state === 'SPEAKING') {
        this._enterCooldownThenListen(promptText);
      }
      return true;
    }

    stopAudioPlayback() {
      this._queueAbort = true;
      this._stopFillerWithFade(true);
      if (this._ttsTimeoutTimer) {
        clearTimeout(this._ttsTimeoutTimer);
        this._ttsTimeoutTimer = null;
      }
      if (this._activeAudio) {
        try {
          this._activeAudio.pause();
          this._activeAudio.src = '';
        } catch (_e) {}
        this._activeAudio = null;
      }
      if (typeof window !== 'undefined' && window.speechSynthesis) {
        try {
          window.speechSynthesis.cancel();
        } catch (_e) {}
      }
    }

    async _fetchTtsBlob(text, lang, opts) {
      if (typeof fetch === 'undefined') return null;
      const rateVal = Number(this.tuning.tts_speaking_rate || 1.0);
      const params = new URLSearchParams({
        text: text,
        lang: lang || 'vi',
        gender: (opts && opts.gender) || '',
        style: (opts && opts.style) || ''
      });
      if (Math.abs(rateVal - 1.0) > 0.01) {
        params.set('rate', rateVal.toFixed(2) + 'x');
      }
      try {
        const resp = await fetch('/api/tts?' + params.toString(), {
          signal: this._activeController ? this._activeController.signal : undefined
        });
        if (!resp.ok) return null;
        const blob = await resp.blob();
        if (!blob || blob.size < 100) return null;
        return blob;
      } catch (_e) {
        return null;
      }
    }

    async _playBlobAudio(blob) {
      if (!blob || typeof Audio === 'undefined' || typeof URL === 'undefined') return false;
      let objectUrl = null;
      let srcNode = null;
      try {
        objectUrl = URL.createObjectURL(blob);
        const audio = new Audio(objectUrl);
        srcNode = this._attachClarityGraphToElement(audio, 1.0);
        this._activeAudio = audio;

        await new Promise((resolve) => {
          let done = false;
          const finish = () => {
            if (done) return;
            done = true;
            resolve();
          };
          audio.onended = finish;
          audio.onerror = finish;
          const p = audio.play();
          if (p && typeof p.catch === 'function') {
            p.catch(finish);
          }
        });
        return true;
      } catch (_e) {
        return false;
      } finally {
        if (srcNode && typeof srcNode.disconnect === 'function') {
          try { srcNode.disconnect(); } catch (_e) {}
        }
        if (this._activeAudio) this._activeAudio = null;
        if (objectUrl && typeof URL !== 'undefined' && URL.revokeObjectURL) {
          try {
            URL.revokeObjectURL(objectUrl);
          } catch (_e) {}
        }
      }
    }

    async speakSegments(segments, voiceOpts) {
      const opts = voiceOpts || {};
      if (this._fillerTimer) {
        clearTimeout(this._fillerTimer);
        this._fillerTimer = null;
      }
      // Stop filler immediately so real AI reply never overlaps filler clip
      this._stopFillerWithFade(true);

      const validSegs = (segments || []).filter((s) => s && String(s.text || '').trim().length > 0);
      if (!validSegs.length) {
        this._enterCooldownThenListen('');
        return;
      }

      const fullSpoken = validSegs.map((s) => s.text).join(' ');
      this._queueAbort = false;
      this._stopRecognition();
      // Mute mic monitor stream while speaking to prevent Windows/Chrome AEC speaker ducking
      this._setMicTracksEnabled(false);
      this.setState('SPEAKING');

      // 45s hard safety timeout so robot NEVER stays stuck in SPEAKING
      if (this._ttsTimeoutTimer) clearTimeout(this._ttsTimeoutTimer);
      this._ttsTimeoutTimer = setTimeout(() => {
        if (this.state === 'SPEAKING') {
          this.onLog('tts_safety_timeout', { timeout_ms: this.tuning.tts_timeout_ms });
          this.stopAudioPlayback();
          this._enterCooldownThenListen(fullSpoken);
        }
      }, this.tuning.tts_timeout_ms);

      try {
        let nextBlobPromise = this._fetchTtsBlob(
          validSegs[0].text,
          validSegs[0].lang || opts.lang || this.lang,
          opts
        );

        for (let i = 0; i < validSegs.length; i++) {
          if (this._queueAbort || this.state === 'ESTOP_LOCKED' || this._destroyed) break;
          const seg = validSegs[i];
          const segLang = seg.lang || opts.lang || this.lang;
          const curBlobPromise = nextBlobPromise;

          // Prefetch next segment concurrently for gapless multi-sentence speech
          if (i + 1 < validSegs.length) {
            const nxt = validSegs[i + 1];
            nextBlobPromise = this._fetchTtsBlob(nxt.text, nxt.lang || opts.lang || this.lang, opts);
          } else {
            nextBlobPromise = null;
          }

          let blob = null;
          try {
            blob = await curBlobPromise;
          } catch (_segErr) {
            blob = null;
          }
          if (this._queueAbort || this.state === 'ESTOP_LOCKED' || this._destroyed) break;

          let ok = false;
          try {
            ok = blob ? await this._playBlobAudio(blob) : false;
          } catch (_playErr) {
            ok = false;
          }
          if (!ok && !this._queueAbort) {
            await this._playBrowserSpeechFallback(seg.text, segLang);
          }
          if (seg.pause_after_ms && !this._queueAbort) {
            await new Promise((r) => setTimeout(r, Math.min(180, Number(seg.pause_after_ms))));
          }
        }
      } finally {
        if (this._ttsTimeoutTimer) {
          clearTimeout(this._ttsTimeoutTimer);
          this._ttsTimeoutTimer = null;
        }
      }

      if (this.state === 'SPEAKING') {
        this.followUpUntilMs = Date.now() + (this.tuning.follow_up_window_sec * 1000);
        this.playEarcon('done');
        this._enterCooldownThenListen(fullSpoken);
      }
    }

    async _playSingleTtsChunk(text, lang, opts) {
      const blob = await this._fetchTtsBlob(text, lang, opts);
      if (!blob) return false;
      return this._playBlobAudio(blob);
    }

    _playBrowserSpeechFallback(text, lang) {
      if (typeof window === 'undefined' || !window.speechSynthesis || typeof SpeechSynthesisUtterance === 'undefined') {
        return Promise.resolve();
      }
      return new Promise((resolve) => {
        try {
          window.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(text);
          const targetLocale = LOCALE_MAP[lang] || 'vi-VN';
          u.lang = targetLocale;
          u.rate = Number(this.tuning.tts_speaking_rate || 1.0);
          u.volume = Math.max(0, Math.min(1, Number(this.tuning.tts_volume_pct ?? 95) / 100));
          if (typeof window.speechSynthesis.getVoices === 'function') {
            const voices = window.speechSynthesis.getVoices() || [];
            const prefix = targetLocale.slice(0, 2).toLowerCase();
            const matching = voices.filter((v) => String(v.lang || '').toLowerCase().startsWith(prefix));
            const preferred = matching.find((v) => /natural|online|hoaimy|namminh|google|aria|jenny/i.test(v.name || '')) || matching[0];
            if (preferred) u.voice = preferred;
          }
          u.onend = () => resolve();
          u.onerror = () => resolve();
          window.speechSynthesis.speak(u);
        } catch (_e) {
          resolve();
        }
      });
    }

    _enterCooldownThenListen(spokenText) {
      this.lastBotSpokenText = spokenText || this.lastBotSpokenText;
      this.lastSpeakEndMs = Date.now();
      this.setState('COOLDOWN');
      if (this._cooldownTimer) clearTimeout(this._cooldownTimer);
      this._cooldownTimer = setTimeout(() => {
        this._cooldownTimer = null;
        if (this.state === 'COOLDOWN') {
          this._setMicTracksEnabled(true);
          this.setState('LISTENING');
          this._ensureListeningStarted();
        }
      }, this.tuning.echo_cooldown_ms);
    }

    interruptSpeaking() {
      this.abortActiveTurn('user_interrupt');
      this.stopAudioPlayback();
      if (this.state !== 'ESTOP_LOCKED') {
        this._setMicTracksEnabled(true);
        this.setState('LISTENING');
        this._ensureListeningStarted();
      }
    }

    pauseListening() {
      this.abortActiveTurn('manual_pause');
      this._stopRecognition();
      this._setMicTracksEnabled(false);
      this.setState('PAUSED_MANUAL');
    }

    _hasLiveMicTrack() {
      if (!this._mediaStream || typeof this._mediaStream.getAudioTracks !== 'function') return false;
      try {
        const tracks = this._mediaStream.getAudioTracks();
        return tracks.some(function (t) { return t && t.readyState === 'live'; });
      } catch (_e) {
        return false;
      }
    }

    async resumeListening() {
      if (this.state === 'ESTOP_LOCKED' || this._destroyed) return false;
      // Unlock suspended browser AudioContext inside user gesture
      try {
        if (this._audioCtx && this._audioCtx.state === 'suspended') {
          this._audioCtx.resume().catch(function () {});
        }
        if (this._playbackAudioCtx && this._playbackAudioCtx.state === 'suspended') {
          this._playbackAudioCtx.resume().catch(function () {});
        }
      } catch (_e) {}

      // Re-acquire microphone stream if missing or tracks ended/stopped
      if (!this._hasLiveMicTrack()) {
        if (this._mediaStream) {
          try { this._mediaStream.getTracks().forEach(function (t) { t.stop(); }); } catch (_e) {}
          this._mediaStream = null;
        }
        await this._initMicLevelAnalyser();
      }

      // Stop any stale Web Speech instance and re-initialize cleanly on explicit user restart
      this._stopRecognition();
      this._webSpeechNetworkErrors = 0;
      this._vadSttErrors = 0;
      const SR = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
      if (SR) {
        this.sttBackendMode = 'WEB_SPEECH';
        this._setupWebSpeech(SR);
      } else if (this._hasLiveMicTrack() && typeof MediaRecorder !== 'undefined') {
        this.sttBackendMode = 'VAD_SERVER';
      } else {
        this.sttBackendMode = 'TEXT_ONLY';
      }

      if (!this._watchdogTimer) this._startWatchdog();
      if (!this._heartbeatTimer) this._startHeartbeat();

      if (this.sttBackendMode === 'TEXT_ONLY') {
        this.setState('DEGRADED_TEXT_ONLY', { reason: 'no_stt_engine' });
        this.onVoiceError({
          code: 'no_stt_engine',
          message: 'Trình duyệt chưa cấp quyền micro hoặc không hỗ trợ nhận giọng nói. Hãy cấp quyền Micro cho trang này rồi bấm Bật Micro.'
        });
        return false;
      }

      this._setMicTracksEnabled(true);
      this.setState('LISTENING');
      this._ensureListeningStarted();
      return true;
    }

    startListening() {
      return this.resumeListening();
    }

    async toggleListening() {
      if (this.state === 'ESTOP_LOCKED' || this._destroyed) {
        return { listening: false, state: this.state, backend: this.sttBackendMode };
      }
      if (this.state === 'LISTENING' || this.state === 'DEBOUNCING') {
        this.pauseListening();
        return { listening: false, state: this.state, backend: this.sttBackendMode };
      }
      if (this.state === 'SPEAKING') {
        this.interruptSpeaking();
        return { listening: true, state: this.state, backend: this.sttBackendMode };
      }
      const ok = await this.resumeListening();
      return { listening: Boolean(ok), state: this.state, backend: this.sttBackendMode };
    }

    /* ========================================================================
       ZERO-TOUCH BOOT + DUAL-STT + 5s WATCHDOG + HEARTBEAT
       ======================================================================== */
    async boot() {
      this._destroyed = false;
      this.setState('BOOTING');
      await this._initMicLevelAnalyser();
      this._initDualStt();
      this._startWatchdog();
      this._startHeartbeat();
      if (this.sttBackendMode === 'TEXT_ONLY') {
        this.setState('DEGRADED_TEXT_ONLY');
      } else {
        this.setState('LISTENING');
        this._ensureListeningStarted();
      }
      return this.state;
    }

    async listAudioInputDevices() {
      if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
        return [];
      }
      try {
        const devs = await navigator.mediaDevices.enumerateDevices();
        return devs
          .filter((d) => d.kind === 'audioinput')
          .map((d, idx) => {
            const lbl = d.label || ('Micro #' + (idx + 1));
            return {
              deviceId: d.deviceId,
              label: lbl,
              isLoopback: isVirtualLoopbackDeviceLabel(lbl)
            };
          });
      } catch (_e) {
        return [];
      }
    }

    async setMicDevice(deviceId) {
      this.tuning.mic_device_id = String(deviceId || '');
      if (this._meterRaf) {
        if (typeof cancelAnimationFrame !== 'undefined') cancelAnimationFrame(this._meterRaf);
        else clearTimeout(this._meterRaf);
        this._meterRaf = null;
      }
      if (this._mediaStream) {
        try {
          this._mediaStream.getTracks().forEach((t) => t.stop());
        } catch (_e) {}
        this._mediaStream = null;
      }
      return this._initMicLevelAnalyser();
    }

    async startSystemAudioReference() {
      if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
        return { ok: false, error: 'Trình duyệt không hỗ trợ đo âm thanh hệ thống.' };
      }
      try {
        this.stopSystemAudioReference();
        const stream = await navigator.mediaDevices.getDisplayMedia({
          video: { width: 1, height: 1, frameRate: 1 },
          audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
        });
        // Discard dummy video track immediately; keep ONLY laptop system audio reference track
        stream.getVideoTracks().forEach((t) => {
          try { t.stop(); } catch (_e) {}
        });
        const audioTracks = stream.getAudioTracks();
        if (!audioTracks.length) {
          return { ok: false, error: 'Bạn chưa tích chọn ô "Chia sẻ âm thanh hệ thống" (Share system audio).' };
        }
        this._sysAudioStream = stream;
        audioTracks[0].addEventListener('ended', () => {
          this.stopSystemAudioReference();
        });
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          if (!this._audioCtx || this._audioCtx.state === 'closed') {
            this._audioCtx = new AudioCtx();
          }
          if (this._audioCtx.state === 'suspended') {
            this._audioCtx.resume().catch(function () {});
          }
          const sysSrc = this._audioCtx.createMediaStreamSource(stream);
          this._sysAnalyser = this._audioCtx.createAnalyser();
          this._sysAnalyser.fftSize = 256;
          sysSrc.connect(this._sysAnalyser);
        }
        this.systemAudioLinked = true;
        return { ok: true };
      } catch (_e) {
        this.stopSystemAudioReference();
        return { ok: false, error: 'Đã hủy chia sẻ âm thanh hệ thống.' };
      }
    }

    stopSystemAudioReference() {
      if (this._sysAudioStream) {
        try {
          this._sysAudioStream.getTracks().forEach((t) => t.stop());
        } catch (_e) {}
        this._sysAudioStream = null;
      }
      this._sysAnalyser = null;
      this.systemAudioLinked = false;
    }

    async _initMicLevelAnalyser() {
      if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        return false;
      }
      try {
        const audioConstraint = {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: Boolean(this.tuning.mic_auto_gain_control)
        };
        if (this.tuning.mic_device_id) {
          audioConstraint.deviceId = { exact: this.tuning.mic_device_id };
        }
        const gumPromise = navigator.mediaDevices.getUserMedia({ audio: audioConstraint });
        const timeoutPromise = new Promise(function (_, reject) {
          setTimeout(function () { reject(new Error('mic_init_timeout')); }, 2500);
        });
        this._mediaStream = await Promise.race([gumPromise, timeoutPromise]);
        const track = this._mediaStream.getAudioTracks()[0];
        this.activeMicLabel = (track && track.label) || '';
        this.activeMicIsLoopback = isVirtualLoopbackDeviceLabel(this.activeMicLabel);
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          if (!this._audioCtx || this._audioCtx.state === 'closed') {
            this._audioCtx = new AudioCtx();
          }
          const src = this._audioCtx.createMediaStreamSource(this._mediaStream);
          this._analyser = this._audioCtx.createAnalyser();
          this._analyser.fftSize = 1024;
          this._analyser.smoothingTimeConstant = 0.6;
          src.connect(this._analyser);
          this._pumpAudioMeter();
        }
        return true;
      } catch (_e) {
        this.onLog('mic_permission_unavailable', {});
        return false;
      }
    }

    _pumpAudioMeter() {
      if (this._destroyed || !this._analyser) return;
      const timeBuf = new Uint8Array(this._analyser.fftSize);
      const freqBuf = new Uint8Array(this._analyser.frequencyBinCount);
      const sysBuf = new Uint8Array(256);
      const step = () => {
        if (this._destroyed || !this._analyser) return;
        this._analyser.getByteTimeDomainData(timeBuf);
        this._analyser.getByteFrequencyData(freqBuf);
        let sum = 0;
        for (let i = 0; i < timeBuf.length; i++) {
          const v = (timeBuf[i] - 128) / 128;
          sum += v * v;
        }
        const rms = Math.sqrt(sum / timeBuf.length);

        let sysRms = 0;
        if (this._sysAnalyser && this.systemAudioLinked) {
          this._sysAnalyser.getByteTimeDomainData(sysBuf);
          let sSum = 0;
          for (let j = 0; j < sysBuf.length; j++) {
            const sv = (sysBuf[j] - 128) / 128;
            sSum += sv * sv;
          }
          sysRms = Math.sqrt(sSum / sysBuf.length);
        }

        const sampleRate = (this._audioCtx && this._audioCtx.sampleRate) || 48000;
        const clsRes = classifyAcousticFrame(freqBuf, rms, sampleRate, this._acousticState, {
          vadRmsThreshold: this.tuning.vad_rms_threshold,
          sysRms: sysRms,
          sysRefActive: this.systemAudioLinked
        });
        this._acousticState = { noiseFloor: clsRes.noiseFloor, activeWindow: clsRes.activeWindow };
        this.recordAcousticSample(clsRes);

        this.onAudioLevel(Math.min(1, rms * 4.5), rms);
        const nowMs = Date.now();
        // Auto-duck Lumi's own MP3 bar immediately when user vocal energy spikes above music floor
        if (
          this.internalMediaPlaying &&
          this.state === 'LISTENING' &&
          rms >= Math.max(this.tuning.vad_rms_threshold * 1.15, this._acousticState.noiseFloor * 1.38) &&
          clsRes.vocalRatio >= 0.42 &&
          (nowMs - this._lastVoiceDuckMs) >= 350
        ) {
          this._lastVoiceDuckMs = nowMs;
          this.onUserVoiceOverMusic({ kind: 'vad_spike', rms: rms, vocalRatio: clsRes.vocalRatio });
        }
        if (nowMs - this._lastAcousticUiPushMs >= 130) {
          this._lastAcousticUiPushMs = nowMs;
          this.onAcousticUpdate({
            sourceClass: clsRes.sourceClass,
            rms: rms,
            sysRms: sysRms,
            sysRefActive: this.systemAudioLinked,
            internalMediaPlaying: this.internalMediaPlaying,
            vocalRatio: clsRes.vocalRatio,
            bassRatio: clsRes.bassRatio,
            snrRatio: clsRes.snrRatio,
            musicBlockedCount: this.musicBlockedCount,
            activeMicLabel: this.activeMicLabel,
            activeMicIsLoopback: this.activeMicIsLoopback
          });
        }

        if (this.sttBackendMode === 'VAD_SERVER' && this.state === 'LISTENING') {
          // Allow near-field vocal spikes over internal MP3 playback so VAD_SERVER can still hear "mở bài khác"
          const isVoiceOverOwnMusic = (
            this.internalMediaPlaying &&
            clsRes.vocalRatio >= 0.38 &&
            clsRes.snrRatio >= 1.32 &&
            rms >= this.tuning.vad_rms_threshold
          );
          const vadEnergy = (this.tuning.music_guard_enabled && clsRes.sourceClass === 'LAPTOP_MUSIC' && !isVoiceOverOwnMusic) ? 0 : rms;
          this._processVadFrame(vadEnergy);
        }
        this._meterRaf = typeof requestAnimationFrame !== 'undefined'
          ? requestAnimationFrame(step)
          : setTimeout(step, 60);
      };
      step();
    }

    _initDualStt() {
      const SR = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
      if (SR) {
        this.sttBackendMode = 'WEB_SPEECH';
        this._setupWebSpeech(SR);
        return;
      }
      if (this._mediaStream && typeof MediaRecorder !== 'undefined') {
        this.sttBackendMode = 'VAD_SERVER';
        return;
      }
      this.sttBackendMode = 'TEXT_ONLY';
    }

    _setupWebSpeech(SR) {
      const rec = new SR();
      rec.continuous = true;
      rec.interimResults = true;
      rec.lang = LOCALE_MAP[this.lang] || 'vi-VN';

      rec.onstart = () => {
        this.micActive = true;
        this._backoffStep = 0;
      };

      rec.onresult = (event) => {
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i];
          const alt = res && res[0];
          const text = (alt && alt.transcript) || '';
          const conf = (alt && typeof alt.confidence === 'number') ? alt.confidence : 1.0;
          const isFinal = Boolean(res && res.isFinal);
          if (isFinal && conf > 0 && conf < this.tuning.unclear_confidence_threshold) {
            const cleanTrim = String(text || '').trim();
            const wordCount = cleanTrim ? cleanTrim.split(/\s+/).length : 0;
            const isPriorityCmd = isDirectMediaControlCommand(cleanTrim) || stripWakeWord(cleanTrim, this.tuning.wake_words).matched;
            if (!isPriorityCmd && (!cleanTrim || (cleanTrim.length < 6 && wordCount <= 2))) {
              this.onLog('speech_unclear_low_confidence', { text: cleanTrim, confidence: conf });
              this.playRepeatPrompt(this.lang, 'low_confidence');
              continue;
            }
          }
          this.handleTranscriptInput(text, isFinal, undefined, conf);
        }
      };

      rec.onnomatch = () => {
        if (this.state === 'LISTENING') {
          this.onLog('speech_nomatch', {});
          this.playRepeatPrompt(this.lang, 'nomatch');
        }
      };

      rec.onerror = (event) => {
        const err = (event && event.error) || 'unknown';
        this.micActive = false;
        if (err === 'not-allowed' || err === 'service-not-allowed') {
          if (this._mediaStream && typeof MediaRecorder !== 'undefined') {
            this.sttBackendMode = 'VAD_SERVER';
            this.onLog('stt_switched_to_vad_server', { reason: err });
            this.onVoiceError({
              code: err,
              message: 'Web Speech bị trình duyệt chặn, đã tự chuyển sang chế độ ghi âm VAD qua máy chủ.'
            });
            return;
          }
          this.sttBackendMode = 'TEXT_ONLY';
          this.setState('DEGRADED_TEXT_ONLY', { error: err });
          this.onVoiceError({
            code: err,
            message: 'Trình duyệt đang chặn quyền Micro. Hãy bấm biểu tượng ổ khóa trên thanh địa chỉ, chọn Cho phép Micro rồi bấm Bắt đầu nghe.'
          });
          return;
        }
        if (err === 'audio-capture') {
          this.onVoiceError({
            code: err,
            message: 'Không thu được tín hiệu từ Micro. Hãy kiểm tra Micro mặc định trong cài đặt âm thanh Windows.'
          });
          if (this.state === 'LISTENING') {
            this.recoveryCount += 1;
            this._restartRecognitionSoon(1500);
          }
          return;
        }
        if (err === 'network') {
          this._webSpeechNetworkErrors += 1;
          this.onVoiceError({
            code: err,
            message: 'Dịch vụ nhận giọng nói trình duyệt gặp lỗi mạng, đang tự chuyển sang kênh dự phòng.'
          });
          if (this._webSpeechNetworkErrors >= 2 && this._mediaStream && typeof MediaRecorder !== 'undefined') {
            this.sttBackendMode = 'VAD_SERVER';
            this.onLog('stt_switched_to_vad_server', { reason: 'web_speech_network_error' });
            return;
          }
        }
        if (err !== 'no-speech' && err !== 'aborted') {
          this.recoveryCount += 1;
        }
        if (this.state === 'LISTENING') {
          this._restartRecognitionSoon(err === 'no-speech' ? 180 : undefined);
        }
      };

      rec.onend = () => {
        this.micActive = false;
        if (this.state === 'LISTENING' && this.sttBackendMode === 'WEB_SPEECH' && !this._destroyed) {
          this._restartRecognitionSoon(220, false);
        }
      };

      this._recognition = rec;
    }

    _ensureListeningStarted() {
      if (this._destroyed || this.state !== 'LISTENING') return;
      if (this.sttBackendMode === 'WEB_SPEECH' && this._recognition && !this.micActive) {
        try {
          this._recognition.lang = LOCALE_MAP[this.lang] || 'vi-VN';
          this._recognition.start();
        } catch (_e) {
          // Stale recognizer still stopping: cleanly retry shortly
          this._restartRecognitionSoon(220, false);
        }
      }
    }

    _stopRecognition() {
      if (this._restartTimer) {
        clearTimeout(this._restartTimer);
        this._restartTimer = null;
      }
      if (this._recognition) {
        try {
          this._recognition.stop();
        } catch (_e) {}
      }
      this.micActive = false;
    }

    _restartRecognitionSoon(forcedDelayMs, countRecovery) {
      if (this._restartTimer || this._destroyed) return;
      const delay = forcedDelayMs !== undefined
        ? forcedDelayMs
        : this._backoffSchedule[Math.min(this._backoffStep, this._backoffSchedule.length - 1)];
      this._backoffStep = Math.min(this._backoffStep + 1, this._backoffSchedule.length - 1);
      if (countRecovery !== false) {
        this.recoveryCount += 1;
      }
      this._restartTimer = setTimeout(() => {
        this._restartTimer = null;
        if (this.state === 'LISTENING' && this.sttBackendMode === 'WEB_SPEECH') {
          this._ensureListeningStarted();
        }
      }, delay);
    }

    /* Web Audio Energy-VAD -> /api/stt Fallback */
    _processVadFrame(rms) {
      const now = Date.now();
      if (rms >= this.tuning.vad_rms_threshold) {
        this._vadSilenceStart = 0;
        if (!this._vadSpeaking && this._mediaStream && typeof MediaRecorder !== 'undefined') {
          this._vadSpeaking = true;
          this._vadChunks = [];
          try {
            this._vadRecorder = new MediaRecorder(this._mediaStream);
            this._vadRecorder.ondataavailable = (ev) => {
              if (ev.data && ev.data.size > 0) this._vadChunks.push(ev.data);
            };
            this._vadRecorder.onstop = () => this._submitVadAudio();
            this._vadRecorder.start();
          } catch (_e) {
            this._vadSpeaking = false;
          }
        }
      } else if (this._vadSpeaking) {
        if (!this._vadSilenceStart) this._vadSilenceStart = now;
        if (now - this._vadSilenceStart >= this.tuning.vad_silence_ms) {
          this._vadSpeaking = false;
          this._vadSilenceStart = 0;
          try {
            if (this._vadRecorder && this._vadRecorder.state !== 'inactive') {
              this._vadRecorder.stop();
            }
          } catch (_e) {}
        }
      }
    }

    async _submitVadAudio() {
      if (!this._vadChunks.length || typeof fetch === 'undefined') return;
      const blob = new Blob(this._vadChunks, { type: 'audio/webm' });
      this._vadChunks = [];
      if (blob.size < 450) return;
      try {
        const resp = await fetch('/api/stt?lang=' + encodeURIComponent(this.lang), {
          method: 'POST',
          headers: { 'Content-Type': 'audio/webm' },
          body: blob
        });
        if (!resp.ok) {
          this._vadSttErrors += 1;
          // Nếu /api/stt tạm không khả dụng và trình duyệt có Web Speech, tự thử khôi phục Web Speech
          const SR = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
          if (this._vadSttErrors >= 2 && SR) {
            this._webSpeechNetworkErrors = 0;
            this._vadSttErrors = 0;
            this.sttBackendMode = 'WEB_SPEECH';
            if (!this._recognition) this._setupWebSpeech(SR);
            this._ensureListeningStarted();
          } else if (blob.size >= 1400 && this.state === 'LISTENING') {
            this.playRepeatPrompt(this.lang, 'stt_unavailable');
          }
          return;
        }
        this._vadSttErrors = 0;
        const data = await resp.json();
        const txt = (data.text || data.recognized_text || '').trim();
        if (txt) {
          this.handleTranscriptInput(txt, true);
        } else if (blob.size >= 1400 && this.state === 'LISTENING') {
          this.playRepeatPrompt(this.lang, 'empty_vad_transcript');
        }
      } catch (_e) {}
    }

    /* 5s Watchdog ensuring microphone never dies silently */
    runWatchdogTick() {
      if (this._destroyed) return false;
      if (this.state === 'LISTENING' && this.sttBackendMode === 'WEB_SPEECH' && !this.micActive) {
        this.recoveryCount += 1;
        this._ensureListeningStarted();
        return true;
      }
      return false;
    }

    _startWatchdog() {
      if (this._watchdogTimer) clearInterval(this._watchdogTimer);
      this._watchdogTimer = setInterval(() => {
        this.runWatchdogTick();
      }, this.tuning.watchdog_interval_ms);
    }

    _startHeartbeat() {
      if (this._heartbeatTimer) clearInterval(this._heartbeatTimer);
      if (typeof fetch === 'undefined') return;
      const sendBeat = () => {
        fetch('/api/autonomous/heartbeat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            fsm_state: this.state,
            stt_backend: this.sttBackendMode,
            mic_active: this.micActive,
            recovery_count: this.recoveryCount,
            lang: this.lang,
            session_id: this.sessionId,
            uptime_s: Math.round((Date.now() - this.startedAtMs) / 1000)
          })
        }).catch(function () {});
      };
      sendBeat();
      this._heartbeatTimer = setInterval(sendBeat, 10000);
    }

    destroy() {
      this._destroyed = true;
      this.abortActiveTurn('destroy');
      this.stopAudioPlayback();
      this._stopRecognition();
      if (this._cooldownTimer) clearTimeout(this._cooldownTimer);
      if (this._watchdogTimer) clearInterval(this._watchdogTimer);
      if (this._heartbeatTimer) clearInterval(this._heartbeatTimer);
      this.stopSystemAudioReference();
      if (this._mediaStream) {
        try {
          this._mediaStream.getTracks().forEach((t) => t.stop());
        } catch (_e) {}
      }
      if (this._audioCtx) {
        try {
          this._audioCtx.close();
        } catch (_e) {}
      }
      if (this._playbackAudioCtx) {
        try {
          this._playbackAudioCtx.close();
        } catch (_e) {}
      }
    }
  }

  return {
    AutonomousVoiceFSM,
    DEFAULT_TUNING,
    computeTextOverlap,
    stripWakeWord,
    normalizeTokens,
    isVirtualLoopbackDeviceLabel,
    isMusicHallucinationText,
    isDirectMediaControlCommand,
    classifyAcousticFrame
  };
}));
